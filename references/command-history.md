# Historical command inventory

The ordered excerpts below come from the archived deployment's command/output tracker and step ledger. The English [fresh deployment](fresh-deployment.md), [incident catalog](incidents.md), and [simulation workflow](simulation-workflow.md) explain when to use each command and how to verify it. This inventory contains successful attempts, failures, original workspace paths, and commands from the user's terminal. Use the runbooks to select actions for the current host. Old mirrors, filenames, Pod IDs, proxy addresses, and log paths only apply to the original observations. The public copy substitutes current or example values for machine-specific paths and identifiers. Credentials and signed URL values are omitted. Legacy command comments and quoting are preserved where possible.

## Dated terminal commands

The named original source is `terminal1123.md`. Some early dates group multiple steps together.

### 2026-11-23 · Step 1–14

```bash
sudo apt install -y git git-lfs
```

```bash
git lfs install
```

```bash
cd ./src
```

```bash
sudo apt install -y git git-lfs
```

```bash
git clone --branch 20261022.0 \
  https://github.com/intrinsic-ai/intrinsic-core.git
```

```bash
git clone --branch 20261102.0 https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-omts.git
```

```bash
./src/intrinsic-core/intrinsic_runtime/setup_k3s.sh
```

```bash
./src/intrinsic-core/intrinsic_runtime/setup_k3s.sh
```

```bash
curl --silent --show-error --output /dev/null --connect-timeout 8 --max-time 20 --write-out 'HTTP %{http_code}\nRemote IP %{remote_ip}\nTLS verify %{ssl_verify_result}\nTotal %{time_total}s\n' 'https://auth.docker.io/token?service=registry.docker.io&scope=repository%3Aistio%2Fpilot%3Apull'
```

```bash
sudo docker pull docker.io/istio/pilot:1.29.6
```

```bash
/usr/local/bin/istioctl install -f /tmp/intrinsic-k3s-resume.5GvvbXx6/istio_config.yaml --skip-confirmation
```

```bash
kubectl apply -f /tmp/intrinsic-k3s-resume.5GvvbXx6/gateway_config.yaml
```

```bash
helm upgrade --install prometheus-operator-crds oci://ghcr.io/prometheus-community/charts/prometheus-operator-crds --version 30.0.1
```

```bash
helm upgrade --install chart-assignment-controller oci://us-docker.pkg.dev/cloud-robotics-releases/charts/chart-assignment-controller --version 0.1.0-cf378be --set webhook.enabled=false
```

### 2026-11-24 · Step 15–24

```bash
sudo apt install -y util-linux-extra
```

```bash
newgrp containerd
```

```bash
sudo ./src/intrinsic-core/intrinsic_runtime/setup_nvidia.sh
```

```bash
sudo ./src/intrinsic-core/intrinsic_runtime/setup_nvidia.sh
```

```bash
curl -fL \
  https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/intrinsic-base-linux-amd64.tar \
  -o /tmp/intrinsic-base-linux-amd64.tar
```

```bash
curl -fL https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/intrinsic-base-linux-amd64.tar -o /tmp/intrinsic-base-linux-amd64.tar
```

```bash
aria2c --continue=true --max-connection-per-server=16 --split=16 --min-split-size=4M --file-allocation=none --checksum=sha-256=f5c560ff1189f96f05bb949133b134907ba977cb6f26b5fbdab582fa3b7ccd67 --summary-interval=30 --show-console-readout=false --dir=/tmp --out=intrinsic-base-linux-amd64.tar https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/intrinsic-base-linux-amd64.tar
```

```bash
sha256sum /tmp/intrinsic-base-linux-amd64.tar
```

```bash
tar -C /tmp -xvf /tmp/intrinsic-base-linux-amd64.tar
```

```bash
/tmp/intrinsic-base
```

```bash
sudo mkdir -p /var/apps
```

### 2026-11-25 · Step 25–32

```bash
curl -fL \
  https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/inctl-linux-amd64 \
  -o /tmp/inctl-linux-amd64
```

```bash
curl -fL -C - \
  https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/inctl-linux-amd64 \
  -o /tmp/inctl-linux-amd64
```

