# Fresh Ubuntu deployment

Use a dedicated Ubuntu host or VM and deploy **Lab BB-01 in simulation**. The checkpoints below are independent: when resuming, start at the first failed checkpoint and keep healthy layers. Commands are for Bash. A code block may contain several independent commands. In an interactive one-step session, execute only the command authorized for that turn and report its result before moving on.

## 0. Select a platform, workspace and pins

The upstream getting-started tutorial targets **Ubuntu 26.04 Desktop on amd64**. The project exercised the pinned stack on **Ubuntu 24.04.4 Desktop amd64**, with an RTX 3090. Ubuntu 22.04 was discussed for visualization, but a complete Core and OMTS host on 22.04 was not validated. Use a validated host for a reproducible deployment and check visualization compatibility separately. The tutorial calls for at least 32 GiB RAM and at least 100 GB dedicated free space, recommending 64 GiB and a 1 TB NVMe. The full perception cycle requires a dedicated NVIDIA GPU, allocated to the VM if applicable.

```bash
cat /etc/os-release
uname -m
uname -r
nproc
free -h
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
df -h / /tmp /data
df -ih / /tmp /data
findmnt -T /data
lspci -nn | grep -i nvidia
```

Run the `/data` probes only if that mount exists. Keep the build workspace and its large temporary files on a writable large filesystem. Check the system filesystem separately, since default Bazel cache and K3s containerd storage can still fill it. `/data/Intrinsic` was the project workspace. On a fresh machine use an existing writable mount, or start with `export INTRINSIC_ROOT="$HOME/Intrinsic"` if home has enough space. Preserve the same root in new shells and keep variable values current. Keep the main archive copy on persistent storage because reboot may clear `/tmp`.

```bash
export INTRINSIC_ROOT=/data/Intrinsic
export CORE_TAG=20261022.0
export OMTS_TAG=20261102.0
mkdir -p "$INTRINSIC_ROOT/src" "$INTRINSIC_ROOT/omts-distfiles/deploy-tmp"
cd "$INTRINSIC_ROOT"
```

If `/data` is a provisioned volume but the project directory needs to be created, the host owner can use `sudo install -d -o "$(id -u)" -g "$(id -g)" /data/Intrinsic` for that directory alone. The pinned OMTS `MODULE.bazel` ties Core build inputs to `50927e35c5c85992b2a4d0b91dabb9cf4172b2d5`. The OMTS tag resolves to commit `343496162d5994aab22026ec9172d288aeaadd05`. `src/intrinsic-omts/.bazelversion` selects Bazel 8.8.0. If using a different release, re-read the checked-out docs, installer versions, module locks and artifact digests.

If the user wants the original tracker, initialize `intrinsic_core_deployment_log.md`, `intrinsic_core_deployment_log.pptx` and `terminal1123.md` under the workspace, with the latter as a concise command/output appendix. Use the local `update_deployment_ppt.py` if provided. The user's recorded steps used Chinese descriptions, exact commands and real external URLs, and dated sections. Verify `python3 -c 'import pptx'` before generating PPTX with Python and ask before installing it if absent. Keep passwords, tokens and signed URL query values out of persisted logs.

## 1. Install tools and clone the pinned sources

```bash
sudo apt update
sudo apt install -y git git-lfs curl ca-certificates gnupg ripgrep
git lfs install
git --version
git lfs version
cd "$INTRINSIC_ROOT/src"
git clone --branch "$CORE_TAG" https://github.com/intrinsic-ai/intrinsic-core.git
git clone --branch "$OMTS_TAG" https://github.com/intrinsic-ai/intrinsic-omts.git
```

`git lfs install` configures the filters that turn LFS pointers into actual meshes and binary sources. Keep source checkouts under `src/`. If a checkout already exists, inspect it first and preserve user modifications. Check the resolved commits and the Bazel pin before building.

```bash
git -C "$INTRINSIC_ROOT/src/intrinsic-core" rev-parse HEAD
git -C "$INTRINSIC_ROOT/src/intrinsic-core" describe --tags --exact-match
git -C "$INTRINSIC_ROOT/src/intrinsic-omts" rev-parse HEAD
git -C "$INTRINSIC_ROOT/src/intrinsic-omts" describe --tags --exact-match
cat "$INTRINSIC_ROOT/src/intrinsic-omts/.bazelversion"
```

