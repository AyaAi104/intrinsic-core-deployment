#!/usr/bin/env python3
"""Restore the perception dependencies of an idle local OMTS simulation."""

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time


ADDRESS = "localhost:17080"
SERVICE = "nvidia_pose_estimator_service"
POD = "rs-nvidia-pose-estimator-service-0"
CONTAINER = "rs-nvidia-pose-estimator-service"
NAMESPACE = "app-resources"
KUBECTL = ["sudo", "k3s", "kubectl", "--request-timeout=8s", "-n", NAMESPACE]
MODELS = {
    name: f"ai.intrinsic.nvidia_pose_estimator.{name}_models"
    for name in ("foundationpose", "foundationstereo", "sam3")
}
PROFILES = {
    "lab_bb_01": ("ur3e", "ai.intrinsic.raw_stock_2x3x5_estimator_text", "cuboid"),
    "omts": (
        "ur5e",
        "ai.intrinsic.raw_stock_2x3x5_cnc_ab_rectangular_metal_block",
        "rectangular metal block",
    ),
}
WARMUP_MARKERS = (
    "FoundationPose warmup successful",
    "SAM 3 warmup successful",
    "Staged resident warmup completed",
)


def run(command, *, capture=True, check=True, timeout=20, env=None):
    if not capture:
        print(f"$ {shlex.join(command)}", flush=True)
    return subprocess.run(
        command,
        text=True,
        capture_output=capture,
        check=check,
        timeout=timeout,
        env=env,
    )


def asset_ids():
    output = run([
        "inctl", "asset", "list", f"--address={ADDRESS}",
        "--asset_types=data", "--output_type=id",
    ]).stdout
    return set(output.split())


def pod_snapshot():
    output = run([*KUBECTL, "get", "pod", POD, "--ignore-not-found", "-o", "json"]).stdout
    return json.loads(output) if output.strip() else None


def container_log(pod, status, previous=False):
    command = [*KUBECTL, "logs", POD, "-c", CONTAINER]
    if previous:
        command.append("--previous")
    result = run(command, check=False)
    if result.returncode == 0:
        return result.stdout

    restart_count = status["restartCount"]
    attempts = (restart_count - 1, restart_count) if previous else (restart_count,)
    metadata = pod["metadata"]
    directory = (
        Path("/var/log/pods")
        / f"{NAMESPACE}_{POD}_{metadata['uid']}"
        / CONTAINER
    )
    local_error = ""
    for attempt in attempts:
        if attempt < 0:
            continue
        local = run(["sudo", "cat", str(directory / f"{attempt}.log")], check=False)
        if local.returncode == 0:
            return local.stdout
        local_error = local.stderr
    if not previous and "No such file or directory" in local_error:
        return ""
    raise RuntimeError(f"Unable to read the current pose service logs.\n{result.stderr.strip()}")


def endpoint_ready(pod, port):
    output = run([
        *KUBECTL, "get", "endpointslices",
        "-l", f"kubernetes.io/service-name={CONTAINER}", "-o", "json",
    ]).stdout
    uid = pod["metadata"]["uid"]
    for item in json.loads(output)["items"]:
        if not any(value.get("port") == port for value in item["ports"]):
            continue
        if any(
            endpoint.get("conditions", {}).get("ready") is True
            and endpoint.get("targetRef", {}).get("uid") == uid
            for endpoint in item["endpoints"]
        ):
            return True
    return False


def add_service():
    run([
        "inctl", "service", "add", f"--address={ADDRESS}", f"ai.intrinsic.{SERVICE}",
    ], capture=False, timeout=120)