```bash
stat -Lc '%s %A %n' -- /usr/local/bin/inctl /tmp/inctl-linux-amd64
file -L -- /usr/local/bin/inctl
curl -fsSL --max-time 20 https://api.github.com/repos/intrinsic-ai/intrinsic-core/releases/tags/20261022.0 -o '/tmp/inctl-tracker-81McyMk6/release.json'
sha256sum /usr/local/bin/inctl
/usr/local/bin/inctl version
```

```bash
sudo ln -sf /usr/bin/bazelisk /usr/bin/bazel
```

```bash
cd ./src/intrinsic-omts
```

```bash
bazel run //:omts_solution --config=lab_bb_01 -- \
  --address localhost:17080 --operation_mode=sim
```

```bash
GIT_CONFIG_COUNT=2 \
GIT_CONFIG_KEY_0='url.https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-core.git.insteadOf' \
GIT_CONFIG_VALUE_0='https://github.com/intrinsic-ai/intrinsic-core.git' \
GIT_CONFIG_KEY_1='lfs.storage' \
GIT_CONFIG_VALUE_1='/tmp/intrinsic-omts-step31-STrhOprP/lfs' \
bazel run //:omts_solution --config=lab_bb_01 \
  --repo_env=GIT_CONFIG_COUNT --repo_env=GIT_CONFIG_KEY_0 --repo_env=GIT_CONFIG_VALUE_0 \
  --repo_env=GIT_CONFIG_KEY_1 --repo_env=GIT_CONFIG_VALUE_1 \
  --downloader_config='/tmp/intrinsic-omts-step31-STrhOprP/downloader.cfg' \
  -- --address localhost:17080 --operation_mode=sim
```

```bash
GIT_CONFIG_GLOBAL='/tmp/intrinsic-omts-step31-STrhOprP/gitconfig' \
bazel run //:omts_solution --config=lab_bb_01 \
  --repo_env=GIT_CONFIG_GLOBAL \
  --downloader_config='/tmp/intrinsic-omts-step31-STrhOprP/downloader.cfg' \
  -- --address localhost:17080 --operation_mode=sim
```

```bash
cd /data/Intrinsic/src/intrinsic-omts
bazel run //:omts_solution --config=lab_bb_01 --distdir=/data/Intrinsic/omts-distfiles \
  -- --address localhost:17080 --operation_mode=sim
```

```bash
tail -n 30 /data/Intrinsic/omts-distfiles/step33-{download,bazel}.log
```

```bash
cd /data/Intrinsic/src/intrinsic-omts
bazel run //:omts_solution --config=lab_bb_01 --curses=no --color=no --show_progress_rate_limit=15 \
  --distdir=/data/Intrinsic/omts-distfiles \
  --repo_env=GOPROXY=file:///data/Intrinsic/omts-distfiles/go-proxy,https://proxy.golang.org \
  -- --address localhost:17080 --operation_mode=sim
tail -n 30 /data/Intrinsic/omts-distfiles/step34-bazel.log
```

### 2026-11-30 · Step 34–35

```bash
python3 -u /data/Intrinsic/omts-distfiles/fetch-step35.py
```

### 2026-11-30 · Step 36

```bash
bash /data/Intrinsic/omts-distfiles/run-step36.sh
env -u http_proxy -u https_proxy -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
  TMPDIR=/data/Intrinsic/omts-distfiles/deploy-tmp \
  bazel run //:omts_solution --config=lab_bb_01 --curses=no --color=no --show_progress_rate_limit=15 \
    --distdir=/data/Intrinsic/omts-distfiles \
    --distdir=/data/Intrinsic/omts-distfiles/tensorrt \
    --repo_env=GOPROXY=file:///data/Intrinsic/omts-distfiles/go-proxy,https://proxy.golang.org \
    -- --address localhost:17080 --operation_mode=sim
```

### 2026-12-01 · Step 37

