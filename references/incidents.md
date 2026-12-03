# Deployment incident catalog

Use this reference after a command fails, takes unexpectedly long, or reports readiness that conflicts with the application. It covers the observed Ubuntu 24.04 Noble amd64 deployment of Core `20261022.0` and OMTS `20261102.0`. The source checkout pins and release checksums apply only to that combination. Find corresponding evidence by step number in the project's `intrinsic_core_deployment_log.md` and `terminal1123.md` when available. Use the recorded results to identify which repairs were performed.

Run a diagnostic or an authorized repair at a time. Record the command, relevant output, true exit code if available, and URLs visible in the command or tool output. Exclude credentials and temporary signed query strings. A missing exit code stays unknown. Check current system state before reusing a PID, IP, proxy, cache path, or previous diagnosis. The paths below assume `WORKSPACE` points to the current project's absolute directory.

```bash
WORKSPACE=${INTRINSIC_ROOT:-/data/Intrinsic}
distdir="$WORKSPACE/omts-distfiles"
model_pkg=intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator
```

Jump to a symptom before reading details.

| Symptom | Section |
| --- | --- |
| Clone destination or missing GLB/SDF geometry | 1 |
| Docker Hub EOF, incomplete Istio, stale proxy DNS, or missing GPUs | 2–3 |
| Core release, executable, base services, missing Zenoh volume, CAS, or kubelet 502 | 4–5 |
| Bazel repo mapping, Git/Go/OCI dependency failures, or libxml2 | 6–8 |
| Zenoh library or RViz mesh, Gazebo discovery | 9 |
| SAM 3 weights or model exporter | 10 |
| DiskPressure or local registry/backoff | 11 |
| Missing model DataAssets, long TensorRT warmup, or no camera detections | 12 |

## 1. Wrong checkout directory, Git LFS pointers, and mirror scope

Both repositories belong under `$WORKSPACE/src`. Confirm location and pins before cloning or triggering Bazel. The successful OMTS mirror clone used the exact `20261102.0` tag and resolved to `343496162d5994aab22026ec9172d288aeaadd05`. Core `20261022.0` resolves to `50927e35c5c85992b2a4d0b91dabb9cf4172b2d5`. A mirror becoming the clone's `origin` is expected.

```bash
pwd
git -C "$WORKSPACE/src/intrinsic-core" remote get-url origin
git -C "$WORKSPACE/src/intrinsic-core" rev-parse HEAD
git -C "$WORKSPACE/src/intrinsic-omts" remote get-url origin
git -C "$WORKSPACE/src/intrinsic-omts" rev-parse HEAD
git -C "$WORKSPACE/src/intrinsic-omts" lfs ls-files
```

If an SDF or GLB parser reports `No suitable reader found`, inspect the asset header or Git LFS inventory. A text header `version https://git-lfs.github.com/spec/v1` is an unresolved pointer. Configure LFS for the current user, fetch objects from the problem checkout, and verify them.

```bash
sudo apt install -y git git-lfs
git lfs install
git -C "$WORKSPACE/src/intrinsic-omts" lfs pull
git -C "$WORKSPACE/src/intrinsic-omts" lfs fsck
```

For the historical mirror fallback, clone only into an absent destination after explicit authorization. Recheck the upstream tag and commit. Avoid globally rewriting every GitHub repository. Git, Git LFS, Bazel's HTTP downloader, containerd, Go, and Hugging Face use distinct clients and caches.

```bash
git -C "$WORKSPACE/src" clone --branch 20261102.0 \
  https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-omts.git
```

Evidence: steps 2–6 and 30–32. The pinned Getting Started troubleshooting guide describes the missing-LFS failure.

## 2. K3s partially installed, Istio token EOF, and proxy confusion

A `sudo` prompt during `setup_k3s.sh` can occur before there is any cluster. Have the user authenticate in an interactive terminal, then check cluster state before resuming. Run the setup script as the intended local deployment user so user groups and kubeconfig are configured for that user.

```bash
sudo -v
sudo k3s kubectl get nodes -o wide
sudo k3s kubectl get pods -A
sudo k3s kubectl get events -A --sort-by=.metadata.creationTimestamp
sudo k3s ctr -n k8s.io images ls
```

The 2026-11-23 run installed K3s, Helm, k9s, and istioctl, then stopped at `istioctl install` because the Docker Hub token request returned EOF and `istiod` entered `ImagePullBackOff`. The anonymous endpoint test below showed that the terminal's TLS and token request worked. A subsequent authorized Docker pull succeeded, but K3s `istiod` had already recovered before that pull. Docker's daemon proxy and its cache are separate from K3s containerd.

