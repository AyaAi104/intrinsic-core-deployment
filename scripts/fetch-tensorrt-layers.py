"""Fetch the missing layers of the TensorRT image pinned by Intrinsic Core."""

from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from hashlib import file_digest
from pathlib import Path
from threading import Event, local
from time import monotonic, sleep
from urllib.parse import urlsplit
from urllib.request import parse_http_list, parse_keqv_list
import argparse
import json
import os
import re
import sys

import requests

INDEX = '94aa793e6db548940168186172b5acbe413cae9e56f7a656d171cd0dd9b6a869'
REGISTRY = 'https://nvcr.io/v2/nvidia/tensorrt'
RANGE_SIZE = 32 * 1024 ** 2
THREADS = 12
STOP = Event()
CLIENT = local()


def sha256(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def manifest(digest):
    digest = digest.removeprefix('sha256:')
    blob = CACHE / digest / 'file'
    if sha256(blob) != digest:
        raise ValueError(f'manifest hash mismatch: {digest}')
    return json.loads(blob.read_bytes())


def candidate_layers():
    index = manifest(INDEX)
    amd64, = (m for m in index['manifests'] if m['platform'].get('os') == 'linux'
              and m['platform'].get('architecture') == 'amd64')
    image = manifest(amd64['digest'])
    for obj in [image['config'], *image['layers']]:
        digest = obj['digest'].removeprefix('sha256:')
        size = obj['size']
        cache = CACHE / digest / 'file'
        if not (cache.is_file() and cache.stat().st_size == size):
            yield digest, size


def session():
    if not hasattr(CLIENT, 'session'):
        CLIENT.session = requests.Session()
        CLIENT.session.trust_env = False
        CLIENT.session.headers['Accept-Encoding'] = 'identity'
        CLIENT.token = None
    return CLIENT.session


def bearer(blob, renew=False):
    s = session()
    if not renew and CLIENT.token:
        return CLIENT.token
    with s.get(blob, headers={'Range': 'bytes=0-0'}, allow_redirects=False, stream=True, timeout=(10, 20)) as challenge:
        scheme, _, params = challenge.headers.get('WWW-Authenticate', '').partition(' ')
        if challenge.status_code != 401 or scheme.lower() != 'bearer':
            raise ValueError(f'unexpected registry challenge HTTP {challenge.status_code}')
    fields = parse_keqv_list(parse_http_list(params))
    realm = fields['realm']
    url = urlsplit(realm)
    if url.scheme != 'https' or url.hostname != 'nvcr.io':
        raise ValueError('unexpected token endpoint')
    query = {key: fields[key] for key in ('service', 'scope') if key in fields}
    with s.get(realm, params=query, timeout=(10,20)) as reply:
        if reply.status_code != 200:
            raise ValueError(f'NGC token HTTP {reply.status_code}')
        payload = reply.json()
        token = payload.get('token') or payload.get('access_token')
        if not token:
            raise ValueError('missing anonymous registry token')
        CLIENT.token = f'Bearer {token}'
    return CLIENT.token


def segment(job):
    digest, total, start, end, part = job
    expected = end - start + 1
    url = f'{REGISTRY}/blobs/sha256:{digest}'
    for attempt in range(6):
        if STOP.is_set():
            return
        length = part.stat().st_size if part.exists() else 0
        if length == expected:
            return
        if length > expected:
            raise ValueError(f'oversized part: {part.name}')
        first = start + length
        try:
            headers = {'Range': f'bytes={first}-{end}', 'Authorization': bearer(url, renew=attempt > 0)}
            with session().get(url, headers=headers, stream=True, timeout=(12,30)) as reply:
                if reply.status_code != 206:
                    raise ValueError(f'HTTP {reply.status_code} from {urlsplit(reply.url).hostname}')
                if reply.headers.get('Content-Range') != f'bytes {first}-{end}/{total}':
                    raise ValueError('unexpected Content-Range')
                with part.open('ab') as out:
                    for data in reply.iter_content(chunk_size=131072):
                        if STOP.is_set():
                            return
                        out.write(data)
            if part.stat().st_size != expected:
                raise ValueError('incomplete range')
            return
        except (ValueError, requests.RequestException) as err:
            detail = str(err) if isinstance(err,ValueError) else type(err).__name__
            print(f'{digest[:12]} offset {first}: {detail} (attempt {attempt+1}/6)',flush=True)
            if attempt == 5:
                raise RuntimeError(f'failed range for {digest} at {first}: {detail}') from None
            STOP.wait(min(2**attempt,15))


def assemble(digest, total, parts):
    final = DIST / f'sha256:{digest}'
    candidate = DIST / f'.{digest}.assembling'
    with candidate.open('wb') as output:
        for part in parts:
            with part.open('rb') as source:
                for block in iter(lambda:source.read(4*1024**2),b''):
                    output.write(block)
    if candidate.stat().st_size != total or sha256(candidate) != digest:
        raise ValueError(f'layer verification failed for {digest}')
    os.replace(candidate,final)
    print(f'SHA-256 verified   {digest}   {total} bytes   {final}',flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bazel_sha256_dir', type=Path,
                        help='Bazel repository CAS directory containing the pinned OCI manifests')
    parser.add_argument('tensorrt_distdir', type=Path,
                        help='destination directory on a durable filesystem')
    args = parser.parse_args()
    global CACHE, DIST
    CACHE = args.bazel_sha256_dir.expanduser().resolve()
    DIST = args.tensorrt_distdir.expanduser().resolve()
    if not (CACHE / INDEX / 'file').is_file():
        raise ValueError(f'pinned TensorRT index {INDEX} is missing beneath {CACHE}')
    DIST.mkdir(parents=True, exist_ok=True)
    pending = {}
    tasks = []
    for digest,total in candidate_layers():
        final = DIST / f'sha256:{digest}'
        if final.is_file() and final.stat().st_size == total and sha256(final) == digest:
            print(f'SHA-256 verified (existing)   {digest}   {total} bytes',flush=True)
            continue
        partial = DIST / '.parts' / digest
        partial.mkdir(parents=True,exist_ok=True)
        ranges = [(digest,total,start,min(start+RANGE_SIZE,total)-1,partial/f'{start:012d}.part')
                  for start in range(0,total,RANGE_SIZE)]
        pending[digest] = (total,ranges)
        tasks.extend(ranges)
    if not tasks:
        return
    print(f'Downloading {len(pending)} missing TensorRT layers in {len(tasks)} resumable ranges.',flush=True)
    tasks.sort(key=lambda t: (t[2],t[1]))
    known = {digest: [row[-1] for row in ranges] for digest,(total,ranges) in pending.items()}
    confirmed = set()
    last_update = monotonic()
    pool = ThreadPoolExecutor(max_workers=THREADS)
    futures = {pool.submit(segment,job): job[0] for job in tasks}
    try:
        while futures:
            done, _ = wait(futures,timeout=15,return_when=FIRST_COMPLETED)
            for result in done:
                result.result()
                futures.pop(result)
            if done:
                active = set(futures.values())
                for digest,(total,_) in pending.items():
                    if digest not in active and digest not in confirmed:
                        assemble(digest,total,known[digest])
                        confirmed.add(digest)
            now = monotonic()
            if now-last_update >= 28 or not futures:
                progress = []
                for digest,(total,_) in pending.items():
                    collected = sum(p.stat().st_size for p in known[digest] if p.exists())
                    progress.append(f'{digest[:12]} {collected/1024**2:.0f}/{total/1024**2:.0f} MiB')
                print(' | '.join(progress),flush=True)
                last_update = now
    finally:
        STOP.set()
        pool.shutdown(wait=True,cancel_futures=True)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyboardInterrupt) as err:
        print(f'TensorRT prefetch stopped: {err}',file=sys.stderr,flush=True)
        raise SystemExit(1)