```bash
curl --noproxy '*' -fsSL --connect-timeout 12 --max-time 45 https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest -o /tmp/ros-jazzy-install-vspqxZyn/release.json
curl --noproxy '*' -fsSL --connect-timeout 12 --max-time 60 https://github.com/ros-infrastructure/ros-apt-source/releases/download/1.3.0/ros2-apt-source_1.3.0.noble_all.deb -o /tmp/ros-jazzy-install-vspqxZyn/ros2-apt-source.deb
sudo -n dpkg -i /tmp/ros-jazzy-install-vspqxZyn/ros2-apt-source.deb
sudo -n apt-get -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 -o Acquire::Retries=2 update
apt-get -s --no-remove install ros-jazzy-desktop
apt-get -y --print-uris --no-remove install ros-jazzy-desktop
sudo -n env DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l apt-get -y --no-remove -o Dpkg::Use-Pty=0 -o Acquire::Retries=2 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install ros-jazzy-desktop
env -u PYTHONPATH -u LD_LIBRARY_PATH -u BASH_ENV PATH=/usr/bin:/bin bash --noprofile --norc '/tmp/ros-jazzy-install-vspqxZyn/verify.sh' '/tmp/ros-jazzy-install-vspqxZyn'
source /opt/ros/jazzy/setup.bash
ros2 pkg executables rviz2
QT_QPA_PLATFORM=offscreen timeout 15s ros2 run rviz2 rviz2 --help
ros2 run demo_nodes_cpp talker
ros2 run demo_nodes_py listener
```

### 2026-12-01 · Step 38

```bash
# 用户终端执行
sudo apt install ros-jazzy-desktop ros-jazzy-rmw-zenoh-cpp
# 本机核验
source /opt/ros/jazzy/setup.bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:17447"]'
ldd /opt/ros/jazzy/lib/librmw_zenoh_cpp.so
timeout --signal=INT --kill-after=3 19s python3 -u /tmp/intrinsic-zenoh-brMil6PH/probe.py
QT_QPA_PLATFORM=offscreen timeout 10s choom -n 1000 -- ros2 run rviz2 rviz2 --help
```

### 2026-12-01 · Step 39

```bash
sudo -n k3s crictl exec <运行中桥接容器 ID> cat /opt/ros/lyrical/share/resource_retriever_interfaces/srv/GetResource.srv
source /opt/ros/jazzy/setup.bash
cmake -S /tmp/intrinsic-rviz-mesh-VqRHerfE/interface-source -B /tmp/intrinsic-rviz-mesh-VqRHerfE/interface-build -DCMAKE_INSTALL_PREFIX=/tmp/intrinsic-rviz-mesh-VqRHerfE/interface-install -DPython3_EXECUTABLE=/usr/bin/python3 -DBUILD_TESTING=OFF
cmake --build /tmp/intrinsic-rviz-mesh-VqRHerfE/interface-build --parallel 3
cmake --install /tmp/intrinsic-rviz-mesh-VqRHerfE/interface-build
systemd-run --user --unit=intrinsic-rviz-jazzy-mesh --collect /usr/bin/env -u LD_LIBRARY_PATH -u PYTHONPATH -u BASH_ENV PATH=/usr/bin:/bin /bin/bash --noprofile --norc /data/Intrinsic/rviz-jazzy/start-mesh-proxy.sh
systemd-run --user --unit=intrinsic-rviz-jazzy-view --collect --setenv="DISPLAY=$DISPLAY" --setenv="XAUTHORITY=$XAUTHORITY" /usr/bin/env -u LD_LIBRARY_PATH -u PYTHONPATH -u BASH_ENV PATH=/usr/bin:/bin /bin/bash --noprofile --norc /data/Intrinsic/rviz-jazzy/start-rviz.sh
systemctl --user restart intrinsic-rviz-jazzy-mesh.service
systemctl --user is-active intrinsic-rviz-jazzy-mesh.service intrinsic-rviz-jazzy-view.service
timeout --signal=INT --kill-after=3 40s python3 -u /data/Intrinsic/rviz-jazzy/verify_meshes.py
```

### 2026-12-01 · Step 40

```bash
cd /data/Intrinsic/src/intrinsic-omts

model_pkg=intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator
export_dir=/data/Intrinsic/omts-distfiles/pose-estimator
models_dir="$export_dir/models"
mkdir -p "$export_dir/tmp"

env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
    -u http_proxy -u https_proxy -u all_proxy \
    GIT_CONFIG_COUNT=1 \
    GIT_CONFIG_KEY_0=http.https://github.com.proxy \
    GIT_CONFIG_VALUE_0= \
    HF_ENDPOINT=https://huggingface.co \
    HF_HUB_DISABLE_XET=0 \
    HF_HUB_CACHE="$export_dir/hf-hub" \
    HF_XET_CACHE="$export_dir/hf-xet" \
    UV_CACHE_DIR="$export_dir/uv-cache" \
    TMPDIR="$export_dir/tmp" \
    bash "/data/Intrinsic/src/intrinsic-core/$model_pkg/scripts/prepare_sam3_models.sh" \
    --output-dir "$models_dir" --venv-dir "$export_dir/venv"
```