```bash
curl --silent --show-error --output /dev/null --connect-timeout 8 --max-time 20 \
  --write-out 'HTTP %{http_code}\nRemote IP %{remote_ip}\nTLS verify %{ssl_verify_result}\nTotal %{time_total}s\n' \
  'https://auth.docker.io/token?service=registry.docker.io&scope=repository%3Aistio%2Fpilot%3Apull'
sudo docker pull docker.io/istio/pilot:1.29.6
sudo k3s kubectl -n app-ingress get deploy
```

Locate the live proxy layer before changing it. Inspect only nonsensitive values. The configured LAN proxy stopped resolving during later retries. Set `INTRINSIC_PROXY_HOST` to the current proxy hostname when using the DNS check. A separate user proxy, if configured, historically used SOCKS `127.0.0.1:1080` and HTTP `127.0.0.1:8118`. A configured endpoint with no listener will not work. For an authorized comparison use the same URL and finite deadlines across routes. `--noproxy '*'` bypasses explicit HTTP proxy configuration while any underlying VPN route remains active.

```bash
getent ahostsv4 "$INTRINSIC_PROXY_HOST"
ss -ltn
systemctl show docker.service --property=DropInPaths
systemctl show k3s.service --property=DropInPaths
git config --show-origin --get-urlmatch http.proxy https://github.com
curl --silent --show-error --output /dev/null --connect-timeout 8 --max-time 20 \
  --write-out 'HTTP %{http_code}, TLS %{ssl_verify_result}\n' \
  --noproxy '*' https://github.com/
```

A systemd Docker drop-in uses `HTTP_PROXY`, `HTTPS_PROXY`, and `NO_PROXY` under `[Service]`. Inspect existing configuration before changing it. An authorized Docker-only change can be made with `sudo systemctl edit docker`, followed by `sudo systemctl daemon-reload` and a planned `sudo systemctl restart docker`. This affects Docker workloads and does not reconfigure K3s. If only K3s needs repair, inspect its own service and containerd, and preserve loopback, actual node/Pod/Service networks, and cluster DNS destinations in its bypass settings. Avoid a K3s restart merely to repair log viewing.

The successful partial resume applied the current setup script's matching Istio and gateway YAML, then installed the missing Helm components individually. Derive these files from the pinned `intrinsic_runtime/setup_k3s.sh` or rerun the pinned setup script when appropriate. The original temporary paths will not exist on a new host. Use the script's generated files from the interrupted run where available.

```bash
/usr/local/bin/istioctl install -f "$ISTIO_CONFIG" --skip-confirmation
kubectl apply -f "$GATEWAY_CONFIG"
helm upgrade --install prometheus-operator-crds \
  oci://ghcr.io/prometheus-community/charts/prometheus-operator-crds --version 30.0.1
helm upgrade --install chart-assignment-controller \
  oci://us-docker.pkg.dev/cloud-robotics-releases/charts/chart-assignment-controller \
  --version 0.1.0-cf378be --set webhook.enabled=false
kubectl -n app-ingress get deploy
kubectl get crd prometheuses.monitoring.coreos.com chartassignments.apps.cloudrobotics.com
helm list -A
```

Require node Ready, both Istio deployments Ready, ingress gateway configuration present, and the CRD/controller present before starting Core. Evidence: steps 7–14. The original setup also fetched K3s `v1.36.2+k3s1`, Helm `v4.2.3`, k9s `v0.51.0`, and Istio `1.29.6`.

## 3. Kernel still loads the old NVIDIA driver or GPU plugin image is slow

A successful APT installation can leave the running kernel on its previous NVIDIA module. In the recorded first attempt, package driver `595.99.02` and toolkit `1.20.2-1` were installed, but the kernel still used `580.159.03`. The script stopped before K3s GPU configuration. Reboot only when that condition warrants it and the user authorizes the disruption. Docker or K3s restarts do not replace the live kernel module.

```bash
cat /proc/sys/kernel/random/boot_id
cat /sys/module/nvidia/version
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader
sudo k3s kubectl get nodes
sudo k3s kubectl -n kube-system get daemonset nvidia-device-plugin
sudo k3s kubectl get nodes -o custom-columns='NAME:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'
```

After reboot, a changed boot ID and matching loaded driver established host recovery. The authorized `sudo "$WORKSPACE/src/intrinsic-core/intrinsic_runtime/setup_nvidia.sh"` then reached the NVIDIA plugin rollout; `nvcr.io/nvidia/k8s-device-plugin:v0.20.1` timed out on a layer from `layers.nvcr.io`. Check events before retrying. Later background retries produced a Ready plugin and 48 allocatable **time-sharing slots** on one RTX 3090. The portable acceptance check is a Ready device plugin and positive allocatable GPU, with the script's exit recorded separately where available.

```bash
sudo k3s kubectl -n kube-system rollout status daemonset/nvidia-device-plugin --timeout=120s
sudo k3s kubectl -n kube-system get events --sort-by=.metadata.creationTimestamp
```