If geometry parsing reports an LFS placeholder, run `git lfs pull` in the affected checkout after restoring access to the LFS endpoint. `git lfs ls-files` and `git lfs fsck` help distinguish incomplete large-file objects from a normal Git clone. If an already-authorized HTTPS mirror is needed, change the URL only for the affected clone and verify the expected pin afterward. The project temporarily used `https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-omts.git`, reverted to official or direct transfers where that worked, and did not require a global rewrite. A mirror may serve Git objects and fail on LFS or release assets.

The original tutorial also offers `sudo apt install gh`, `gh auth login` and `gh release download`. This project used public Git and official HTTPS downloads to pin versions. `gh` is optional for that route. If authentication is needed, let the user complete it interactively and confirm with `gh auth status`. Keep device codes and token values out of shared records.

## 2. Set up and verify K3s

On the fresh target host, run the installer from the pinned Core checkout as the desktop/build user. It invokes `sudo` for privileged operations and configures this user's Kubernetes credentials and containerd group.

```bash
cd "$INTRINSIC_ROOT"
./src/intrinsic-core/intrinsic_runtime/setup_k3s.sh
```

The pinned script installs K3s `v1.36.2+k3s1`, Helm `v4.2.3`, k9s `v0.51.0` and Istio `1.29.6`. It installs the Istio gateway in `app-ingress`, Prometheus Operator CRDs, and the ChartAssignment controller. Its source contains the download URLs and checksums. Give a sudo prompt to the user in their terminal. On partial installation inspect Kubernetes events and the remaining components before resuming. In this project K3s reported Ready while Istio was still blocked on a Docker Hub token request, so a Ready node alone was insufficient.

```bash
systemctl is-active k3s
sudo k3s kubectl --request-timeout=10s get nodes -o wide
sudo k3s kubectl --request-timeout=10s -n app-ingress get deploy istiod istio-ingressgateway
sudo k3s kubectl --request-timeout=10s -n app-ingress get gateways.networking.istio.io
helm list -A
sudo k3s kubectl --request-timeout=10s get crd chartassignments.apps.cloudrobotics.com
```

Proceed when the node is Ready, both Istio deployments are ready, and the gateway, CRDs and ChartAssignment controller are present. For `ImagePullBackOff`, see the [incident catalog](incidents.md) and inspect the Pod events. Verify the image pull in K3s's own containerd store. Record and preserve the original installer exit status.

Refresh access in the shell that will install Core. `newgrp` creates a child shell and can reset variables without `export`. A new login also refreshes supplemental groups after the installer changes membership.

```bash
sudo apt install -y util-linux-extra
newgrp containerd
id -gn
id -nG
stat -Lc '%A %U %G %n' /run/k3s/containerd/containerd.sock
```

## 3. Configure NVIDIA for full perception

After K3s is ready and before deploying perception, run the source-pinned GPU installer. The script installs the NVIDIA driver and container toolkit, verifies the driver, configures the runtime, restarts K3s, and installs the device plugin. It can safely be skipped for basic visualization if perception is outside scope. It is required for the GPU perception route.

```bash
cd "$INTRINSIC_ROOT"
sudo ./src/intrinsic-core/intrinsic_runtime/setup_nvidia.sh
```

If the installed and loaded versions differ, preserve the current boot ID and compare with the first check after an authorized host reboot. On the recorded host, APT installed `595.99.02` while the kernel still loaded `580.159.03`. An authorized host reboot loads the newly installed kernel driver. If the driver remains broken after reboot, inspect DKMS before touching the Kubernetes plugin. If the driver works and a plugin pull is still retrying, check events instead of repeatedly running the installer.

```bash
cat /proc/sys/kernel/random/boot_id
modinfo -F version nvidia
cat /sys/module/nvidia/version
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader
sudo k3s kubectl --request-timeout=10s -n kube-system get ds nvidia-device-plugin
sudo k3s kubectl --request-timeout=10s -n kube-system rollout status ds/nvidia-device-plugin --timeout=60s
sudo k3s kubectl --request-timeout=10s get nodes -o 'custom-columns=NAME:.metadata.name,GPU:.status.allocatable.nvidia\.com/gpu'
```