### 2026-12-03 · Step 41

```bash
set -euo pipefail
stage=$(mktemp -d /tmp/intrinsic-gazebo-apt.XXXXXX)
printf 'APT stage: %s\n' "$stage"
curl -q --noproxy '*' --proto '=https' --proto-redir '=https' --connect-timeout 10 --fail --silent --show-error --location https://packages.osrfoundation.org/gazebo.gpg --output "$stage/gazebo.gpg"
fingerprint=$(gpg --batch --show-keys --with-colons "$stage/gazebo.gpg" | awk -F: '$1=="fpr" && !seen++ {print $10}')
printf 'OSRF key fingerprint: %s\n' "$fingerprint"
test "$fingerprint" = D2486D2DD83DB69272AFE98867170598AF249743
sudo -n install -m 0644 "$stage/gazebo.gpg" /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
printf 'deb [arch=%s signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] https://packages.osrfoundation.org/gazebo/ubuntu-stable %s main\n' "$(dpkg --print-architecture)" "$(lsb_release -cs)" | sudo -n tee /etc/apt/sources.list.d/gazebo-stable.list
mkdir "$stage/sources"
ln -s /etc/apt/sources.list.d/gazebo-stable.list "$stage/sources/gazebo-stable.list"
ln -s /etc/apt/sources.list.d/ubuntu.sources "$stage/sources/ubuntu.sources"
sudo -n apt-get -o Acquire::http::Proxy=DIRECT -o Acquire::https::Proxy=DIRECT \
  -o Dir::Etc::sourcelist=/dev/null -o Dir::Etc::sourceparts="$stage/sources" \
  -o APT::Get::List-Cleanup=0 -o APT::Update::Error-Mode=any update

LC_ALL=C apt-get --print-uris -y --no-remove install gz-jetty > /tmp/intrinsic-gazebo-apt.YVs2zF/package-uris.log

set -o pipefail
LC_ALL=C sudo -n apt-get -o Acquire::http::Proxy=DIRECT -o Acquire::https::Proxy=DIRECT \
  -o Dpkg::Use-Pty=0 --no-remove -y install gz-jetty 2>&1 | tee /tmp/intrinsic-gazebo-apt.YVs2zF/install.log

set -e
dpkg-query -W -f='${Package}\t${db:Status-Abbrev}\t${Version}\n' gz-jetty gz-sim10-cli libgz-sim10-gui libgz-sim10-plugins-gui ros-jazzy-desktop ros-jazzy-rmw-zenoh-cpp
/usr/bin/gz sim --versions
env -u LD_LIBRARY_PATH -u PYTHONPATH -u BASH_ENV PATH=/usr/bin:/bin \
  /bin/bash --noprofile --norc -c 'source /opt/ros/jazzy/setup.bash && ros2 pkg prefix rviz2 && ros2 pkg prefix rmw_zenoh_cpp'
dpkg --audit
```

### 2026-12-03 · Step 42