Evidence: steps 17, 18, 33, and 34. The script's final successful exit was never captured on the original host.

## 4. Core release downloads, local archive, and CLI permissions

Symptoms were GitHub `SSL_ERROR_SYSCALL`, ghfast `429 Too Many Requests` with 16 parallel segments, interrupted direct and mirrored `inctl` transfers, and duplicate aria2 processes writing the same output. Test direct and mirror separately. Leave TLS verification enabled. Resume the same artifact under a single writer. If an old signed redirect has expired, start from the canonical release URL again.

```bash
distdir="$WORKSPACE/omts-distfiles"
mkdir -p "$distdir"
pgrep -a aria2c
sha256sum "$distdir/intrinsic-base-linux-amd64.tar"
tar -tf "$distdir/intrinsic-base-linux-amd64.tar" | sed -n '1,20p'
```

For the matching `20261022.0` Linux amd64 release, the base archive has 1,391,288,320 bytes and SHA-256 `f5c560ff1189f96f05bb949133b134907ba977cb6f26b5fbdab582fa3b7ccd67`. The later successful recovery used direct HTTPS with four connections and checksum enforcement. Set an appropriate persistent staging volume and verify it is writable.

```bash
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  aria2c --no-conf=true --continue=true --max-connection-per-server=4 --split=4 \
  --file-allocation=none --auto-file-renaming=false --check-integrity=true \
  --checksum=sha-256=f5c560ff1189f96f05bb949133b134907ba977cb6f26b5fbdab582fa3b7ccd67 \
  --dir="$distdir" --out=intrinsic-base-linux-amd64.tar \
  https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/intrinsic-base-linux-amd64.tar
```

The officially matching `inctl` SHA-256 was `71267364b311ea5ef6ad96dcc520f5305debb0995f9c877abb77f801524d5b7c`. The user's verified file was chmodded from `0664` to `0775` after initial `Permission denied` and executed as `Inctl version: unknown`. Check the release digest, ELF architecture, mode, and live API. For initial installation from a verified staging file, `sudo install -m 0755 /path/to/verified/inctl-linux-amd64 /usr/local/bin/inctl` establishes the mode. If an executable is still rejected, also check the mount options.

```bash
stat -Lc '%s %A %n' /usr/local/bin/inctl
file -L /usr/local/bin/inctl
sha256sum /usr/local/bin/inctl
findmnt -T /usr/local/bin/inctl -o TARGET,OPTIONS
/usr/local/bin/inctl version
inctl asset list --address=localhost:17080 --output_type=id_version
```

Evidence: steps 19–22, 25–28, and 43. The official release metadata was read from `https://api.github.com/repos/intrinsic-ai/intrinsic-core/releases/tags/20261022.0`.

## 5. Base chart hangs, missing `/var/apps`, CAS errors, and kubelet 502

Get events and workload state before editing configuration. The original wait had two independent blockers. A volume event identified `/var/apps` missing for Zenoh storage, and K3s containerd was retrying a Zenoh registry layer. After the authorized `sudo mkdir -p /var/apps` and registry retry, `zenoh-router` reached `2/2` and the installer saw all 16 Pods running. A temporarily failing `world-updater` had to be verified after the dependencies came up. Docker proxy settings are irrelevant to an already recovering K3s pull.

```bash
sudo k3s kubectl -n app-intrinsic-base get pods -o wide
sudo k3s kubectl -n app-intrinsic-base get events --sort-by=.metadata.creationTimestamp
sudo k3s kubectl get chartassignments
sudo k3s ctr -n k8s.io images ls | grep -E 'zenohd|gcr\.io/local|localhost:17127'
```

If `get pods` works while `kubectl logs` returns proxy `502` for node port `10250`, obtain logs from the matching running container through the local node. Query the current Pod UID and derive its log path. Startup logs from an older crash can still be useful if preserved.

```bash
namespace=app-intrinsic-base
pod=REPLACE_WITH_CURRENT_POD_NAME
pod_uid=$(sudo k3s kubectl -n "$namespace" get pod "$pod" -o jsonpath='{.metadata.uid}')
sudo find "/var/log/pods/${namespace}_${pod}_${pod_uid}" -maxdepth 2 -type f -name '*.log' -print
sudo k3s crictl ps -a
```

Use the matching log path with `sudo tail -n 100 /path/to/container/0.log`. A K3s proxy remains in effect even if the interactive shell unsets its own proxy. Compare `inctl`, chart, and Pod status to determine whether 502 is limited to log retrieval.

The pinned tutorial's CAS `Unimplemented` error points to a missing base service. Check `artifacts-deployment` and `data-store` first. A Unix-socket `connection refused` from the already deployed artifact service is separate from a release download. Check K3s/containerd and the artifact Deployment before considering a targeted, authorized replacement of the affected artifact Pod. The tutorial also lists a changed node IP as a possible cause of service ClusterIP refusal. Recheck node addresses, Service endpoints, and logs before considering any reinstall. Startup dates, historical IPs, and unrelated proxy errors do not justify destructive recovery.

