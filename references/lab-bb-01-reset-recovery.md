# Lab BB-01 reset and recovery

Use this for an already deployed Lab BB-01 workcell on the local simulation endpoint `localhost:17080`. Use the checked-out Core and OMTS versions to confirm names when the deployment differs. Before a reset or restart, confirm that the sim is idle using the latest Executive operation. A locally exited Bazel client can leave an operation in the Executive.

## Order for the next run

To deploy a different workcell, use the [workcell switching procedure](switch-workcells.md).

1. Reuse the existing scene when it is healthy. If the last run failed, follow the [matching diagnosis](#diagnose-the-first-failed-stage). If you need to restore the initial Lab BB-01 scene, [use the coordinated reset](#choose-the-lab-bb-01-reset). [Verify ICON and the scene](#verify-icon-and-the-scene) before starting.
2. Keep the Gazebo viewer connected. Start one Lab BB-01 cycle from the OMTS checkout.
3. Verify a positive pose estimate and Executive `SUCCEEDED` for the new operation. Match both by the run time. The [cycle verification commands](simulation-workflow.md#6-run-and-verify-one-loadunload-cycle) show how to find the operation and its result.

```bash
cd "${INTRINSIC_ROOT:-/data/Intrinsic}/src/intrinsic-omts"
bazel run //src:omts_app -- \
  --address=localhost:17080 \
  --config=configs/lab_bb_01/app_config.yaml \
  --num_cycles=1
```

Allow any running reset or rollout to complete before starting the application. An application start during a Gazebo restart returned `Conductor failed to prepare for process start` with an upstream connection refusal. The Executive finalized that operation as `FAILED`. Recovery required starting a new operation.

## Diagnose the first failed stage

| Observable symptom | Next check |
| --- | --- |
| `ReadStatus failed: 'ur_module': The server is gone` or `FAULTED` before the arm moves | Inspect the controller state and the simulated hardware socket. |
| `Conductor failed to prepare for process start` during a restart | Check the Gazebo rollout, world discovery, and ICON status after the restart settles. |
| RGB-D capture completes and the pose skill reports `0 detections` | Check the SAM 3 output and compare the actual camera image with the software observation pose and the physical stock. |

### ICON fault or a silent clear-faults command

```bash
sudo k3s kubectl --request-timeout=8s -n app-resources get pods \
  rs-gazebo-simulator-0 rs-icon-0 rs-orbbec-camera-0 rs-nvidia-pose-estimator-service-0
stat -c '%F %n' /tmp/intrinsic_icon/ur_module.sock
timeout 8s inctl icon status --address=localhost:17080 --instance_name=icon
sudo k3s kubectl --request-timeout=8s -n app-resources logs rs-icon-0 -c rs-icon --since=15m \
  | rg 'ReadStatus failed|ClearFault|Waiting for hardware module|DEADLINE_EXCEEDED|ICON main loop started'
```

The reference deployment shared the host path `/tmp/intrinsic_icon` between Gazebo and ICON. Check the socket on the node that hosts these pods. A Gazebo reset can briefly remove the socket while `ur_module` is rebuilt, and ICON can report a fault during that interval. Pod readiness describes container health. The ICON status response verifies the controller. If pod log retrieval returns a kubelet proxy `502`, use the [local CRI log method](simulation-workflow.md#3-bind-model-assets-and-wait-for-the-service-listener) with the current pod UID and the container named above.

If the socket is present, Gazebo is ready, and ICON remains faulted, clear it once after authorization. The command prints its success message after the RPC returns. If it stays silent, check the log and socket from another terminal before sending another request. Interrupting the CLI can leave server-side reconstruction running. Verify `ENABLED` after the request settles.

```bash
inctl icon clear-faults --address=localhost:17080 --instance_name=icon
```

When the socket stays absent after reset or startup settles and ICON logs repeatedly show connection deadlines, inspect the Gazebo pod logs and rollout. On the reference host a targeted restart of the Gazebo simulator restored the missing socket. Run this only for that confirmed failure on the idle local simulation and with authorization. Wait for rollout completion, then recheck the Gazebo model, socket and ICON. Verify the camera view separately.

```bash
sudo k3s kubectl -n app-resources rollout restart statefulset/rs-gazebo-simulator
sudo k3s kubectl -n app-resources rollout status statefulset/rs-gazebo-simulator --timeout=90s
```

### Camera capture succeeds but returns zero detections

```bash
GZ_PARTITION=intrinsic_sim timeout 8s gz model -m raw_stock_2x3x5 --pose
sudo k3s kubectl --request-timeout=8s -n app-resources logs rs-nvidia-pose-estimator-service-0 \
  --since=15m --timestamps \
  | rg 'RunPoseEstimation called|Depth statistics|proposals survived|RunPoseEstimation completed'
```

Inspect messages for the current operation. `RunPoseEstimation called` followed by image and depth processing establishes that the RGB-D frames arrived. A line such as `0 / 200 proposals survived` places the failure at SAM 3 segmentation. Check the actual RGB image from the simulated wrist camera alongside the physical stock model. In the Gazebo GUI, the **Image Display** plugin can subscribe to `/orbbec_camera/rgb`. For a triggered camera, subscribe before a capture or cycle. Topic discovery alone confirms that the topic is advertised.

In a configured ROS visualizer shell, the following queries show the belief-world end effector and camera. Use the actual camera image to verify Gazebo's view. When comparing numeric Gazebo and ROS poses, transform the nested Gazebo camera into the same world frame first. The bounded TF listener can exit with `124` after successfully printing transforms.

```bash
timeout 6s ros2 run tf2_ros tf2_echo root gripper/tool_frame
timeout 6s ros2 run tf2_ros tf2_echo root orbbec_camera/body
```

If the wrist is already aimed at the stock, the [standalone pose check](simulation-workflow.md#4-register-the-workpiece-and-test-the-camera) can test one capture without commanding motion. Require a positive `Total detections`. The full cycle moves to `root/view` before acquisition. Keep the existing estimator and thresholds while checking why the workpiece is absent from the image.

## Choose the Lab BB-01 reset

- **Gazebo's bottom Reset button** in **World Control**, next to the playback controls, sends a native Gazebo world-control request. It resets simulation time and the Gazebo scene. Intrinsic's belief world can still reflect the previous run. Gazebo may rebuild simulation plugins, which can interrupt ICON's connection to the simulated `ur_module`. [Gazebo reset API](https://gazebosim.org/api/sim/10/reset_simulation.html)
- **`inctl world reset`** calls Intrinsic Conductor. Core restores the belief world used by planning and perception from the deployment's initial world, resets Gazebo from that scene, resumes world synchronization, and attempts to restart ICON. [Intrinsic world reset tutorial](https://github.com/intrinsic-ai/intrinsic-core/blob/20261022.0/developer_resources/learn/tutorials/cell_customization.md)

Use **`inctl world reset` for Lab BB-01** when starting over from the deployed scene or recovering from a mismatch between the camera view and the belief world. This discards scene changes made since deployment. Confirm the current operation has ended, then run the reset as a distinct authorized step.

```bash
inctl world reset --address=localhost:17080
```

Wait for `Successfully reset worlds` and then [verify ICON and the scene](#verify-icon-and-the-scene). The command can succeed even if the ICON restart fails. To trace a slow or failed reset, look for the following simulation-service markers.

```bash
sudo k3s kubectl --request-timeout=8s -n app-intrinsic-base logs deploy/world \
  -c simulation-service --since=15m \
  | rg 'ResetSimulation|Cloning sim world|Restarted ICON instance|Simulation reset was completed successfully|Starting SyncWorld session'
```

The pinned Core checkout implements these steps in `intrinsic_sdk/intrinsic/tools/inctl/cmd/world/reset.go` and `intrinsic/simulation/service/simulation_runtime.cc`.

### Verify ICON and the scene

```bash
timeout 8s inctl icon status --address=localhost:17080 --instance_name=icon
GZ_PARTITION=intrinsic_sim timeout 8s gz model -m raw_stock_2x3x5 --pose
```

Start the next cycle after ICON reports `Operational Status: ENABLED` and Gazebo returns the workpiece pose. A status timeout during startup can clear once the simulator reconnects. If ICON remains `FAULTED` or its status call keeps timing out, [check the simulated hardware socket and controller logs](#icon-fault-or-a-silent-clear-faults-command) before retrying the cycle.

## Verified incident and recovery

The reference Ubuntu 24.04.4 amd64 Lab BB-01 deployment used Core `20261022.0` and OMTS `20261102.0`. All times below are 2026-12-08 UTC+08.

| Time | Evidence |
| --- | --- |
| 09:52 | Gazebo restarted the simulated `ur_module`. ICON lost its old status connection. A later `clear-faults` request waited for `ur_module.sock`, which was absent. The Gazebo simulator rollout restored the socket and ICON reached `ENABLED`. |
| 10:09–10:18 | RGB-D capture reached the estimator. In the 10:18 attempt SAM 3 rejected all proposals on three captures, with a maximum observed score of 0.1347 at the 0.15 threshold. Gazebo still listed the stock. ROS TF placed the gripper at the programmed observation position. The subsequent live RGB capture showed only the enclosure and gripper. The stock was outside that image. |
| 10:26:30–10:26:33 | The coordinated reset cloned the initial world into the simulator, replaced the old world sync session, and restarted the ICON controller. ICON briefly reported the old connection gone. The new socket connected and ICON's main loop started. Both pods retained their identities. |
| 10:27–10:28 | With the same threshold of 0.15, SAM 3 retained a candidate at 0.3494 and the service returned **one pose estimate**. Gazebo logged the workpiece attaching to the gripper during pick and retrieval. Executive marked operation `82da8c83f1c438604abf073284e84edf` and its behavior tree `SUCCEEDED` at 10:28:42, about 66 seconds after start. |

Accept recovery when the current scene is queryable, ICON is `ENABLED`, a current request returns a valid workpiece pose, and the matching Executive operation reports `SUCCEEDED`. On the original host, deployment ledger steps 50–55 retain the raw evidence and the camera frame.