```bash
set -euo pipefail
install -d -m 0755 /data/tmp
batch=$(mktemp -d /data/tmp/intrinsic-root-space-20261203.XXXXXX)
printf '迁移目录 %s\n' "$batch"
printf '类型\t原路径\t新路径\t已核对文件数\n' > "$batch/迁移清单.tsv"
df -B1 --output=target,avail / /data

move_cache() {
    local source=$1 label=$2 destination expected actual
    destination="$batch/$label"
    test -d "$source" && test ! -L "$source" && test ! -e "$destination"
    expected=$(find "$source" -xdev \( -type f -o -type l \) -printf '\n' | wc -l)
    printf '迁移 %s（%s 项）\n' "$source" "$expected"
    mkdir "$destination"
    rsync -aHx --remove-source-files --info=progress2,name0 "$source/" "$destination/"
    actual=$(find "$destination" -xdev \( -type f -o -type l \) -printf '\n' | wc -l)
    test "$actual" -eq "$expected"
    find "$source" -xdev -mindepth 1 -depth -type d -empty -delete
    rmdir "$source"
    ln -sT "$destination" "$source"
    test "$(readlink -e "$source")" = "$destination"
    printf '%s\t%s\t%s\t%s\n' '保留原路径入口' "$source" "$destination" "$actual" >> "$batch/迁移清单.tsv"
    printf '%s 完成（%s 项）\n' "$label" "$actual"
    df -B1 --output=target,avail / /data
}

cd /data/Intrinsic/src/intrinsic-omts
bazel --noblock_for_lock shutdown
move_cache "$HOME/.cache/bazel/_bazel_linux/cache/repos" bazel-repository-cache
move_cache "$HOME/.cache/pip" pip-cache

conda_packages="$HOME/anaconda3/pkgs"
conda_archives="$batch/conda-archives"
mkdir "$conda_archives"
find "$conda_packages" -maxdepth 1 -type f -links 1 \( -name '*.conda' -o -name '*.tar.bz2' \) -printf '%f\0' > "$batch/conda-files.list"
expected=$(tr -cd '\000' < "$batch/conda-files.list" | wc -c)
rsync -a --from0 --files-from="$batch/conda-files.list" --remove-source-files --info=progress2,name0 "$conda_packages/" "$conda_archives/"
actual=$(find "$conda_archives" -maxdepth 1 -type f -printf '\n' | wc -l)
test "$actual" -eq "$expected"
printf '%s\t%s\t%s\t%s\n' '下载归档' "$conda_packages" "$conda_archives" "$actual" >> "$batch/迁移清单.tsv"
printf 'Conda 下载归档 完成（%s 项）\n' "$actual"

sudo -n /usr/bin/python3 - "$batch" <<'PY'
import fcntl
from pathlib import Path
import subprocess
import sys

batch = Path(sys.argv[1])
source = Path("/var/cache/apt/archives")
destination = batch / "apt-archives"
with (source / "lock").open("r+") as lock:
    fcntl.lockf(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    names = sorted(p.name for p in source.glob("*.deb")
                   if p.is_file() and not p.is_symlink() and p.stat().st_nlink == 1)
    destination.mkdir()
    subprocess.run(
        ["rsync", "-a", "--from0", "--files-from=-", "--remove-source-files",
         "--info=progress2,name0", f"{source}/", f"{destination}/"],
        input=b"".join(name.encode() + b"\0" for name in names), check=True,
    )
    actual = sorted(p.name for p in destination.glob("*.deb") if p.is_file())
    if actual != names or any((source / name).exists() for name in names):
        raise RuntimeError("APT 归档核对失败")
    with (batch / "迁移清单.tsv").open("a") as manifest:
        manifest.write(f"下载归档\t{source}\t{destination}\t{len(actual)}\n")
    print(f"APT 下载归档 完成（{len(actual)} 项）")
PY

cut -f1,4 "$batch/迁移清单.tsv"
df -B1 --output=target,avail / /data
model_pkg=intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator
ls -lhL "bazel-bin/external/intrinsic-core+/$model_pkg"/{foundationpose,foundationstereo,sam3}_model_data_asset.bundle.tar

cat /data/tmp/intrinsic-root-space-20261203.tPyh2D/迁移清单.tsv
du -sh /data/tmp/intrinsic-root-space-20261203.tPyh2D/{bazel-repository-cache,pip-cache,conda-archives,apt-archives}
readlink -e "$HOME/.cache/bazel/_bazel_linux/cache/repos" "$HOME/.cache/pip"
df -h / /data
sudo -n k3s kubectl --request-timeout=6s get node "$(hostname)" -o jsonpath='{range .status.conditions[*]}{.type}={.status}{"\n"}{end}{range .spec.taints[*]}{.key}{" "}{.effect}{"\n"}{end}'

set -o pipefail
cache="$HOME/.cache/bazel/_bazel_linux/cache/repos/v1/content_addressable/sha256"
for digest in afa5b69c2f5ac1f5ac2465ea4f3fa455f1dcd32d363ba9bf145f310a8e6bdefc 331554c3ba12ec012b0251af1696dbeaf99ed95bb44e7f9507e0f045efd5df95; do
    printf '%s  %s\n' "$digest" "$cache/$digest/file"
done | sha256sum -c

sudo -n k3s kubectl wait --for=condition=DiskPressure=false node/"$(hostname)" --timeout=360s
sudo -n k3s kubectl --request-timeout=8s get node "$(hostname)" -o jsonpath='{range .status.conditions[*]}{.type}={.status}{"\n"}{end}{range .spec.taints[*]}{.key}{" "}{.effect}{"\n"}{end}'

df -h / /data
sudo -n k3s kubectl --request-timeout=8s -n app-resources get pod rs-gazebo-simulator-0 rs-nvidia-pose-estimator-service-0

sudo -n k3s kubectl --request-timeout=8s -n app-resources get pod rs-gazebo-simulator-0 rs-nvidia-pose-estimator-service-0 -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{range .status.containerStatuses[*]}{.state.waiting.reason}{" "}{.state.waiting.message}{"\n"}{end}{end}'
```