Evidence: steps 23, 24, and 44 and the pinned Getting Started troubleshooting table.

## 6. Bazel appears idle, Git checkout times out, or dependency mirrors return 404

`Computing main repo mapping` is Bzlmod resolving external module and repository mappings. A small OMTS checkout is compatible with a much larger build because Bazel fetches Git LFS, toolchains, Go modules, release bundles, Debian packages, and OCI images into its output base and repository cache. Inspect the active process and latest errors. A quiet terminal alone does not establish a hang.

```bash
pgrep -af 'bazel|git-lfs|git fetch|java'
ps -eo pid,ppid,etime,stat,comm --sort=ppid
tail -n 80 "$WORKSPACE/omts-distfiles/step36-bazel.log"
ls -ld "$WORKSPACE/src/intrinsic-omts"/bazel-*
```

Run `bazel info output_base repository_cache` only when the workspace command is idle, as a second Bazel client may wait on the same lock. A historical workspace could have the real output base under the home cache, with convenience symlinks under `src/intrinsic-omts`. Keep those links intact during recovery.

A failed project mirror URL alone may be a harmless fallback. The first checkout actually timed out during the Git rule's `git reset --hard` with LFS. The Git rule discarded `GIT_CONFIG_COUNT` in step 31. A temporary `GIT_CONFIG_GLOBAL` file with an exact `insteadOf` rewrite and a verified LFS object store solved the checkout in step 32. It did not repair the separate release-bundle HTTP failures. Use purpose-limited configuration where possible.

```bash
cd "$WORKSPACE/src/intrinsic-omts"
gitconfig=$(mktemp)
git config --file "$gitconfig" \
  'url.https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-core.git.insteadOf' \
  'https://github.com/intrinsic-ai/intrinsic-core.git'
git -C "$WORKSPACE/src/intrinsic-core" lfs fsck
# Set this only if a standalone matching, verified LFS store already exists.
git config --file "$gitconfig" lfs.storage "$LFS_STORE"
GIT_CONFIG_GLOBAL="$gitconfig" bazel run //:omts_solution --config=lab_bb_01 \
  --repo_env=GIT_CONFIG_GLOBAL \
  -- --address localhost:17080 --operation_mode=sim
```

Step 32 additionally passed a temporary `--downloader_config=...` with an archive mirror candidate. That option applies to the Bazel HTTP downloader. Check Git and LFS routing separately. Treat `403 Server failed to authenticate`, `618 jwt:expired`, premature EOF, and socket read timeouts as transport failures until the exact failing dependency and URL are identified. Short range replies prove reachability only. Retain valid partial data and bounded retries, with unique output paths per active process.

## 7. Five release bundles, Go EOF, and TensorRT layer failures

The pinned OMTS module declares hashes for four OMTS release bundles at tag `20260922.0` and one MoveIt bundle at `v0.0.4`. Check the module's exact filenames and SHA-256. The original successful step 33 used `curl --noproxy '*' -fSL -C -` and a saved `.part`, then checked SHA-256 before moving into the Bazel distdir. The files are `hand_e_gripper_service.bundle.tar`, `hand_e_gripper_cmd_skill.bundle.tar`, `flowstate_ros_bridge.bundle.tar`, `orbbec_gemini_driver.bundle.tar`, and `moveit_plan_grasp_skill.bundle.tar`. The GitHub origins are `https://github.com/intrinsic-ai/intrinsic-omts/releases/download/20260922.0/` and `https://github.com/intrinsic-ai/intrinsic-moveit/releases/download/v0.0.4/`. These are software assets used for gripper commands, ROS bridging, camera driver, and optional MoveIt planning.

When direct egress to the official releases is verified, the bundled [bundle prefetch helper](../scripts/prefetch-omts-bundles.sh) implements the recorded recovery with a workspace argument. It reads hashes from the pinned OMTS checkout and reuses verified files.

```bash
skill_dir="${CODEX_HOME:-$HOME/.codex}/skills/intrinsic-core-deployment"
bash "$skill_dir/scripts/prefetch-omts-bundles.sh" "$WORKSPACE"
```

```bash
cd "$WORKSPACE/src/intrinsic-omts"
rg -n -A7 'pattern = ".*bundle\.tar"' MODULE.bazel
# Set asset, origin, and digest from the matching block, then repeat per file.
curl --noproxy '*' -fsSL -C - --connect-timeout 15 --speed-limit 1024 --speed-time 90 \
  -o "$distdir/$asset.part" "$origin/$asset"
printf '%s  %s\n' "$digest" "$distdir/$asset.part" | sha256sum -c - &&
  mv -- "$distdir/$asset.part" "$distdir/$asset"
```

