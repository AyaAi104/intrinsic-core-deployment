#!/usr/bin/env bash
set -u

export NO_PROXY='localhost,127.0.0.1,::1'
export no_proxy="$NO_PROXY"
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy

printf '\n== Boot and K3s ==\n'
printf 'Boot ID: '
cat /proc/sys/kernel/random/boot_id
printf 'K3s enabled: '
systemctl is-enabled k3s
printf 'K3s active: '
systemctl is-active k3s

printf '\n== Host GPU ==\n'
if [[ -r /sys/module/nvidia/version ]]; then
    printf 'Loaded NVIDIA module: '
    cat /sys/module/nvidia/version
fi
if command -v nvidia-smi >/dev/null; then
    timeout 8 nvidia-smi --query-gpu=name,driver_version --format=csv,noheader
else
    printf '%s\n' 'nvidia-smi unavailable.'
fi

printf '\n== Local API and visualization ==\n'
for port in 17080 17447 8123; do
    if timeout 2 bash -c ': </dev/tcp/127.0.0.1/"$1"' bash "$port" 2>/dev/null; then
        printf '127.0.0.1:%s reachable\n' "$port"
    else
        printf '127.0.0.1:%s unreachable\n' "$port"
    fi
done
pgrep -ax rviz2 || printf '%s\n' 'No rviz2 process.'
if command -v inctl >/dev/null; then
    if timeout 8 inctl asset list --address localhost:17080 >/dev/null; then
        printf '%s\n' 'Intrinsic asset API responded.'
    else
        printf 'Intrinsic asset API check failed (exit %s).\n' "$?"
    fi
else
    printf '%s\n' 'inctl unavailable.'
fi

printf '\n== Local Kubernetes workloads ==\n'
if ! command -v kubectl >/dev/null; then
    printf '%s\n' 'kubectl unavailable; no cluster queried.'
    exit 1
fi
if ! server=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}'); then
    printf '%s\n' 'Could not read the selected kubeconfig; no cluster queried.'
    exit 1
fi
case "$server" in
    https://127.0.0.1:6443|https://localhost:6443|'https://[::1]:6443') ;;
    *)
        printf '%s\n' 'Selected context is not the expected local K3s endpoint; no cluster queried.'
        exit 1
        ;;
esac
if ! proxy=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.proxy-url}') || [[ -n "$proxy" ]]; then
    printf '%s\n' 'Unable to verify a direct kubeconfig connection; no cluster queried.'
    exit 1
fi

kube=(kubectl --request-timeout=5s)
if ! "${kube[@]}" get nodes -o 'custom-columns=NAME:.metadata.name,READY:.status.conditions[?(@.type=="Ready")].status,GPU_SHARES:.status.allocatable.nvidia\.com/gpu'; then
    exit 1
fi
"${kube[@]}" get chartassignments -A
"${kube[@]}" -n kube-system get daemonset nvidia-device-plugin
for namespace in app-intrinsic-base app-intrinsic-app-chart app-resources; do
    printf '\n-- %s --\n' "$namespace"
    "${kube[@]}" -n "$namespace" get pods
done