### 2026-12-03 · Step 43

```bash
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
    -u http_proxy -u https_proxy -u all_proxy \
    aria2c --no-conf=true --continue=true \
    --max-connection-per-server=4 --split=4 \
    --file-allocation=none --auto-file-renaming=false \
    --check-integrity=true \
    --checksum=sha-256=f5c560ff1189f96f05bb949133b134907ba977cb6f26b5fbdab582fa3b7ccd67 \
    --dir=/data/Intrinsic/omts-distfiles \
    --out=intrinsic-base-linux-amd64.tar \
    https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/intrinsic-base-linux-amd64.tar

# 核对进程、父进程、工作目录和输出路径后，调用 os.kill(186785, signal.SIGINT) 中断助手启动的重复 aria2c 进程。

set -euo pipefail
archive=/data/Intrinsic/omts-distfiles/intrinsic-base-linux-amd64.tar
printf '%s  %s\n' f5c560ff1189f96f05bb949133b134907ba977cb6f26b5fbdab582fa3b7ccd67 "$archive" | sha256sum -c -
stat -c '%s bytes  %n' "$archive"
tar -tf "$archive" | awk '/(^|\/)intrinsic-base$/ || /(^|\/)intrinsic-base-0\.0\.1\.tgz$/ {print; count++} END {exit count < 2}'
```

### 2026-12-03 · Step 44

```bash
/data/tmp/intrinsic-base  # 用户已执行

set -euo pipefail
curl -q --noproxy '*' --connect-timeout 4 --max-time 8 --silent --show-error --output /dev/null --write-out 'Local registry /v2/ HTTP %{http_code}\n' http://127.0.0.1:17127/v2/
sudo -n k3s kubectl --request-timeout=8s get chartassignments
sudo -n k3s kubectl --request-timeout=8s -n app-intrinsic-base get deploy artifacts-deployment http-gateway data-store
sudo -n k3s kubectl --request-timeout=8s -n app-intrinsic-app-chart get deploy executive gzserver
sudo -n k3s kubectl --request-timeout=8s -n app-resources get pod rs-gazebo-simulator-0 rs-icon-0 rs-nvidia-pose-estimator-service-0
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  timeout 15s inctl asset list --address localhost:17080 --asset_types=data --output_type=id_version \
  | awk 'NR<=5 {print} /nvidia_pose_estimator\.(foundationpose_models|foundationstereo_models|sam3_models)/{print; count++} END{print "Model DataAsset matches:",count+0}'
sudo -n /usr/bin/python3 - <<'PY'
from pathlib import Path
logs=[p for p in Path('/var/log/pods').glob('app-resources_rs-nvidia-pose-estimator-service-0_*/rs-nvidia-pose-estimator-service/*.log') if p.is_file()]
for p in sorted(logs,key=lambda item:item.stat().st_mtime,reverse=True):
    matches=[line for line in p.read_text(errors='replace').splitlines() if 'foundationpose_models' in line and ('not found' in line or 'Could not read model asset' in line)]
    if matches:
        print(matches[0])
        break
PY
```

### 2026-12-03 · Step 45