The next distinct failure was `golang.org/x/sys@v0.48.0` returning `unexpected EOF`. Stage `.info`, `.mod`, and `.zip` from the official module proxy at the canonical file paths. Use the Go SDK selected by Bazel and check both values from `go mod download -json` against the pinned Core `go.sum`. Keep the Go checksum database enabled as configured.

```bash
module="golang.org/x/sys"
version="v0.48.0"
go_proxy="$distdir/go-proxy"
mkdir -p "$go_proxy/$module/@v"
for suffix in info mod zip; do
  relative="$module/@v/$version.$suffix"
  curl --noproxy '*' -fSL --connect-timeout 15 \
    -o "$go_proxy/$relative.part" "https://proxy.golang.org/$relative" || break
  mv -- "$go_proxy/$relative.part" "$go_proxy/$relative"
done
GOPROXY="file://$go_proxy,off" go mod download -json "$module@$version"
rg -F "$module $version" "$WORKSPACE/src/intrinsic-core/go.sum"
```

Separate the build-time `nvcr.io/nvidia/tensorrt` OCI pull from the K3s NVIDIA plugin pull. The TensorRT rule returned `401/403`, the configured Google mirror returned `404`, and the previous proxy returned `509` for a separate Debian download where direct HTTPS returned `206`. Inspect the OCI image/index digest in Core's `MODULE.bazel` and Bazel's reported amd64 manifest. Use the registry-produced token per its HTTPS `WWW-Authenticate` Bearer challenge. Fetch only missing descriptor blobs, writing partial data on the persistent volume. Verify exact expected sizes and digest against the image manifest before putting compressed blobs under the exact basename `sha256:<digest>` in the distdir. Obtain a fresh redirect and keep credentials out of terminal records.

The original `omts-distfiles/fetch-step35.py` used 32 MiB range fetches, validated `Content-Range`, bounded per-part retries, and atomic final SHA-256 verification. The bundled [TensorRT layer fetcher](../scripts/fetch-tensorrt-layers.py) retains that strategy and accepts explicit cache and destination paths. Use Python 3.11+ with `requests` and verified direct egress. Discover the Bazel content-addressable store holding the pinned index and its amd64 manifest. Invoke one fetcher per distdir. Partial ranges and assembled files temporarily need space for both copies.

```bash
skill_dir="${CODEX_HOME:-$HOME/.codex}/skills/intrinsic-core-deployment"
find "$HOME/.cache/bazel" -path '*/content_addressable/sha256/94aa793e6db548940168186172b5acbe413cae9e56f7a656d171cd0dd9b6a869/file'
# Set bazel_sha256_dir to the matching content_addressable/sha256 directory.
python3 "$skill_dir/scripts/fetch-tensorrt-layers.py" "$bazel_sha256_dir" "$distdir/tensorrt"
```

The verified run populated the three following pinned amd64 layer files, totaling 4,838,795,749 bytes. The OCI client example is an untested alternative for creating the same digest-verified output if the registry supports it.

```bash
rg -n -A8 'name = "tensorrt"' "$WORKSPACE/src/intrinsic-core/MODULE.bazel"
# Set image_digest from the Module pin and verify the selected linux/amd64 manifest.
skopeo --override-os linux --override-arch amd64 copy --preserve-digests \
  "docker://nvcr.io/nvidia/tensorrt@$image_digest" "oci:$distdir/ngc-stage:tensorrt"
mkdir -p "$distdir/tensorrt"
for digest in \
  331554c3ba12ec012b0251af1696dbeaf99ed95bb44e7f9507e0f045efd5df95 \
  afa5b69c2f5ac1f5ac2465ea4f3fa455f1dcd32d363ba9bf145f310a8e6bdefc \
  f7e8c93ed0a3ec5501f4ee34b3f78936c0505f9799d3c1a15a03a25f2a7371f3; do
  file="$distdir/ngc-stage/blobs/sha256/$digest"
  printf '%s  %s\n' "$digest" "$file" | sha256sum -c - || break
  cp -- "$file" "$distdir/tensorrt/sha256:$digest"
done
```

The successful retry cleared both uppercase and lowercase explicit proxy variables for that command, used persistent temporary space and both distdirs, and supplied the local Go proxy with an authorized public fallback. It built, processed assets, deployed, then waited for readiness. Reuse a completed deployment when it is already healthy.

```bash
cd "$WORKSPACE/src/intrinsic-omts"
mkdir -p "$distdir/deploy-tmp"
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  TMPDIR="$distdir/deploy-tmp" \
  bazel run //:omts_solution --config=lab_bb_01 --curses=no --color=no --show_progress_rate_limit=15 \
    --distdir="$distdir" --distdir="$distdir/tensorrt" \
    --repo_env="GOPROXY=file://$distdir/go-proxy,https://proxy.golang.org" \
    -- --address localhost:17080 --operation_mode=sim
```