Accept GPU integration when the driver works, the DaemonSet is Ready and the node reports a positive `nvidia.com/gpu` allocation. The recorded 48 allocations were logical time-sharing slots on one GPU. The historical installer timed out on an NVIDIA image pull, then the plugin and GPU were independently verified. These are separate evidence items.

## 4. Download, verify, and deploy Intrinsic Core

Download the amd64 archive and matching `inctl` to the durable cache. The checksums below are the observed official release digests **only for Core `20261022.0` on amd64**. Check against the pinned GitHub release metadata when changing versions. Inspect a manually downloaded file with the same verification before installing it. Refuse incomplete archives or wrong digest results, and avoid concurrent writers to a partial download.

```bash
test "$CORE_TAG" = 20261022.0
cache="$INTRINSIC_ROOT/omts-distfiles"
release_url="https://github.com/intrinsic-ai/intrinsic-core/releases/download/$CORE_TAG"
curl -fL -C - "$release_url/intrinsic-base-linux-amd64.tar" -o "$cache/intrinsic-base-linux-amd64.tar.part"
printf '%s  %s\n' f5c560ff1189f96f05bb949133b134907ba977cb6f26b5fbdab582fa3b7ccd67 "$cache/intrinsic-base-linux-amd64.tar.part" | sha256sum -c - && \
  mv -- "$cache/intrinsic-base-linux-amd64.tar.part" "$cache/intrinsic-base-linux-amd64.tar"
curl -fL -C - "$release_url/inctl-linux-amd64" -o "$cache/inctl-linux-amd64.part"
printf '%s  %s\n' 71267364b311ea5ef6ad96dcc520f5305debb0995f9c877abb77f801524d5b7c "$cache/inctl-linux-amd64.part" | sha256sum -c - && \
  mv -- "$cache/inctl-linux-amd64.part" "$cache/inctl-linux-amd64"
```