```bash
TMPDIR=/data/Intrinsic/omts-distfiles/deploy-tmp \
  inctl asset install --address=localhost:17080 \
  /data/Intrinsic/src/intrinsic-omts/bazel-bin/external/intrinsic-core+/intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator/foundationpose_model_data_asset.bundle.tar  # 用户终端

set -o pipefail
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  timeout 15s inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version \
  | rg 'ai\.intrinsic\.nvidia_pose_estimator\.(foundationpose_models|foundationstereo_models|sam3_models)'
ls -lhL /data/Intrinsic/src/intrinsic-omts/bazel-bin/external/intrinsic-core+/intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator/foundationstereo_model_data_asset.bundle.tar
```

### 2026-12-03 · Step 46

```bash
TMPDIR=/data/Intrinsic/omts-distfiles/deploy-tmp \
  inctl asset install --address=localhost:17080 \
  /data/Intrinsic/src/intrinsic-omts/bazel-bin/external/intrinsic-core+/intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator/foundationstereo_model_data_asset.bundle.tar  # 用户终端

set -euo pipefail
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  timeout 15s inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version \
  | rg 'ai\.intrinsic\.nvidia_pose_estimator\.(foundationpose_models|foundationstereo_models|sam3_models)'
ls -lhL /data/Intrinsic/src/intrinsic-omts/bazel-bin/external/intrinsic-core+/intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator/sam3_model_data_asset.bundle.tar
df -h / /data
```

### 2026-12-03 · Step 47

```bash
TMPDIR=/data/Intrinsic/omts-distfiles/deploy-tmp \
  inctl asset install --address=localhost:17080 \
  /data/Intrinsic/src/intrinsic-omts/bazel-bin/external/intrinsic-core+/intrinsic_perception/intrinsic/perception/service/nvidia_pose_estimator/sam3_model_data_asset.bundle.tar  # 用户终端

set -euo pipefail
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  timeout 15s inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version \
  | rg 'ai\.intrinsic\.nvidia_pose_estimator\.(foundationpose_models|foundationstereo_models|sam3_models)'
sudo -n k3s kubectl --request-timeout=8s -n app-resources get statefulset rs-nvidia-pose-estimator-service
sudo -n k3s kubectl --request-timeout=8s -n app-resources get pod rs-nvidia-pose-estimator-service-0
df -h / /data
```

### 2026-12-03 · Step 48

```bash
# 用户终端
inctl service delete --address=localhost:17080 nvidia_pose_estimator_service && \
  inctl service add --address=localhost:17080 ai.intrinsic.nvidia_pose_estimator_service

# 本机只读核验
set -euo pipefail
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  timeout 15s inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version \
  | rg -F 'ai.intrinsic.nvidia_pose_estimator.'
sudo -n k3s kubectl --request-timeout=8s -n app-resources get pod rs-nvidia-pose-estimator-service-0 -o wide
pose_pod=rs-nvidia-pose-estimator-service-0
pose_uid=$(sudo -n k3s kubectl -n app-resources get pod "$pose_pod" -o jsonpath='{.metadata.uid}')
pose_restart=$(sudo -n k3s kubectl -n app-resources get pod "$pose_pod" -o jsonpath='{.status.containerStatuses[0].restartCount}')
sudo -n cat "/var/log/pods/app-resources_${pose_pod}_${pose_uid}/rs-nvidia-pose-estimator-service/${pose_restart}.log" \
  | rg 'All model files already present|depth_source: DEPTH_SOURCE_HARDWARE|warmup successful|Staged resident warmup completed|Server listening'
pose_ip=$(sudo -n k3s kubectl -n app-resources get pod "$pose_pod" -o jsonpath='{.status.podIP}')
timeout 5s bash -c 'exec 3<>"/dev/tcp/$1/$2"' _ "$pose_ip" 9090
printf '%s\n' "$pose_ip:9090 TCP 连接成功"
```

### 2026-12-03 · Step 49

