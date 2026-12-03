# Recovery, verification, and records

## Resume an existing deployment

When the user only asks about the state, use read-only commands. If they ask to restore it, change the first failed dependency and check that it came back before touching downstream services. Keep existing builds and downloads running while they are making progress.

From the installed skill directory, run the [status script](../scripts/status.sh) with `bash scripts/status.sh`. It checks the local K3s context, loaded driver, API, node/GPU state and workloads. Optional visualization processes can be absent on a healthy headless host. For a new host without K3s, use the preflight in the [fresh runbook](fresh-deployment.md#0-select-a-platform-workspace-and-pins).

```bash
cat /proc/sys/kernel/random/boot_id
systemctl is-enabled k3s
systemctl is-active k3s
systemctl status k3s --no-pager
sudo journalctl -u k3s -b -n 80 --no-pager
sudo k3s kubectl --request-timeout=8s get nodes
sudo k3s kubectl --request-timeout=8s get chartassignments -A
sudo k3s kubectl --request-timeout=8s -n app-intrinsic-base get deploy
sudo k3s kubectl --request-timeout=8s -n app-intrinsic-app-chart get deploy executive gzserver
sudo k3s kubectl --request-timeout=8s -n app-resources get pods
inctl asset list --address=localhost:17080 --output_type=id_version
```

K3s was already enabled on the reference host and restored Core and OMTS after reboot. Start an installed inactive service with `sudo systemctl start k3s` when service recovery is requested. A driver that loads and a Ready GPU plugin need no reinstall. An inactive Gazebo client can be reopened while the server remains running. Beyond base readiness, check the estimator assets and inference separately. Ignore stale terminal PIDs and rediscover active ReplicaSet Pods by namespace, labels, and state.

| Port on the reference host | Purpose and evidence |
| --- | --- |
| `17080/tcp` | Local Workcell API. Use an `inctl asset list` request for application readiness. |
| `17127/tcp` | Local artifact registry. Verify `GET /v2/` via loopback when artifact uploads fail. |
| `17447/tcp` | ROS Zenoh client endpoint. Check ROS discovery after connecting. |
| `8123/tcp` | Loopback HTTP GLB server for Jazzy's mesh compatibility client. Use a real mesh/MarkerArray check. |
| `9090/tcp` on the estimator Pod | Reference pose gRPC listener. Discover current address and port from logs, then verify with an inference RPC through the solution. |

Istio also exposes HTTP `80` and Zenoh `7447` in the pinned stack. K3s LoadBalancer traffic can be NAT-forwarded. Use an actual local request and Service status when no listener is listed in `ss`. The Gazebo viewer uses Gazebo Transport and `GZ_PARTITION=intrinsic_sim`. It can detect the scene even if RViz is closed.

## Check the effective network path

Treat DNS, routes, TCP reachability, proxy authentication, TLS verification, and file integrity as separate checks. Determine which process made the request (shell, Git, Bazel server, Docker, K3s/containerd, or model client). Compare the same endpoint with the relevant configuration and with direct egress when permitted. Keep raw proxy credentials, Git authentication headers, signed URLs, and environment secrets out of the trace.

```bash
ip -4 route show default
ss -ltnp '( sport = :1080 or sport = :8118 or sport = :8123 or sport = :17447 )'
git config --show-origin --get-urlmatch http.proxy https://github.com
git config --show-origin --get-regexp '^url\..*\.insteadof$'
git remote get-url origin
systemctl show -p MainPID k3s
```

Read effective Git and service settings locally and redact credentials before sharing results. `getent ahostsv4 proxy.example` checks the actual configured proxy DNS name after substituting it. `git remote get-url origin` includes Git URL rewrites. `git config --get remote.origin.url` shows the stored origin. An old CNAME/IP, country or exit IP is historical evidence only.

The project used a separate local application-proxy setup in one session to keep SSH reachable. If the user's already configured helper exists, `command -v mystproxy`, `mystproxy status` and the socket check identify whether the optional listener is up. It used HTTP at `127.0.0.1:8118` and SOCKS5 at `127.0.0.1:1080`. Only start or refresh it if requested and suited to the current connection. The helper is independent from Core, and the old VPN exit and LAN proxy are never prerequisites. Preserve the SSH route on remote machines.

To compare official GitHub egress with the active proxy, use bounded requests against the actual endpoint and look at the TLS/status results. A direct shell request bypasses shell proxy settings, while an active VPN can still route the packets.

```bash
curl -fsSI --connect-timeout 5 --max-time 12 https://github.com/
curl --noproxy '*' -fsSI --connect-timeout 5 --max-time 12 https://github.com/
env -u HTTP_PROXY -u HTTPS_PROXY -u ALL_PROXY \
    -u http_proxy -u https_proxy -u all_proxy \
    GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com.proxy GIT_CONFIG_VALUE_0= \
    git ls-remote https://github.com/intrinsic-ai/intrinsic-core.git HEAD
```

The scoped Git override above assumes the historical URL-specific proxy setting. Inspect the effective URL match first, since a generic, more specific, or credential-bearing setting can behave differently. For Bazel, inspect the currently running server and build log before restarting any process. A mirror response with the first byte or HTTP `206` proves range access. A verified digest and complete file proves a usable download.

K3s's path to kubelet and its containerd image store are independent from Docker. When K3s API requests succeed but kubelet logs return an HTTP proxy `502`, read current CRI logs directly on the node if authorized. Derive names from the live namespace, Pod UID, and container name. Run `sudo k3s ctr -n k8s.io images ls` to verify a K3s-side image. If explicitly repairing service-wide proxy settings, build `NO_PROXY` around the actual node, Pod, and Service addresses and cluster DNS. Verify effective settings after a planned restart.

## Monitor and record a stage

1. Record the exact command, current directory, release pins, and date. For a stepwise user, capture output and stop after that step. Ask the user to take over password, login, or access prompts.
2. If the command runs a long time, check the original process and local log. Compare growth of partial files, network activity, GPU use, or engine cache timestamps. Reuse partial or verified files with the same digest. Preserve evidence from the attempt before retrying.
3. Keep key output lines, both output streams if needed, and the real exit code. When a pasted transcript omits the original exit code, mark it unobserved and add the exit code of an independent check. A quiet successful shell builtin such as `cd` can be verified by `pwd` in the same shell.
4. Record actual external URL strings and their roles. Ignore incidental documentation banners and local CAS references as external downloads. Strip secrets and ephemeral signed parameters where they would expose access. Record the status of each artifact, the next checkpoint, and what the live evidence proves.
5. When using the project's three trackers, update `intrinsic_core_deployment_log.md`, `intrinsic_core_deployment_log.pptx`, and `terminal1123.md` together. Keep Chinese result descriptions, original commands, and links together. Date-group entries, keep the PowerPoint slide concise, and put multiline commands and excerpts in notes. If there is an existing workspace helper, use it. Keep failed and completed entries and distinguish a passed runtime check from an installer exit code.

For a monitored, user-authorized command, do the following pattern in Bash with a new log filename. Replace the example command with the one the user authorized. A logfile is optional when the user asked for terminal display only.

```bash
set -o pipefail
inctl asset list --address=localhost:17080 2>&1 | tee /tmp/intrinsic-readiness-check.log
check_status=${PIPESTATUS[0]}
printf 'Exit %s\n' "$check_status"
```

## Evidence to keep for handoff

- Platform, exact checkout tags/commits, GPU/driver, workspace and cache paths.
- K3s readiness, Core API and registry, and whether the solution is in `sim`.
- The three model DataAsset IDs, workpiece estimator ID, gRPC startup, and a positive detection.
- Viewer connected to the live scene, the operation ID and Executive result, and visual observation if available.
- A short explanation for any skipped install command and the actual first incomplete stage. Verify dependencies on the target host after moving archives.
