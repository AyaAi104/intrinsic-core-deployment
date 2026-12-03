#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  printf 'Usage: %s INTRINSIC_ROOT\n' "$0" >&2
  exit 2
fi
workspace=$(realpath -e -- "$1")
module="$workspace/src/intrinsic-omts/MODULE.bazel"
distdir="$workspace/omts-distfiles"
[[ -r "$module" ]] || { printf 'Missing %s\n' "$module" >&2; exit 2; }
mkdir -p "$distdir"
cd "$distdir"
exec 9>.omts-bundles.lock
flock -n 9 || { printf '%s\n' 'Bundle prefetch already running.' >&2; exit 1; }

download() {
  local asset=$1 release hash attempt=0
  hash=$(awk -v asset="$asset" 'index($0, "\"" asset "\"") { found=1 } found && /sha256 = / { split($0, fields, "\""); print fields[2]; exit }' "$module")
  [[ $hash =~ ^[0-9a-f]{64}$ ]]
  if [[ -f $asset ]] && printf '%s  %s\n' "$hash" "$asset" | sha256sum --check; then
    return
  fi
  release=intrinsic-omts/releases/download/20260922.0
  [[ $asset != moveit_* ]] || release=intrinsic-moveit/releases/download/v0.0.4
  printf 'Downloading %s\n' "$asset"
  until curl --noproxy '*' -fsSL -C - --connect-timeout 15 --speed-limit 1024 --speed-time 90 -o "$asset.part" "https://github.com/intrinsic-ai/$release/$asset"; do
    attempt=$((attempt+1)); (( attempt < 12 )) || return 1
    sleep 10
  done
  printf '%s  %s\n' "$hash" "$asset.part" | sha256sum --check
  mv -- "$asset.part" "$asset"
  stat -c '%n %s bytes' "$asset"
}

printf 'Parallel resume started at '; date -Is
pids=()
for asset in hand_e_gripper_service.bundle.tar hand_e_gripper_cmd_skill.bundle.tar flowstate_ros_bridge.bundle.tar orbbec_gemini_driver.bundle.tar moveit_plan_grasp_skill.bundle.tar; do
  download "$asset" &
  pids+=("$!")
done
status=0
for pid in "${pids[@]}"; do
  wait "$pid" || status=1
done
printf 'Download status %s at ' "$status"; date -Is
exit "$status"
