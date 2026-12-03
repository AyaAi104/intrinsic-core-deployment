from concurrent.futures import ThreadPoolExecutor
import struct
import time
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, build_opener

import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from visualization_msgs.msg import MarkerArray

rclpy.init()
node = rclpy.create_node('intrinsic_jazzy_mesh_verify')
batches = []
sub = node.create_subscription(
    MarkerArray, '/workcell_markers_http', batches.append,
    QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL),
)
deadline = time.monotonic() + 12
try:
    while not batches and time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.5)
    if not batches:
        raise SystemExit('Timed out waiting for /workcell_markers_http.')
    targets = {m.mesh_resource: m.header.frame_id for m in batches[0].markers if m.mesh_resource}
    required = {'raw_stock_2x3x5/base_link','charuco_9x14_20mm_15mm_dict_5x5/body'}
    if not required <= set(targets.values()):
        raise SystemExit('One or both reported markers are absent.')
    if any(urlsplit(u).netloc != '127.0.0.1:8123' or urlsplit(u).scheme != 'http' for u in targets):
        raise SystemExit('A mesh URL did not use the local HTTP endpoint.')
    print(f'MarkerArray: {len(batches[0].markers)} markers, {len(targets)} unique mesh URLs')
finally:
    node.destroy_subscription(sub)
    node.destroy_node()
    rclpy.shutdown()


def check(item):
    url, frame = item
    with build_opener(ProxyHandler({})).open(url, timeout=18) as response:
        payload = response.read()
    if response.status != 200 or len(payload)<12:
        raise ValueError(f'{frame}: invalid HTTP response')
    magic, version, length = struct.unpack('<4sII',payload[:12])
    if magic != b'glTF' or version != 2 or length != len(payload):
        raise ValueError(f'{frame}: invalid GLB header')
    return frame,len(payload)


with ThreadPoolExecutor(max_workers=4) as pool:
    for frame,size in pool.map(check, targets.items()):
        print(f'{frame}: HTTP 200, GLB v2, {size} bytes')