def wait_for_service():
    deadline = time.monotonic() + 12 * 60
    replaced_uid = None
    last_status = None
    while time.monotonic() < deadline:
        pod = pod_snapshot()
        if pod is None or pod["metadata"]["uid"] == replaced_uid:
            time.sleep(3)
            continue

        state = pod["status"]
        status = next(
            (value for value in state.get("containerStatuses", []) if value["name"] == CONTAINER),
            {},
        )
        reason = status.get("state", {}).get("waiting", {}).get("reason")
        summary = f"{POD}: {state['phase']}, ready={status.get('ready', False)}, {reason or 'no waiting reason'}"
        if summary != last_status:
            print(summary, flush=True)
            last_status = summary

        if reason == "CrashLoopBackOff":
            logs = container_log(pod, status, previous=True)
            missing_model = any(
                "NOT_FOUND" in line and any(asset in line for asset in MODELS.values())
                for line in logs.splitlines()
            )
            if replaced_uid or not missing_model:
                raise RuntimeError(f"Pose service is restarting.\n{logs[-2500:].rstrip()}")
            print("The previous start reported a missing model. Recreating the service.", flush=True)
            run(["inctl", "service", "delete", f"--address={ADDRESS}", SERVICE],
                capture=False, timeout=120)
            replaced_uid = pod["metadata"]["uid"]
            add_service()
            continue

        if (
            reason in {"ErrImagePull", "ImagePullBackOff", "CreateContainerConfigError"}
            or state["phase"] == "Failed"
        ):
            raise RuntimeError(f"Pose service cannot start. {summary}")
        if state["phase"] == "Running" and status.get("ready"):
            logs = container_log(pod, status)
            listening = re.search(r"Server listening at port\s*:\s*\S+:(\d+)", logs)
            if listening:
                if not all(marker in logs for marker in WARMUP_MARKERS):
                    raise RuntimeError(f"Could not confirm model warmup.\n{logs[-2500:].rstrip()}")
                port = int(listening.group(1))
                if endpoint_ready(pod, port):
                    print(f"{POD} is 1/1 Running with completed warmup and a ready endpoint on {port}.", flush=True)
                    return
        time.sleep(3)
    raise RuntimeError(f"Timed out waiting for a ready pose service. Last status: {last_status}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("setup", choices=PROFILES)
    parser.add_argument("--root", type=Path, default=Path(os.getenv("INTRINSIC_ROOT", "/data/Intrinsic")))
    options = parser.parse_args()
    root = options.root.expanduser().resolve()
    checkout = root / "src/intrinsic-omts"
    os.chdir(checkout)
    robot, estimator, prompt = PROFILES[options.setup]
    config_path = Path(f"configs/{options.setup}/app_config.yaml")
    configured = re.search(
        r"""(?m)^[ \t]+pose_estimator_id:\s*["']?([a-z0-9_.]+)["']?\s*(?:#.*)?$""",
        config_path.read_text(),
    )
    if not configured or configured.group(1) != estimator:
        raise RuntimeError(f"Set vision.pose_estimator_id in {config_path} to {estimator}.")

    active_robot = run([
        "inctl", "asset", "instance", "get", "ur_module", "--view=basic", f"--address={ADDRESS}",
    ]).stdout
    if not re.search(rf"(?m)^Asset:\s*ai\.intrinsic\.{robot}_hardware_module_core(?:\s|$)", active_robot):
        raise RuntimeError(f"Expected the {robot} workcell.\n{active_robot.rstrip()}")

    gazebo = run(
        ["gz", "model", "--list"], timeout=10, env=dict(os.environ, GZ_PARTITION="intrinsic_sim"),
    ).stdout
    models = set(re.findall(r"(?m)^\s*-\s+(\S+)", gazebo))
    cnc_models = {"cnc_enclosure", "schunk_egp_64nnb"}
    if not {"ur_module", "raw_stock_2x3x5"}.issubset(models):
        raise RuntimeError("Could not verify the expected Gazebo simulation.")
    if (options.setup == "omts" and not cnc_models.issubset(models)) or (
        options.setup == "lab_bb_01" and cnc_models & models
    ):
        raise RuntimeError(f"Gazebo does not match setup {options.setup}.")

    installed = asset_ids()
    bundle_dir = checkout / (
        "bazel-bin/external/intrinsic-core+/intrinsic_perception/intrinsic/perception"
        "/service/nvidia_pose_estimator"
    )
    missing = [name for name, asset in MODELS.items() if asset not in installed]
    bundles = [bundle_dir / f"{name}_model_data_asset.bundle.tar" for name in missing]
    for bundle in bundles:
        if not bundle.is_file() or not os.access(bundle, os.R_OK):
            raise RuntimeError(f"Build or restore the local bundle first: {bundle}")

    pod = pod_snapshot()
    instance_missing = False
    if pod is None:
        instance = run([
            "inctl", "asset", "instance", "get", SERVICE, "--view=basic", f"--address={ADDRESS}",
        ], check=False)
        if instance.returncode != 0:
            if not re.search(r"code\s*=\s*NotFound\b", instance.stderr + instance.stdout, re.I):
                instance.check_returncode()
            instance_missing = True

    if bundles:
        temp_dir = root / "omts-distfiles/deploy-tmp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        for bundle in bundles:
            run(["inctl", "asset", "install", f"--address={ADDRESS}", str(bundle)],
                capture=False, timeout=None, env=dict(os.environ, TMPDIR=str(temp_dir)))
        installed = asset_ids()
    if absent := set(MODELS.values()) - installed:
        raise RuntimeError(f"Missing model assets: {', '.join(sorted(absent))}")

    if instance_missing:
        add_service()
    wait_for_service()
    if estimator not in installed:
        run([
            "bazel", "run",
            "@intrinsic-core//intrinsic_perception/intrinsic/perception/service/"
            "ioc_train_service/tools:register_using_ioc_train_service",
            "--", f"--address={ADDRESS}", "--scene_object_id=ai.intrinsic.raw_stock_2x3x5",
            f"--pose_estimator_id={estimator}", "--refinement_iters=5",
            "--confidence_threshold=0.15", "--visibility_threshold=0.15",
            f"--text_prompt={prompt}",
        ], capture=False, timeout=None)

    if absent := (set(MODELS.values()) | {estimator}) - asset_ids():
        raise RuntimeError(f"Missing final assets: {', '.join(sorted(absent))}")
    print(f"{options.setup} perception is ready. Estimator: {estimator}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        if getattr(error, "stderr", None):
            print(error.stderr.rstrip(), file=sys.stderr)
        sys.exit(1)