This command can still fetch missing dependencies. A strict offline run requires prepared K3s and release images, APT dependencies, exact Git/LFS, Bazel binary/repositories, and the Go and OCI assets. The original run produced a Ready Gazebo but did not yet install the inference models. Evidence: steps 30–36 and `omts-distfiles/step33-download.log`, `step34-bazel.log`, `step35-download.log`, and `step36-cluster-verify.log`.

## 8. libxml2 symlink already exists or wrong Bazelisk path

On the Ubuntu 24.04 host `libxml2.so.2` resolved to the distro `libxml2.so.2.9.14`. The tutorial's `.so.2` link to `.so.16` was for its Ubuntu 26.04 LLVM compatibility scenario. `File exists` plus a valid native target on Noble meant the user should keep it. On any host inspect the installed package, SONAME, and actual tool loader error before creating an alias.

```bash
ls -l /usr/lib/x86_64-linux-gnu/libxml2.so.2
readlink -e /usr/lib/x86_64-linux-gnu/libxml2.so.2
ls -l /usr/lib/x86_64-linux-gnu/libxml2.so.16
command -v bazel bazelisk
file -L /usr/bin/bazelisk
readlink -e /usr/bin/bazel
```

For the user-installed Bazelisk on the original host, the authorized `sudo ln -sf /usr/bin/bazelisk /usr/bin/bazel` succeeded after checking the target mode and architecture. Use the selected installation prefix on the new machine and inspect any existing executable before replacing it. Bazelisk's own binary and the real Bazel version from `.bazelversion` are separate download and validation targets.

## 9. APT lock, missing Zenoh library and bad RViz mesh resources

When `Could not get lock /var/lib/dpkg/lock-frontend` appears, identify the real APT process and already available package versions. In the original installation another APT process was working while curl, lsb-release, and gnupg were already installed. Wait for legitimate work when necessary. Deleting the lock file cannot make concurrent package changes safe.

```bash
ps -p "$APT_PID" -o pid,etime,stat,args
dpkg-query -W curl lsb-release gnupg
```

For the observed Noble host use Jazzy packages. `librmw_zenoh_cpp.so` was initially missing. Installation pulled `ros-jazzy-zenoh-cpp-vendor`, but the existing shell still reported `libzenohc.so` absent. Re-source the installed ROS setup in a clean shell, avoiding contaminated Conda library and Python paths where they actually conflict. Check bridge traffic before debugging RViz layout.

```bash
sudo apt install ros-jazzy-desktop ros-jazzy-rmw-zenoh-cpp
source /opt/ros/jazzy/setup.bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:17447"]'
ldd /opt/ros/jazzy/lib/librmw_zenoh_cpp.so
ros2 topic list --no-daemon
timeout 20s ros2 topic echo --once /workcell_markers visualization_msgs/msg/MarkerArray
choom -n 1000 -- ros2 run rviz2 rviz2
```

Messages may flow while RViz `MarkerArray` shows `could not load [service:///flowstate_get_resource:...]`. The running bridge publishes a `service://` resource URL that Jazzy's RViz did not resolve. The tested fix regenerated the actual `GetResource.srv` interface from the running bridge under Jazzy, then used a loopback-only HTTP mesh proxy at `127.0.0.1:8123` to republish the converted `/workcell_markers_http` topic. Select that topic with a MarkerArray display and set Fixed Frame to `root`. The recorded local validation had 18 markers, 17 unique GLB files, HTTP 200 for each mesh, and a rendered robot and workcell. The pinned project visualization guide contains the reproducible interface/proxy implementation. Historical helpers lived under `$WORKSPACE/rviz-jazzy`. Check those scripts before using the local names below.

```bash
sudo k3s crictl ps | grep flowstate
sudo k3s crictl exec "$BRIDGE_CONTAINER_ID" \
  cat /opt/ros/lyrical/share/resource_retriever_interfaces/srv/GetResource.srv
systemctl --user is-active intrinsic-rviz-jazzy-mesh.service intrinsic-rviz-jazzy-view.service
timeout --signal=INT --kill-after=3 40s python3 -u "$WORKSPACE/rviz-jazzy/verify_meshes.py"
```

Gazebo and RViz can coexist. The Gazebo server and desktop GUI use Gazebo Transport with matching Sim 10 major versions on the tested host. Jazzy RViz uses the existing Zenoh ROS bridge. It does not require installing a Jazzy-to-Jetty `ros_gz` integration. The tested OSRF package installed Jetty `1.0.0-2~noble`, Sim GUI `10.7.0`, and the server used `10.5.0`. Query the current service and mesh path before creating a link. If running a GUI, use an existing desktop session.

