# Perception, visualization, and one complete OMTS cycle

Use this after the Core API, K3s and NVIDIA GPU are available. The reproducible baseline is Ubuntu 24.04 Noble x86-64, Intrinsic Core `20261022.0`, OMTS `20261102.0`, and the `lab_bb_01` cell deployed with `--operation_mode=sim`. All motion commands below target the local Gazebo simulation. See the project’s pinned `src/intrinsic-omts/README.md` sections 4.1–4.4, `.bazelrc`, `configs/lab_bb_01/app_config.yaml`, and `src/behaviors/` when the checked-out versions differ.

## 1. Prepare the three perception model DataAssets

FoundationPose estimates 6D pose from the detection and its CAD model. SAM 3 segments the object from a text prompt. FoundationStereo computes depth from stereo imagery. The Lab BB-01 profile consumes simulated Orbbec RGB-D camera depth and still declares the FoundationStereo asset dependency. Install all three using their dedicated Bazel targets. On a fresh host, finish sections 1–2 before deploying the solution, then return to section 3.

```bash
ROOT=${INTRINSIC_ROOT:-/data/Intrinsic}
cd "$ROOT/src/intrinsic-omts"
model_pkg=intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator
export_dir="$ROOT/omts-distfiles/pose-estimator"
models_dir="$export_dir/models"
mkdir -p "$export_dir/tmp"
df -h "$export_dir" / /tmp
command -v git python3 hf
```

The SAM 3 checkpoint is gated. The operator accepts the Meta license, then uses the local terminal to log in. Retain the ordinary Hugging Face auth location when moving download caches. Enter credentials through the tool's authentication prompt. [facebook/sam3 access page](https://huggingface.co/facebook/sam3)

When `hf` is missing, create a dedicated CLI environment. Install `python3-venv` first if Ubuntu's `venv` module is unavailable.

```bash
sudo apt install -y python3-venv
python3 -m venv "$export_dir/hf-cli"
"$export_dir/hf-cli/bin/python" -m pip install huggingface_hub
export PATH="$export_dir/hf-cli/bin:$PATH"
```

```bash
hf auth login
hf auth whoami
```

Run the export script from the checked-out Core release. Its isolated environment pins the SAM 3 source commit `608457d816009fc369a02c692f27efdd7256b442` and export tooling commit `816eaee5f9402c26e1527d0a063e59e1f6888523`. It checks the checkpoint SHA-256 against the pin before producing four ONNX graphs and a BPE vocabulary. Keep its cache, environment, and temporary directory on the spacious volume so an interrupted transfer can be resumed. `uv` is optional in the script. With a compatible CUDA GPU the script can use it for export.

```bash
HF_ENDPOINT=https://huggingface.co \
HF_HUB_DISABLE_XET=0 \
HF_HUB_CACHE="$export_dir/hf-hub" \
HF_XET_CACHE="$export_dir/hf-xet" \
UV_CACHE_DIR="$export_dir/uv-cache" \
TMPDIR="$export_dir/tmp" \
  bash "$ROOT/src/intrinsic-core/$model_pkg/scripts/prepare_sam3_models.sh" \
    --output-dir "$models_dir" --venv-dir "$export_dir/venv"
```

If Git or the model download fails with `Could not resolve proxy`, retain the cache and use the scoped proxy diagnostic in [Incidents](incidents.md). The historical direct route used `env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com.proxy GIT_CONFIG_VALUE_0=` before the export environment above. Use that override only if direct routing is available. A Hugging Face mirror once returned HTTP 308 to the official host. The official checkpoint still required authenticated access. On `peer closed connection …`, keep both Hugging Face caches and check whether the authenticated worker is still making progress before retrying. The pinned checkpoint digest was `9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e`. Review the checked-out script for a newer pin when versions change.

```bash
ls -lh "$models_dir"/sam3_{box_decoder,mask_decoder,text_encoder,vision_encoder}.onnx \
  "$models_dir/bpe_simple_vocab_16e6.txt.gz"
gzip -t "$models_dir/bpe_simple_vocab_16e6.txt.gz"
"$export_dir/venv/bin/python" - "$models_dir" <<'PY'
from pathlib import Path
import sys
import onnx

models = Path(sys.argv[1])
for name in ("box_decoder", "mask_decoder", "text_encoder", "vision_encoder"):
    path = models / f"sam3_{name}.onnx"
    onnx.checker.check_model(str(path))
    print(f"Verified {path.name}")
PY
```