```bash
# 用户终端（/data/Intrinsic/src/intrinsic-omts）
bazel run @intrinsic-core//intrinsic_perception/intrinsic/perception/service/ioc_train_service/tools:register_using_ioc_train_service -- \
  --address="localhost:17080" \
  --scene_object_id="ai.intrinsic.raw_stock_2x3x5" \
  --pose_estimator_id="ai.intrinsic.raw_stock_2x3x5_estimator_text" \
  --refinement_iters=5 \
  --confidence_threshold=0.15 \
  --visibility_threshold=0.15 \
  --text_prompt="cuboid"

# 本机只读资产核验
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY -u http_proxy -u https_proxy -u all_proxy \
  timeout 15s inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version \
  | rg -F 'ai.intrinsic.raw_stock_2x3x5_estimator_text'
```

## Additional step-ledger commands

The original `intrinsic_core_deployment_log.md` supplied these extra command blocks. Blocks already listed above are omitted.

### Step 20

```bash
curl -fL https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/intrinsic-base-linux-amd64.tar -o /tmp/intrinsic-base-linux-amd64.tar
aria2c --continue=true --max-connection-per-server=16 --split=16 --min-split-size=4M --file-allocation=none --checksum=sha-256=f5c560ff1189f96f05bb949133b134907ba977cb6f26b5fbdab582fa3b7ccd67 --summary-interval=30 --show-console-readout=false --dir=/tmp --out=intrinsic-base-linux-amd64.tar https://ghfast.top/https://github.com/intrinsic-ai/intrinsic-core/releases/download/20261022.0/intrinsic-base-linux-amd64.tar
```

### Steps 33–34

The original helper verified all five archives against the pinned module before the first retry. A later retry added the verified local Go proxy, while the overall build still awaited the TensorRT layers. These are the corresponding inner Bazel commands for those two attempts, run from the OMTS checkout.

```bash
distdir=/data/Intrinsic/omts-distfiles
cd /data/Intrinsic/src/intrinsic-omts
bazel run //:omts_solution --config=lab_bb_01 --distdir="$distdir" \
  -- --address localhost:17080 --operation_mode=sim
```

```bash
bazel run //:omts_solution --config=lab_bb_01 --curses=no --color=no --show_progress_rate_limit=15 \
  --distdir="$distdir" --repo_env="GOPROXY=file://$distdir/go-proxy,https://proxy.golang.org" \
  -- --address localhost:17080 --operation_mode=sim
```

### Step 36

```bash
env -u http_proxy -u https_proxy -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
  TMPDIR=/data/Intrinsic/omts-distfiles/deploy-tmp \
  bazel run //:omts_solution --config=lab_bb_01 --curses=no --color=no --show_progress_rate_limit=15 \
    --distdir=/data/Intrinsic/omts-distfiles \
    --distdir=/data/Intrinsic/omts-distfiles/tensorrt \
    --repo_env=GOPROXY=file:///data/Intrinsic/omts-distfiles/go-proxy,https://proxy.golang.org \
    -- --address localhost:17080 --operation_mode=sim
```

## Commands discussed in related project chats

These are scoped checks or optional troubleshooting actions. The [operations reference](operations.md) explains application-proxy checks. The [simulation workflow](simulation-workflow.md) explains when the visualizer bridge can be recovered and how to verify the cycle.

### Find the effective Git remote and optional application proxy

```bash
git remote -v
git remote get-url origin
git config --get remote.origin.url
git config --show-origin --get-regexp '^url\..*\.insteadof$'
command -v mystproxy mystvpn
mystproxy status
mystvpn config effective
systemctl --user is-active mystproxy.service
ip -4 route show default
```

### Recover only a confirmed failed ROS bridge

```bash
kubectl -n app-resources delete pod rs-flowstate-ros-bridge-0 --wait=true --timeout=45s
kubectl -n app-resources wait --for=condition=Ready pod/rs-flowstate-ros-bridge-0 --timeout=90s
kubectl -n app-resources get pod rs-flowstate-ros-bridge-0
```

### Attach the Gazebo viewer and run the documented single-cycle command

```bash
GZ_PARTITION=intrinsic_sim gz sim -g
```

```bash
cd /data/Intrinsic/src/intrinsic-omts
bazel run //src:omts_app -- \
  --address=localhost:17080 \
  --config=configs/lab_bb_01/app_config.yaml \
  --num_cycles=1
```

The Executive and pose-service logs independently verify the completed 2026-12-03 cycle. See the [full acceptance checks](simulation-workflow.md). The original application terminal exit code was not preserved.