Run each `mv` only after its digest check passes. Exact prevalidated sizes were 1,391,288,320 bytes for the base `.tar` and 115,583,904 bytes for `inctl`. GitHub API metadata is at `https://api.github.com/repos/intrinsic-ai/intrinsic-core/releases/tags/20261022.0`. GitHub can redirect downloads to `release-assets.githubusercontent.com` using temporary signed URLs. Diagnose TLS, proxy and HTTP range failures without disabling certificate verification. For interrupted transfers, see [network diagnostics](operations.md#check-the-effective-network-path) before switching endpoints or increasing connection counts.

List the verified tarball, extract into a fresh directory on the storage volume, and execute `intrinsic-base` as the regular user with containerd access. Extraction only unpacks the executable, Helm chart and resources. Running the executable imports local images and deploys the base Workcell Spec to K3s.

```bash
tar -tf "$cache/intrinsic-base-linux-amd64.tar" | grep -E '(^|/)intrinsic-base(-0\.0\.1\.tgz)?$'
base_stage=$(mktemp -d "$INTRINSIC_ROOT/omts-distfiles/core-base.XXXXXXXX")
tar -C "$base_stage" -xvf "$cache/intrinsic-base-linux-amd64.tar"
test -x "$base_stage/intrinsic-base"
"$base_stage/intrinsic-base"
```

The tutorial's equivalent is `tar -C /tmp -xvf /tmp/intrinsic-base-linux-amd64.tar` followed by `/tmp/intrinsic-base`. The project later restored the base from `/data/tmp/intrinsic-base`. Use a directory that exists on the new machine and keep the matching extracted files together. If Pod events explicitly say `/var/apps` is missing for Zenoh's local volume, `sudo mkdir -p /var/apps` repairs that specific prerequisite. Keep watching the existing installation while containerd is making progress. Verify base readiness using its deployments, registry and API.

```bash
file -L -- "$cache/inctl-linux-amd64"
sudo install -m 0755 "$cache/inctl-linux-amd64" /usr/local/bin/inctl
command -v inctl
inctl version
sudo k3s kubectl --request-timeout=10s get chartassignments
sudo k3s kubectl --request-timeout=10s -n app-intrinsic-base get pods
sudo k3s kubectl --request-timeout=10s -n app-intrinsic-base get deploy artifacts-deployment http-gateway data-store
curl --noproxy '*' -fsS --max-time 8 http://127.0.0.1:17127/v2/
inctl asset list --address=localhost:17080
```

`Inctl version: unknown` occurred for the correct release binary. The file's digest, executable permission and working API confirm it can be used. The registry `/v2/` should return HTTP 200 for the pinned setup. If old proxy variables block local checks, use the proxy-free read-only probes in [network diagnostics](operations.md#check-the-effective-network-path). The base checkpoint requires ready deployments and a working `inctl` API on `localhost:17080`.

## 5. Install and check Bazelisk

The tutorial's Bazelisk release URL is shown below. For reproducible provisioning, select an official version and verify the binary against its published metadata before installing. The observed Bazelisk file was already downloaded by the user. The actual Bazel version comes from the OMTS checkout, even if Bazelisk itself changes. Installing Bazelisk does not download the pinned Bazel binary until it is invoked.

```bash
curl -fL 'https://github.com/bazelbuild/bazelisk/releases/latest/download/bazelisk-linux-amd64' \
  -o "$cache/bazelisk-linux-amd64"
file -L -- "$cache/bazelisk-linux-amd64"
sha256sum "$cache/bazelisk-linux-amd64"
sudo install -m 0755 "$cache/bazelisk-linux-amd64" /usr/bin/bazelisk
ls -l /usr/bin/bazel
```

Only when `/usr/bin/bazel` is absent or the user wants the existing path pointed at Bazelisk, use the project's `sudo ln -sf /usr/bin/bazelisk /usr/bin/bazel`. If a valid existing Bazel serves another project, prefer the direct `/usr/bin/bazelisk` path for this checkout. Check from the OMTS source directory, where `.bazelversion` selects the binary.

```bash
cd "$INTRINSIC_ROOT/src/intrinsic-omts"
readlink -e /usr/bin/bazel
cat .bazelversion
bazel --version
```

The Ubuntu 26.04 tutorial uses a compatibility link for the pinned LLVM. Inspect both library names first. On 24.04.4 `libxml2.so.2` already resolved to `libxml2.so.2.9.14`, explaining the reported `File exists`. Keep the working distribution SONAME. Only apply the tutorial's link on the appropriate host when `.so.2` is absent and `.so.16` exists. Preserve an existing working library link.

```bash
ls -l /usr/lib/x86_64-linux-gnu/libxml2.so.2 /usr/lib/x86_64-linux-gnu/libxml2.so.16
readlink -e /usr/lib/x86_64-linux-gnu/libxml2.so.2
```

On an affected 26.04 host with the verified preconditions, the tutorial's command is `sudo ln -s /usr/lib/x86_64-linux-gnu/libxml2.so.16 /usr/lib/x86_64-linux-gnu/libxml2.so.2`.

## 6. Install model assets, then build and deploy Lab BB-01

For a fresh full perception setup, OMTS README §4.1 installs the three model DataAssets on the running Core before deploying the workcell. Start with [the registry and local bundle check](simulation-workflow.md#check-installed-assets-and-local-bundles). Reuse readable FoundationPose, FoundationStereo, and SAM 3 bundles from the pinned checkout. If the required bundles are missing, [prepare and build them](simulation-workflow.md#1-prepare-the-three-perception-model-dataassets). [Install the missing model assets](simulation-workflow.md#register-missing-model-assets-from-local-bundles) against `localhost:17080` and check all three IDs before continuing. For basic simulation, deploy the solution and schedule perception registration as a separate stage.

Inspect the local `README.md`, `.bazelrc` and `MODULE.bazel` before building. The stage is pinned to the Core source archive, Bzlmod registry entries, Git/LFS data, Go modules, prebuilt driver/service bundles and OCI layers. Check actual download and analysis progress during `Computing main repo mapping`. Bazel resolves external repos and may acquire many GB before compilation. Use the [Bazel and download incidents](incidents.md) to resume partial fetches and preserve caches.

```bash
cd "$INTRINSIC_ROOT/src/intrinsic-omts"
mkdir -p "$INTRINSIC_ROOT/omts-distfiles/deploy-tmp"
export TMPDIR="$INTRINSIC_ROOT/omts-distfiles/deploy-tmp"
bazel run //:omts_solution --config=lab_bb_01 -- \
  --address=localhost:17080 --operation_mode=sim
```

For the pinned checkout `--config=lab_bb_01` sets Bazel option `--//:setup=lab_bb_01`. The README equivalent is `bazel run //:omts_solution -c opt --//:setup=lab_bb_01 -- --address=localhost:17080 --operation_mode=sim`. Build settings go before `--`. `--operation_mode=sim` is a runtime setting and is essential because this target defaults to `real`. On very limited RAM, try `--jobs=<n>` before `--` only when the observed resource bottleneck warrants it. If storing the build root separately before the first build, use the same startup flag on all Bazel calls, for example `bazel --output_user_root="$INTRINSIC_ROOT/bazel-user-root" info output_base`. Changing this on an existing build selects a different cache. Run from the OMTS checkout or Bazel may select the wrong workspace or find no target.

For a user-authorized monitored run, add `--curses=no --color=no` before `--` and pipe output with `set -o pipefail` and `tee` to a new log, then retain the Bazel status. Preserve normal and error output. Important deployment evidence includes `Timing: ... to process assets`, `... to deploy application` and `... to wait for ready`. These are distinct from Bazel's `Build completed successfully` message. The historical successful step 36 used verified `--distdir` inputs and a local Go proxy cache after default fetches failed. Full recovery details are in the [Bazel and download incidents](incidents.md).

## 7. Verify background operation and continue to the visualized cycle

```bash
sudo k3s kubectl --request-timeout=10s get chartassignments
sudo k3s kubectl --request-timeout=10s -n app-intrinsic-app-chart get deploy executive gzserver
sudo k3s kubectl --request-timeout=10s -n app-resources get pod rs-gazebo-simulator-0 rs-icon-0 rs-orbbec-camera-0 rs-nvidia-pose-estimator-service-0
inctl asset list --address=localhost:17080
cd "$INTRINSIC_ROOT/src/intrinsic-omts"
bazel info output_base
readlink -e bazel-bin
```

The checked-out project holds a `bazel-bin` link. Large build outputs normally live outside the checkout under Bazel's output base, and Kubernetes keeps the deployed simulation running after the Bazel client exits. Read current nodes and Pod statuses. Recheck the three model IDs after deployment because the pinned deployment path can rebuild the runtime asset registry. Restore any missing IDs from the local bundles.

With the target deployed and readable local bundles, [restore and verify perception in one command](simulation-workflow.md#restore-perception-with-one-command). The manual checks below follow the same dependencies.

[Verify model binding and the gRPC listener](simulation-workflow.md#3-bind-model-assets-and-wait-for-the-service-listener). Recreate the pose-estimator instance if it started without the model assets and remains in a binding failure. Wait for stable `1/1 Running`, completed warmup, and `Server listening`. After the Lab scene's CAD is available, [register its cuboid stock estimator](simulation-workflow.md#4-register-the-workpiece-and-test-the-camera) if the ID is missing and confirm it in the registry. Open the viewer and verify a cycle when requested. Record observed source URLs, their purposes, and each step's status.

After reboot, check `systemctl is-active k3s`, `sudo journalctl -u k3s -b -n 80 --no-pager`, the Ready gates above, and `nvidia-smi` if needed. K3s normally restores a deployed cluster. A new shell may need `newgrp containerd` for direct containerd operations and needs its root variables/source environment set again. Diagnose any failing component independently. The [operations reference](operations.md) contains current-state queries and restart boundaries.

## Source evidence and version boundaries

- Core release assets: [Intrinsic Core 20261022.0](https://github.com/intrinsic-ai/intrinsic-core/releases/tag/20261022.0). Read `developer_resources/learn/tutorials/getting_started.md` and `intrinsic_runtime/setup_{k3s,nvidia}.sh` in the pinned Core checkout.
- OMTS release and workflow: [Intrinsic OMTS 20261102.0](https://github.com/intrinsic-ai/intrinsic-omts/tree/20261102.0), in particular checked-out `README.md` §4, `.bazelrc`, `.bazelversion`, `MODULE.bazel` and `configs/lab_bb_01/app_config.yaml`.
- If using the original workspace, `intrinsic_core_deployment_log.md` and `terminal1123.md` retain steps 1–36 and 42–44. `omts-distfiles/run-step36.sh`, `step36-bazel.log` and `step36-cluster-verify.log` substantiate the successful build and deployment, and the subsequent check that perception was still awaiting model assets. These historical files provide optional evidence when available.