```bash
dpkg-query -W gz-jetty gz-sim10-cli ros-jazzy-desktop ros-jazzy-rmw-zenoh-cpp
/usr/bin/gz sim --versions
readlink -e /mnt/gzserver-meshes
GZ_PARTITION=intrinsic_sim timeout 10s /usr/bin/gz service -l
GZ_PARTITION=intrinsic_sim /usr/bin/gz sim -g
```

Evidence: steps 37–39 and 41. Bridge interface and GUI dependencies are version-specific. The original GUI was later confirmed connected to `/world/default` and its current world services.

## 10. SAM 3 download is interrupted, stalled, or points to the wrong proxy

The SAM 3 export first failed at fetching fixed Git commit `608457d816009fc369a02c692f27efdd7256b442`. Git still used a URL-specific proxy and could not resolve `proxy.example.invalid`. A later HTTPS weight transfer closed early at 35,731,711 of 2,139,342,241 advertised bytes. Use the script's pinned asset and its checksum to identify completion. The final successful script transferred and reconstructed the pinned weight using Xet. The final file was 3,450,062,241 bytes with SHA-256 `9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e`. Different transfer log counters do not determine the final file's correctness.

The mirror probe returned `308` to official Hugging Face. Require the user's authorized account and accepted model terms; use `hf auth login` interactively and `hf auth whoami` to check the current identity. Do not pass a credential to a third-party mirror or record it. Use the official endpoint with the script's version pin. Monitor a long install by looking at the current command, log and cache growth. If Git fetch still uses the stale URL-specific proxy, clear it only for the current export. The example supposes OS-level direct HTTPS was diagnosed as working.

```bash
git config --show-origin --get-urlmatch http.proxy https://github.com
pgrep -af 'prepare_sam3_models|uv|hf_xet|git fetch|aria2c'
du -sh "$distdir/pose-estimator"/{hf-hub,hf-xet,uv-cache}
df -h "$distdir"
model_pkg=intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator
export_dir="$distdir/pose-estimator"
models_dir="$export_dir/models"
mkdir -p "$export_dir/tmp"
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com.proxy GIT_CONFIG_VALUE_0= \
  HF_ENDPOINT=https://huggingface.co HF_HUB_DISABLE_XET=0 \
  HF_HUB_CACHE="$export_dir/hf-hub" HF_XET_CACHE="$export_dir/hf-xet" \
  UV_CACHE_DIR="$export_dir/uv-cache" TMPDIR="$export_dir/tmp" \
  bash "$WORKSPACE/src/intrinsic-core/$model_pkg/scripts/prepare_sam3_models.sh" \
    --output-dir "$models_dir" --venv-dir "$export_dir/venv"
```

Validate four ONNX graphs and the compressed word list. A fresh interpreter with `onnx` from the export environment can check each large file by path.

```bash
"$export_dir/venv/bin/python" -c 'import sys, onnx; [onnx.checker.check_model(path) for path in sys.argv[1:]]' \
  "$models_dir"/sam3_{vision_encoder,text_encoder,mask_decoder,box_decoder}.onnx
gzip -t "$models_dir/bpe_simple_vocab_16e6.txt.gz"
```

For FoundationPose/FoundationStereo Bazel repository errors found in original pasted logs, failures at both NVIDIA NGC and Hugging Face showed `Unknown host: proxy.example.invalid`. Three public NVIDIA weight URLs replied on direct checks. Reuse already verified files or retry the pinned repositories with the same bounded per-command proxy override and persistent distdir after confirming connectivity. The pinned build uses `NVIDIA_POSE_ESTIMATOR_MODELS_DIR` only as a Bazel repository environment variable for the model build and requires exact SAM 3 filenames.

Evidence: step 40 and the model build attachment. The original sources were the gated `facebook/sam3` Hugging Face repository, GitHub `facebookresearch/sam3` pinned commit, `intrinsic-opensource/foundationpose_perception_pipeline` export code, PyPI, and NVIDIA NGC.

## 11. Root disk pressure, movable cache, and local registry errors

A separate `/data` mount with plenty of room cannot help a full root filesystem until writers use it. Check both free space and inodes. Map Bazel, temporary files, and containerd to the actual paths. For new builds and installs, choose a roomy `TMPDIR` under the persistent workspace. It is not a migration of existing container state.

```bash
df -h / "$WORKSPACE"
df -i / "$WORKSPACE"
findmnt -T "$WORKSPACE"
du -sh "$HOME"/.cache/{bazel,pip}
sudo k3s kubectl get nodes -o custom-columns='NAME:.metadata.name,TAINTS:.spec.taints'
sudo k3s kubectl get events -A --sort-by=.metadata.creationTimestamp
```