An already staged copy can bypass export. Reuse it after the same file checks. Use a dedicated Python environment with `onnx` installed for validation if the staged copy arrived without the export environment. Record the actual stable source URLs from the active run and redact credentials and signed redirect queries. [SAM 3 gated artifact](https://huggingface.co/facebook/sam3/resolve/main/sam3.pt) · [SAM 3 source](https://github.com/facebookresearch/sam3.git) · [Intrinsic export tools](https://github.com/intrinsic-opensource/foundationpose_perception_pipeline.git) · [Python index](https://pypi.org/simple)

## 2. Build and install the bundles

### Restore perception with one command

After deploying the target local simulation and [confirming the current cycle has finished](switch-workcells.md#2-capture-the-current-state-and-confirm-it-is-idle), use the bundled [perception restore helper](../scripts/restore-perception.py). It checks the target config and live robot, installs missing model DataAssets from local bundles, repairs a service that crashed on missing models, waits for its listener and ready endpoint, and registers the target stock estimator if missing. For CNC, [persist the verified estimator ID in the application YAML](cnc-omts-simulation.md#register-and-persist-the-cnc-workpiece-estimator) first.

```bash
python3 "$HOME/.codex/skills/intrinsic-core-deployment/scripts/restore-perception.py" lab_bb_01
```

For the default CNC cell, pass `omts` in place of `lab_bb_01`. The example uses the installed skill path. For another workspace root, pass `--root /path/to/Intrinsic` or set `INTRINSIC_ROOT`. The helper uses the local Core API, Gazebo CLI, and K3s. Its completion message confirms the registry and service. If a bundle is unavailable or the helper reports another startup error, use the matching manual steps below.

### Check installed assets and local bundles

Use this check before building on a fresh setup and again after deploying or switching the workcell. The asset list reports the current registry, and the bundle check follows Bazel output symlinks. A switch can remove registry entries while the local bundles remain available. If the registry query fails, diagnose the endpoint and retry the query before deciding which IDs are missing.

```bash
ROOT="${ROOT:-${INTRINSIC_ROOT:-/data/Intrinsic}}"
cd "$ROOT/src/intrinsic-omts"
model_pkg=intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator
bundle_dir="$PWD/bazel-bin/external/intrinsic-core+/$model_pkg"

if asset_ids=$(timeout 15s inctl asset list --address=localhost:17080 \
    --asset_types=data --output_type=id); then
  for model in foundationpose foundationstereo sam3; do
    id="ai.intrinsic.nvidia_pose_estimator.${model}_models"
    if rg -Fxq "$id" <<< "$asset_ids"; then
      printf 'Installed %s\n' "$id"
    else
      printf 'Missing %s\n' "$id"
    fi
  done
else
  printf 'Asset registry query failed\n' >&2
fi

for model in foundationpose foundationstereo sam3; do
  bundle="$bundle_dir/${model}_model_data_asset.bundle.tar"
  if test -r "$bundle"; then
    readlink -e "$bundle" && ls -lhL "$bundle"
  else
    printf 'Bundle unavailable %s\n' "$bundle"
  fi
done
```

### Build unavailable bundles

Use the build only for required bundles that are unavailable. When all required bundles are readable, proceed to local installation.

The pinned OMTS `.bazelrc` enables `download_weights` and `build_full_image`. Bazel downloads FoundationPose and FoundationStereo ONNX dependencies from URLs with hashes in `src/intrinsic-core/bazel/non_module_deps.bzl`. SAM 3 ONNX files are read from `NVIDIA_POSE_ESTIMATOR_MODELS_DIR`. The pinned weight sources and SHA-256 values were:

| File | SHA-256 | Source |
| --- | --- | --- |
| `refiner_net.onnx` | `4a4445d2506b1bfc0a8d62fa80f8780a7e37bb0df13bb09aa5dd04a03bf0c954` | [NVIDIA NGC](https://api.ngc.nvidia.com/v2/models/nvidia/tao/foundationpose/versions/deployable_v1.0/files/refiner_net.onnx) · [NVIDIA Hugging Face](https://huggingface.co/nvidia/foundationpose/resolve/18d8309afc9790cddc03a1d50bc69954dc058693/refiner_net.onnx) |
| `score_net.onnx` | `bb7208919557560ecb0e10a30612821f0025a2578190b17677bdf3653514a48d` | [NVIDIA NGC](https://api.ngc.nvidia.com/v2/models/nvidia/tao/foundationpose/versions/deployable_v1.0/files/score_net.onnx) · [NVIDIA Hugging Face](https://huggingface.co/nvidia/foundationpose/resolve/18d8309afc9790cddc03a1d50bc69954dc058693/score_net.onnx) |
| `deployable_foundation_stereo_s_dynamic_v2.0.onnx` | `a001a7bc0512a0bc3b3218194e924784e58b20656c6f1ea2c151024e555cfd64` | [NVIDIA NGC](https://api.ngc.nvidia.com/v2/models/nvidia/tao/foundationstereo/versions/deployable_foundation_stereo_s_dynamic_v2.0/files/deployable_foundation_stereo_s_dynamic_v2.0.onnx) |

```bash
bazel build --repo_env=NVIDIA_POSE_ESTIMATOR_MODELS_DIR="$models_dir" \
  "@intrinsic-core//$model_pkg:foundationpose_model_data_asset" \
  "@intrinsic-core//$model_pkg:foundationstereo_model_data_asset" \
  "@intrinsic-core//$model_pkg:sam3_model_data_asset"
```

Expect a successful build and readable `.bundle.tar` paths for the selected targets. The observed uploads were about 125.9 MB of FoundationPose networks, 330.5 MB for FoundationStereo, and a SAM 3 bundle around 3.3 GiB.

### Register missing model assets from local bundles

Use the `bundle_dir` identified above. For each missing registry ID, install the corresponding bundle in the order shown. Keep any installed version that matches the target. `TMPDIR` directs client-side temporary bytes away from `/tmp`. Check space for the client uploads and the cluster's own storage, including the large SAM 3 package.

```bash
mkdir -p "$ROOT/omts-distfiles/deploy-tmp"
df -h "$ROOT" /var/lib/rancher/k3s
```

Complete and verify each selected install before starting the next.

```bash
TMPDIR="$ROOT/omts-distfiles/deploy-tmp" inctl asset install --address=localhost:17080 \
  "$bundle_dir/foundationpose_model_data_asset.bundle.tar"
```

```bash
TMPDIR="$ROOT/omts-distfiles/deploy-tmp" inctl asset install --address=localhost:17080 \
  "$bundle_dir/foundationstereo_model_data_asset.bundle.tar"
```

```bash
TMPDIR="$ROOT/omts-distfiles/deploy-tmp" inctl asset install --address=localhost:17080 \
  "$bundle_dir/sam3_model_data_asset.bundle.tar"
```

```bash
inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version \
  | rg '^ai\.intrinsic\.nvidia_pose_estimator\.(foundationpose_models|foundationstereo_models|sam3_models)\.'
```

Each command must finish with `Finished installing` and all three IDs must appear in the asset list. Reuse already installed matching versions. The local uploads themselves use the loopback API and local bundles. If a corrupt or mismatched ONNX download blocks the build, get each expected digest and exact URL from the checked-out `.bzl` file, then stage only verified files with `--distdir` as described in [Incidents](incidents.md).

## 3. Bind model assets and wait for the service listener

Use this after deploying the intended workcell and verifying all three model IDs in the current registry. Inspect the service the solution created. A service created before its assets may remain in `CrashLoopBackOff`, with `NOT_FOUND` naming a model. Recreate that instance after the three asset IDs are verified. If the intended versions are already bound, keep the instance and verify its listener. Use the `add` command alone if the deployed solution provides the service asset and its instance is absent. For a recreation, confirm deletion before issuing `add`.

```bash
inctl service delete --address=localhost:17080 nvidia_pose_estimator_service
```

```bash
inctl service add --address=localhost:17080 ai.intrinsic.nvidia_pose_estimator_service
```

```bash
sudo k3s kubectl -n app-resources get pod rs-nvidia-pose-estimator-service-0 -o wide
sudo k3s kubectl -n app-resources logs rs-nvidia-pose-estimator-service-0 \
  | rg 'All model files|NOT_FOUND|Warming up|Building TensorRT engine|warmup|Server listening|encountered an issue|Out of memory'
```

On hosts where kubelet log retrieval yields HTTP 502, read the CRI log on the node that owns the pod. Re-discover the UID after each recreation. In a multi-node environment, choose the pod's listed node and matching container log.

```bash
pose_pod=rs-nvidia-pose-estimator-service-0
pose_ns=app-resources
pose_uid=$(sudo k3s kubectl -n "$pose_ns" get pod "$pose_pod" -o jsonpath='{.metadata.uid}')
pose_container=rs-nvidia-pose-estimator-service
pose_restart=$(sudo k3s kubectl -n "$pose_ns" get pod "$pose_pod" \
  -o jsonpath='{.status.containerStatuses[0].restartCount}')
pose_log="/var/log/pods/${pose_ns}_${pose_pod}_${pose_uid}/${pose_container}/${pose_restart}.log"
sudo cat "$pose_log" \
  | rg 'All model files|depth_source:|NOT_FOUND|Warming up|Building TensorRT engine|warmup|Server listening|encountered an issue|Out of memory'
```

Accept stable `1/1 Running` and zero new restarts alongside the application readiness markers. The Pod can report `1/1` before GPU warmup completes. Look for successful FoundationPose and SAM 3 warmup, `Staged resident warmup completed`, and `Server listening` on the reported gRPC port. Check that the Service has a ready endpoint on that port. The Lab BB-01 `DEPTH_SOURCE_HARDWARE` setup uses direct sensor depth and skips the FoundationStereo engine warmup. Its bundle remains part of the configured model asset set. First startup took 355.7477 seconds on the original RTX 3090. While waiting for the listener, check the current log, engine file growth and GPU activity at intervals.

```bash
sudo k3s kubectl --request-timeout=8s -n app-resources get endpointslices \
  -l kubernetes.io/service-name=rs-nvidia-pose-estimator-service \
  -o 'custom-columns=NAME:.metadata.name,READY:.endpoints[*].conditions.ready,PORT:.ports[*].port'
```

```bash
sudo k3s kubectl -n app-resources get pod rs-nvidia-pose-estimator-service-0 -o wide
sudo k3s kubectl -n app-resources describe pod rs-nvidia-pose-estimator-service-0
nvidia-smi --query-gpu=name,utilization.gpu,memory.used --format=csv
weight_root=/var/lib/file-storage/service_volumes/intrinsic/nvidia_pose_estimator
sudo find "$weight_root" -type f -name '*.plan' -printf '%TY-%Tm-%Td %TT %s %p\n' | sort
```

Pause before registration if restart counts grow, Pod state reports `OOMKilled`, or logs report a missing model or engine failure. If successive checks show idle GPU, unchanged logs, and no engine file progress, inspect Pod events and free space before deciding on a retry. The optional TCP check uses the current Pod IP and the port printed in its logs.

```bash
pod_ip=$(sudo k3s kubectl -n app-resources get pod rs-nvidia-pose-estimator-service-0 \
  -o jsonpath='{.status.podIP}')
timeout 5s bash -c 'exec 3<>"/dev/tcp/$1/$2"' _ "$pod_ip" 9090
```

Use the actual port if a later runtime reports a different one. TCP proof establishes reachability. A camera request proves real inference.

## 4. Register the workpiece and test the camera

From `"$ROOT/src/intrinsic-omts"`, check the asset list for the estimator ID used by the active app config. If Lab BB-01's `ai.intrinsic.raw_stock_2x3x5_estimator_text` is missing, register it after its scene-object CAD is installed. This command associates the CAD data and the `cuboid` text prompt, then saves a new DataAsset. The `Training Job` log messages describe this registration workflow. The build may fetch missing Bazel dependencies on a new host.

```bash
bazel run @intrinsic-core//intrinsic_perception/intrinsic/perception/service/ioc_train_service/tools:register_using_ioc_train_service -- \
  --address="localhost:17080" \
  --scene_object_id="ai.intrinsic.raw_stock_2x3x5" \
  --pose_estimator_id="ai.intrinsic.raw_stock_2x3x5_estimator_text" \
  --refinement_iters=5 \
  --confidence_threshold=0.15 \
  --visibility_threshold=0.15 \
  --text_prompt="cuboid"
```

```bash
inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version \
  | rg '^ai\.intrinsic\.raw_stock_2x3x5_estimator_text\.'
```

Require `Complete! Pose estimator ai.intrinsic.raw_stock_2x3x5_estimator_text saved.` and a matching live asset. `Build completed successfully` only proves the client built. The original command used `localhost:17080` and a cluster-local CAD `intcas://` reference, with no external download link visible in the terminal transcript.

The standalone inference check captures the wrist camera at its current pose. Use it when the stock is already visible, or let the complete cycle position the camera at `root/view` and use that operation's pose-service logs to verify inference. The checked-in `run_pose_estimation` defaults to RGB and depth sensors `1,4` for the Orbbec Gemini. A separate camera test is optional when the complete cycle will provide positive evidence.

```bash
bazel run @intrinsic-core//intrinsic_perception/intrinsic/perception/service/ioc_pose_estimator:run_pose_estimation -- \
  --address="localhost:17080" \
  --service_name="nvidia_pose_estimator_service" \
  --camera_name="orbbec_camera" \
  --pose_estimator_id="ai.intrinsic.raw_stock_2x3x5_estimator_text"
```

The standalone check passes when `Total detections:` is at least 1 and the returned pose is for the stock. Some CLI error paths return after printing the error, so treat exit code alone as insufficient. `NOT_FOUND` means inspect the named asset or service. `UNAVAILABLE` means verify the running pod and listener. If there are zero detections, check the camera pose, workpiece visibility, sensor IDs, service logs and prompt before changing thresholds.

## 5. Open a visualizer

### Gazebo Jetty on Ubuntu 24.04 Desktop

Gazebo shows the physical simulation, including workpiece movement and contact. Use an existing connected window if available. Otherwise install Gazebo Jetty from OSRF on the same Ubuntu 24.04 or supported Ubuntu 26.04 desktop host unless you have a separate tested Transport route. In the reference project Gazebo server Sim 10.5.0 and GUI Sim 10.7.0 shared the Sim 10 major version. Match the major version selected by the checked-out simulator package. See [Gazebo's Ubuntu packaging](https://gazebosim.org/docs/jetty/install_ubuntu/) and its [ROS pairing matrix](https://gazebosim.org/docs/jetty/ros_installation/#summary-of-compatible-ros-and-gazebo-combinations).

```bash
stage=$(mktemp -d)
curl --proto '=https' --proto-redir '=https' -fL \
  https://packages.osrfoundation.org/gazebo.gpg -o "$stage/gazebo.gpg"
gpg --batch --show-keys --with-fingerprint "$stage/gazebo.gpg"
```

Confirm the key against the current official repository guidance before writing it. The verified key in step 41 was `D2486D2DD83DB69272AFE98867170598AF249743`. Keep signature verification enabled and confirm any changed key through OSRF.

```bash
sudo install -m 0644 "$stage/gazebo.gpg" /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
. /etc/os-release
printf 'deb [arch=%s signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] https://packages.osrfoundation.org/gazebo/ubuntu-stable %s main\n' \
  "$(dpkg --print-architecture)" "$VERSION_CODENAME" \
  | sudo tee /etc/apt/sources.list.d/gazebo-stable.list
sudo apt update
sudo apt install --no-remove gz-jetty
dpkg-query -W gz-jetty gz-sim10-cli libgz-sim10-gui libgz-sim10-plugins-gui
/usr/bin/gz sim --versions
```

Check the world discovery and mesh path. The hostPath is deployment-specific. If it is missing, first inspect the existing volume and Gazebo logs. The upstream tutorial has a separate older-build mesh-copy workaround, which is unnecessary when the pinned release exposes the hostPath.

```bash
sudo k3s kubectl -n app-resources get pod rs-gazebo-simulator-0 -o wide
sudo k3s kubectl -n app-resources get pod rs-gazebo-simulator-0 \
  -o jsonpath='{range .spec.containers[*].env[?(@.name=="GZ_PARTITION")]}{.name}{"="}{.value}{"\n"}{end}{range .spec.volumes[*]}{.name}{"\t"}{.hostPath.path}{"\n"}{end}'
GZ_PARTITION=intrinsic_sim timeout 8s /usr/bin/gz service -l \
  | rg '^/world/[^/]+/(scene/info|state|control)$'
GZ_PARTITION=intrinsic_sim timeout 8s /usr/bin/gz topic -l \
  | rg '^/world/[^/]+/(scene/info|dynamic_pose/info)$|^/orbbec_camera/rgb$'
```

```bash
mesh_dir=$(sudo k3s kubectl -n app-resources get pod rs-gazebo-simulator-0 \
  -o jsonpath='{.spec.volumes[?(@.name=="gzserver-meshes-volume")].hostPath.path}')
test -n "$mesh_dir" && test -d "$mesh_dir"
if [ -d "$mesh_dir" ] && [ ! -e /mnt/gzserver-meshes ] && [ ! -L /mnt/gzserver-meshes ]; then
  sudo ln -s "$mesh_dir" /mnt/gzserver-meshes
fi
ls -ld /mnt/gzserver-meshes
readlink -e /mnt/gzserver-meshes
GZ_PARTITION=intrinsic_sim /usr/bin/gz sim -g
```

`-g` opens the GUI client for the existing server. World discovery, the connected GUI process, and an on-screen scene are separate checks. If the GUI is empty, confirm the world topics, inspect `GZ_PARTITION`, and compare the resolved link to the current Pod hostPath. Replace a confirmed stale symlink only when the user requests repair and the current target exists. Use `sudo ln -sfnT "$mesh_dir" /mnt/gzserver-meshes` after confirming `test -L /mnt/gzserver-meshes`. Preserve a real directory and inspect its contents. A simulator log mentioning `noop.go` is a cue to verify that the deployed solution is in `sim` mode. The SSH TCP forward in the RViz section serves Zenoh.

### RViz on Ubuntu 24.04 Desktop with ROS 2 Jazzy

RViz displays the software's belief world through the Intrinsic ROS bridge and Zenoh. Ubuntu 24.04 Noble uses Jazzy. The default ROS Jazzy `ros_gz` pairing is Gazebo Harmonic. The standalone Jetty GUI connects directly via Gazebo Transport. [Jazzy Ubuntu deb setup](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)

On a fresh Noble viewer, enable Universe and install the signed ROS APT source package. The reference host verified version `1.3.0` against GitHub's release asset metadata. Use the matching package for the target OS. When the pinned asset metadata or digest is unavailable, retrieve the authenticated source package per the official setup docs.

```bash
sudo apt install -y software-properties-common
sudo add-apt-repository -y universe
ros_stage=$(mktemp -d)
ros_pkg=ros2-apt-source_1.3.0.noble_all.deb
ros_release=1.3.0
curl -fsSLo "$ros_stage/release.json" \
  "https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/tags/$ros_release"
curl -fsSLo "$ros_stage/$ros_pkg" \
  "https://github.com/ros-infrastructure/ros-apt-source/releases/download/$ros_release/$ros_pkg"
ros_digest=$(python3 -c '
import json, re, sys
data = json.load(open(sys.argv[1]))
digest = next(a.get("digest") or "" for a in data["assets"] if a["name"] == sys.argv[2])
if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
    raise SystemExit("release metadata lacks the expected SHA-256")
print(digest.partition(":")[2])
' "$ros_stage/release.json" "$ros_pkg")
test -n "$ros_digest" &&
  printf '%s  %s\n' "$ros_digest" "$ros_stage/$ros_pkg" | sha256sum -c - &&
  sudo dpkg -i "$ros_stage/$ros_pkg"
```

```bash
sudo apt update
sudo apt install -y build-essential cmake curl python3-dev \
  ros-jazzy-desktop ros-jazzy-rmw-zenoh-cpp \
  ros-jazzy-ament-cmake ros-jazzy-rosidl-default-generators ros-jazzy-rosidl-default-runtime
```

The pinned bridge emits `service:///flowstate_get_resource:/gltf/...`. The supplied [Jazzy setup helper](../scripts/setup-rviz-jazzy.sh) builds a local `GetResource` ROS interface overlay, a loopback-only HTTP mesh proxy at `127.0.0.1:8123`, an RViz config and two launchers. The proxy forwards rewritten markers to `/workcell_markers_http` so Jazzy can fetch them. Set `RVIZ_DIR` if an alternate install location is needed.

```bash
skill_dir="${CODEX_HOME:-$HOME/.codex}/skills/intrinsic-core-deployment"
bash "$skill_dir/scripts/setup-rviz-jazzy.sh"
```

Run the proxy and then RViz from two separate terminals. The clean shell avoids mixing Conda libraries with ROS. `start-rviz.sh` runs `choom -n 1000 -- ros2 run rviz2 rviz2` with the generated config. Use the desktop session's display. The proxy and RViz both run on the visualization host.

```bash
env -u LD_LIBRARY_PATH -u PYTHONPATH -u BASH_ENV PATH=/usr/bin:/bin \
  /bin/bash --noprofile --norc "${RVIZ_DIR:-$HOME/.local/share/intrinsic-rviz}/start-mesh-proxy.sh"
```

```bash
env -u LD_LIBRARY_PATH -u PYTHONPATH -u BASH_ENV PATH=/usr/bin:/bin \
  /bin/bash --noprofile --norc "${RVIZ_DIR:-$HOME/.local/share/intrinsic-rviz}/start-rviz.sh"
```

Accept `Global Status: OK`, `OMTS Meshes: OK`, scene and robot visible, `Fixed Frame: root`, and `MarkerArray` subscribing to `/workcell_markers_http` with `Transient Local` durability. In the recorded check, 18 markers referenced 17 distinct meshes and all returned HTTP 200. If `librmw_zenoh_cpp.so` is missing, check that its package is installed. If `libzenohc.so` is missing after installation, source `/opt/ros/jazzy/setup.bash` in a clean new shell and check `ldd /opt/ros/jazzy/lib/librmw_zenoh_cpp.so`. The ROS setup loads the vendor library directory. Use Orbit with the focal point centered on the cell to rotate around the workcell. Use the FPS view controller to rotate the viewer's own heading. Orbit and FPS affect the viewer camera.

```bash
source /opt/ros/jazzy/setup.bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:17447"]'
ros2 service list --no-daemon --spin-time 3 -t | rg /flowstate_get_resource
markers=$(ros2 topic echo --no-daemon --once --timeout 20 --full-length \
  --qos-durability transient_local /workcell_markers_http visualization_msgs/msg/MarkerArray)
urls=$(printf '%s\n' "$markers" | awk '$1 == "mesh_resource:" && $2 ~ /^http:/ {print $2}' | sort -u)
test -n "$urls"
while IFS= read -r url; do
  curl --noproxy 127.0.0.1 --max-time 20 -fsS -o /dev/null \
    -w '%{http_code} %{size_download} bytes\n' "$url"
done <<< "$urls"
```

When both `/tf` and the marker topic are missing, check the bridge and router on the simulation host, then the actual loopback Zenoh connection and topic discovery on the visualization host. K3s can forward port `17447` without showing a userspace listener. For HTTP 503 or 504, check `/flowstate_get_resource`, proxy logs, and loopback routing. For address already in use, `ss -ltnp 'sport = :8123'` identifies the existing listener. For `service:///… could not load`, confirm RViz subscribes to `/workcell_markers_http` and the proxy is forwarding.

```bash
sudo k3s kubectl -n app-resources get pod rs-flowstate-ros-bridge-0
sudo k3s kubectl -n app-intrinsic-base get svc zenoh-router-host
timeout 5s bash -c ': </dev/tcp/127.0.0.1/17447'
ros2 topic info /workcell_markers --verbose --no-daemon --spin-time 2
```

Run the bundled verifier from the same configured Jazzy shell to check GLB headers and the two specific markers reported missing in Lab BB-01.

```bash
skill_dir="${CODEX_HOME:-$HOME/.codex}/skills/intrinsic-core-deployment"
timeout 45s /usr/bin/python3 -u "$skill_dir/scripts/verify-rviz-meshes.py"
```

After reboot the bridge may report `GRPC_CHANNEL_TRANSIENT_FAILURE` and `current state unconfigured` even while its Pod is Ready. Check that Istio and Executive are Ready and that `/workcell_markers` has zero publishers. Inspect the bridge log or its local CRI log if kubelet retrieval is blocked.

```bash
kubectl -n app-resources get pod rs-flowstate-ros-bridge-0 \
  -o jsonpath='{.metadata.ownerReferences[*].kind}{" "}{.metadata.ownerReferences[*].name}{"\n"}'
kubectl -n app-resources logs rs-flowstate-ros-bridge-0 --tail=80
```

If the startup race is confirmed and repair is requested, verify the bridge StatefulSet owner, recreate its failed Pod, and confirm the mesh and frame checks succeed. Wait for the Pod to reappear before invoking `kubectl wait`.

```bash
kubectl -n app-resources delete pod rs-flowstate-ros-bridge-0 --wait=true --timeout=45s
kubectl -n app-resources wait --for=condition=Ready pod/rs-flowstate-ros-bridge-0 --timeout=90s
timeout 8s ros2 run tf2_ros tf2_echo root ur_module/base_link
```

### Alternative visualization hosts

On Ubuntu 26.04 Desktop, use the [official ROS 2 Lyrical apt setup](https://docs.ros.org/en/lyrical/Get-Started/Installation/Ubuntu-Install-Debs.html) and the upstream tutorial path. The following commands are documented by the pinned tutorial. The project tested the Noble/Jazzy route, so a new Lyrical host needs its own verification.

```bash
sudo apt install -y ros-lyrical-desktop ros-lyrical-rmw-zenoh-cpp
source /opt/ros/lyrical/setup.bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:17447"]'
choom -n 1000 -- ros2 run rviz2 rviz2
```

Set `Fixed Frame` to `root`, add `MarkerArray`, choose `/workcell_markers`, and set durability to `Transient Local`. On Ubuntu 22.04, a separate Ubuntu 24.04 desktop or VM can use Jazzy over an SSH forward if the simulation host is already operational. The native Humble Zenoh types differ from newer ROS distributions. This split-host route requires its own checks. On the viewer host replace `linux@sim-host` with the correct SSH account.

```bash
ssh -NT -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:17447:127.0.0.1:17447 linux@sim-host
```

## 6. Run and verify one load/unload cycle

For the default CNC cell with the Schunk vise, follow [CNC OMTS simulation](cnc-omts-simulation.md) for its estimator and physical load/unload checks.

Check that the active solution is the matching `lab_bb_01` simulation, Gazebo world discovery succeeds, and the estimator is registered. Open or switch to the visualizer first. From the OMTS checkout, submit one cycle. This command moves the local simulated arm, so keep optional jog and gripper smoke tests stopped.

```bash
cd "${INTRINSIC_ROOT:-/data/Intrinsic}/src/intrinsic-omts"
bazel run //src:omts_app -- \
  --address=localhost:17080 \
  --config=configs/lab_bb_01/app_config.yaml \
  --num_cycles=1
```

`--operation_mode=sim` belongs to solution deployment. `omts_app` instead takes an Executive mode override. Its default leaves the Executive's current mode and the successfully observed run used that default on the freshly deployed simulation. If a previous run left the Executive in preview, add `--simulation_mode=reality` to execute against the already verified simulation. `preview` and `fast_preview` show planning results in the belief world without stepping Gazebo. The Lab BB-01 cell has the UR3e and Robotiq gripper. It goes through geometric load, retrieve, and return motions. It omits CNC door, pneumatic vise actuation, and the machine handshake. Some behavior-tree labels contain `Vise` and `Machined Part` because the subtrees are shared.

The following command captures output and the application exit status in a timestamped log. Also retain the operation markers from the Executive, because a recorded Bazel build or CLI success is separate from operation completion.

```bash
log_dir="${INTRINSIC_ROOT:-/data/Intrinsic}/omts-distfiles"
mkdir -p "$log_dir"
cycle_log="$log_dir/omts-cycle-$(date +%Y%m%d-%H%M%S).log"
set -o pipefail
bazel run //src:omts_app -- \
  --address=localhost:17080 \
  --config=configs/lab_bb_01/app_config.yaml \
  --num_cycles=1 2>&1 | tee "$cycle_log"
cycle_status=${PIPESTATUS[0]}
printf 'Application exit status: %d\n' "$cycle_status"
```

Discover the current Executive pod from `app=executive` in the observed namespace. An older failed pod can coexist with a running one. Select the current pod and confirm the run's fresh `Created operation` or `StartOperation` ID. Use a time window that includes the run.

```bash
exec_ns=app-intrinsic-app-chart
exec_pod=$(sudo k3s kubectl -n "$exec_ns" get pods -l app=executive \
  --field-selector=status.phase=Running --sort-by=.metadata.creationTimestamp -o name \
  | tail -n 1 | cut -d/ -f2)
test -n "$exec_pod"
sudo k3s kubectl -n "$exec_ns" logs "$exec_pod" -c executive --since=15m \
  | rg 'Created operation|StartOperation called|Starting execution of skill|Behavior Tree .* has SUCCEEDED|Operation .* has SUCCEEDED|has FAILED'
```

On the correct node, the fallback is the current pod's local CRI log. Use the same filtering and match the new operation ID. Look in the container log directory for rotated runs.

```bash
exec_uid=$(sudo k3s kubectl -n "$exec_ns" get pod "$exec_pod" -o jsonpath='{.metadata.uid}')
exec_restart=$(sudo k3s kubectl -n "$exec_ns" get pod "$exec_pod" \
  -o jsonpath='{.status.containerStatuses[?(@.name=="executive")].restartCount}')
sudo cat "/var/log/pods/${exec_ns}_${exec_pod}_${exec_uid}/executive/${exec_restart}.log" \
  | rg 'Created operation|StartOperation called|Starting execution of skill|Behavior Tree .* has SUCCEEDED|Operation .* has SUCCEEDED|has FAILED'
```

Correlate a successful pose estimate with the recorded operation's start and end times, especially if you skipped the standalone camera check. The same current Pod's local CRI log is available via the `pose_log` derivation in section 3.

```bash
sudo k3s kubectl -n app-resources logs rs-nvidia-pose-estimator-service-0 \
  --since=15m --timestamps \
  | rg 'RunPoseEstimation called|RunPoseEstimation completed.*\([1-9][0-9]* pose estimates\)'
```

### Observed successful Lab BB-01 run, 2026-12-03 (UTC+08)

This is evidence from the original node's Executive and pose-estimator CRI logs. Use the discovery commands above for later hosts.

| Local time | Evidence |
| --- | --- |
| 16:38–16:45 | Pose service recreated after all three assets were installed. FoundationPose and SAM 3 warmed up, then gRPC listened on `9090` at 16:45:31. |
| 16:48:00 | Registration saved `ai.intrinsic.raw_stock_2x3x5_estimator_text`, independently observed in the asset registry. |
| 16:51:48 | Executive started operation `fb83f6ac09f617cf91734c25d2a1f740`. The arm moved to `root/view`, the gripper cleared the view, and RGB-D capture followed. |
| 16:51:52–16:51:55 | Perception used sensor `4` for depth and SAM 3 `cuboid`. One detected mask proceeded to FoundationPose. `RunPoseEstimation completed in 3.319s (1 pose estimates).` Published estimate score was `0.9997`. |
| 16:52:04–16:52:19 | Gripper grasped and attached the stock, executed the load approach, then logged `Release Part in Vise`. |
| 16:52:21–16:52:33 | Executive executed unload approach and logged `Grasp Machined Part` and `Attach raw_stock_2x3x5 to Gripper`. |
| 16:52:47 | `Release Finished Part`, detach, and `Blended Retract to View (pre_grasp -> view)` were executed. |
| 16:52:49 | `Behavior Tree OMTSMachineTendingMasterCycle-572c5958a29b1dba5c66d7009d508f8f has SUCCEEDED` and `Operation fb83f6ac09f617cf91734c25d2a1f740 has SUCCEEDED`. Runtime was about 62 seconds. |

Original evidence came from the Executive and pose service CRI logs. Use the log discovery commands above to locate them. The connected Gazebo GUI and world discovery were separately observed. The shell exit code and final-cycle images are unavailable in the reviewed artifacts. The operation markers establish the simulated cycle result. Keep a screenshot or recording separately when evidence of visual display during the cycle is requested.

Logger warnings like `Attempting to log before logger initialized` and an OTLP exporter `UNAVAILABLE` also appeared in this run. The matching operation still completed successfully. Distinguish telemetry from an actual skill, camera, or Executive operation failure.

### Fast diagnosis if the next cycle fails

For the local Lab BB-01 sequence after a simulator reset, read [Lab BB-01 reset and recovery](lab-bb-01-reset-recovery.md). It covers the ICON socket, the actual wrist camera image, and the verified restart order.

| Symptom | Check and next action |
| --- | --- |
| Bazel stops at `Computing main repo mapping`, fetches fail, or the CLI target never runs | Check elapsed time, Bazel process, and dependency logs. Follow [Incidents](incidents.md) for missing Go modules, archive hashes, TensorRT layers, and stale proxy entries. Keep caches. |
| Estimator `NOT_FOUND` | Verify the exact `_estimator_text` ID in the asset list and that the live service has the three model assets bound. Apply only the missing registration or service restart. |
| `UNAVAILABLE`, timeout, or `no healthy upstream` | Check the named service, GPU device plugin and gRPC listener. For ICON also verify Gazebo is active and the solution was deployed with `--operation_mode=sim`. |
| `0 detections` | Check camera position, RGB-D topics, actual stock position, and model service output. The full cycle moves to `root/view`. The standalone test captures the current pose. Check whether the stock was displaced on a previous try. |
| Unknown `root/pre_place_vise` or another frame | Match the `lab_bb_01` deployment setup to `configs/lab_bb_01/app_config.yaml`. Inspect the scene updates of that setup. |
| Collision, slipped part, or misplaced object after a failed run | Stop and inspect the active operation and viewer before retrying. On an idle local simulation with authorization, `inctl world reset --address localhost:17080` resets the world and restarts simulation from the initial scene. Recheck camera and service readiness before running one cycle. |
| RViz moves but Gazebo remains static | Check simulation mode and use the real execution path in the already sim-deployed workcell. Confirm the GUI is listening on `intrinsic_sim` and on the same current Gazebo world. |

### Optional simulation-only smoke tests

Use a smoke test to isolate a single failure. From the OMTS checkout, inspect the ICON part first. `arm` is the ICON part used for this cell when advertised. `ur_module` is the OMTS object name used for scene motion planning. If the active server reports a different part, rely on the current configuration.

```bash
inctl icon list-parts --address localhost:17080 --instance_name icon
bazel run //tools/jogging:jog_interactive -- \
  --host=localhost --port=17080 --instance=icon --part_name=arm
```

```bash
bazel run //tools/jogging:move_to_frame -- \
  --address=localhost:17080 --frame=view --motion_type=ANY
```

```bash
bazel run //tools/gripper:control_gripper -- \
  --address=localhost:17080 --gripper_type=robotiq --action=open
```

```bash
bazel run //tools/gripper:control_gripper -- \
  --address=localhost:17080 --gripper_type=robotiq --action=close
```

In the pinned source `jog_interactive.py` exposes `--max_velocity` (rad/s, default `0.1`) and a deadman timeout. `move_to_frame.py` exposes `ANY`, `LINEAR`, and `JOINT` interpolation. `control_gripper.py` exposes action and joint position. Only keyboard jogging exposes a velocity flag among these tools. Inspect the tool's checked-out CLI implementation when flags vary by version. Verify the complete cycle through the Executive operation state.