The tested migration shut down only the idle Bazel workspace server, moved the Bazel repository download cache and pip cache to a uniquely named `/data/tmp` batch, and left symlinks at the original paths after count validation. It archived only standalone Conda and APT package downloads, leaving installed environment files, locks, and actively linked files in place. Check current processes and acquire the real APT archive lock if moving APT archives. Avoid manually relocating the entire Bazel execroot, current runtime, kubelet directories or live K3s/containerd storage. A safer adaptable procedure is checked copy first with enough destination space, verify before source removal, then create the verified symlink during a window without writers. In the original operation, `rsync -aHx --remove-source-files` performed this migration file by file and the cache roots were restored as symlinks.

```bash
cd "$WORKSPACE/src/intrinsic-omts"
bazel --noblock_for_lock shutdown
findmnt -T /data/tmp
readlink -e "$HOME/.cache/bazel/_bazel_$(id -un)/cache/repos" "$HOME/.cache/pip"
ls -lhL "bazel-bin/external/intrinsic-core+/$model_pkg"/{foundationpose,foundationstereo,sam3}_model_data_asset.bundle.tar
sudo k3s kubectl wait --for=condition=DiskPressure=false "node/$NODE" --timeout=360s
```

Space increased from approximately 12.2 to 34.3 GiB free, and `DiskPressure` cleared without modifying the kubelet eviction threshold. That exposed a subsequent `ImagePullBackOff` with `pull QPS exceeded` for images from `localhost:17127`. Check local registry and artifact workloads before considering external downloads. On the recorded machine, running the extracted, verified base installer from `/data/tmp/intrinsic-base` restored the registry and existing simulation. The user's original installer exit code was not recorded. A subsequent real registry read, health of the chart and components, and live `inctl` query confirmed recovery.

```bash
curl --noproxy '*' --connect-timeout 4 --max-time 8 --silent --show-error \
  --output /dev/null --write-out 'Local registry /v2/ HTTP %{http_code}\n' \
  http://127.0.0.1:17127/v2/
sudo k3s kubectl get chartassignments
sudo k3s kubectl -n app-intrinsic-base get deploy artifacts-deployment http-gateway data-store
sudo k3s kubectl -n app-intrinsic-app-chart get deploy executive gzserver
sudo k3s kubectl -n app-resources get pod rs-gazebo-simulator-0 rs-icon-0 rs-nvidia-pose-estimator-service-0
inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version
```

Evidence: steps 42–44. Package download verification, registry recovery, and model availability were separate outcomes.

## 12. Models missing after deploy, warmup is long, or the camera detects nothing

A Ready Gazebo and crashing pose-estimator can coexist. Check for the actual NOT_FOUND ID in the latest NVIDIA pose-estimator log. On the original simulation it was `ai.intrinsic.nvidia_pose_estimator.foundationpose_models`, followed by missing FoundationStereo and SAM 3 assets. Building model bundles does not register them. Check real files with `ls -lhL` or `stat -L`, then install each existing verified bundle via `inctl asset install --address=localhost:17080 "$bundle"`. Set `TMPDIR` on a roomy volume for large uploads.

```bash
inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version \
  | grep -E 'ai\.intrinsic\.nvidia_pose_estimator\.(foundationpose_models|foundationstereo_models|sam3_models)'
sudo k3s kubectl -n app-resources get pod rs-nvidia-pose-estimator-service-0
sudo k3s kubectl -n app-resources logs rs-nvidia-pose-estimator-service-0 --tail=80
```

After installing all three assets, the recorded targeted delete/add created the new service instance. Recreating the service changes the local deployment and requires authority for that step. Do not recreate it just to force progress during successful warmup. Verify that the fresh log shows model files present, TensorRT plans being written, and `Server listening`. The original current depth source `DEPTH_SOURCE_HARDWARE` deliberately skipped standalone FoundationStereo warmup because the simulated camera supplies depth. Pose and SAM 3 warmup succeeded, and gRPC port `9090` opened after approximately 356 seconds. `1/1 Running` appeared before the listener. A current Pod IP and port check proves only transport; a successful camera RPC establishes business behavior.

Register the exact estimation ID used by the Lab BB-01 YAML, `ai.intrinsic.raw_stock_2x3x5_estimator_text`. The registration tool can log an RPC issue while exiting 0, so require its `Complete! Pose estimator … saved.` line plus the asset-list result. A read-only camera test likewise needs positive `Total detections`. With an empty view, check Gazebo scene mesh/camera and whether the wrist is aimed at the workpiece. The standalone camera test captures the current camera image, while the workcell workflow first positions the camera at `root/view`. Reconfirm the sim mode and Lab BB-01 YAML if the workflow reports a missing frame, an unavailable upstream, or an unexpected configuration. A world reset changes simulation state and is an explicitly authorized recovery only after checking the item's physical state. Evidence: steps 44–49 and the pinned tutorial troubleshooting table.
