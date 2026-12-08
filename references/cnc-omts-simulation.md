# Default CNC OMTS simulation

This workflow uses the default OMTS setup with the UR5e arm, CNC enclosure, and Schunk vise. The reference checkout used Ubuntu 24.04.4 amd64, Core `20261022.0`, OMTS `20261102.0`, and a local Gazebo simulation on `localhost:17080`.

## Prepare the CNC cell

To move from Lab BB-01 or another deployed scene, use the [workcell switching procedure](switch-workcells.md).

Use the [fresh deployment runbook](fresh-deployment.md) to bring up Core. Install FoundationPose, FoundationStereo, and SAM 3 using [the model asset steps](simulation-workflow.md#1-prepare-the-three-perception-model-dataassets). For a fresh default CNC deployment, run the following from the OMTS checkout. On a working CNC deployment, proceed to the checks below.

```bash
bazel run //:omts_solution -c opt -- \
  --address=localhost:17080 \
  --operation_mode=sim
```

Use `GZ_PARTITION=intrinsic_sim gz model --list` to verify that the running scene contains `cnc_enclosure`, `schunk_egp_64nnb`, and `raw_stock_2x3x5`. If the pose RPC returns `UNAVAILABLE: no healthy upstream`, check the estimator Pod, its ready endpoint, and its startup logs. On the reference host, the first startup error was `NOT_FOUND` for `ai.intrinsic.nvidia_pose_estimator.foundationpose_models`. The model bundles were still available locally. Installing the missing model assets and [recreating the service instance](simulation-workflow.md#3-bind-model-assets-and-wait-for-the-service-listener) restored `1/1 Running`, successful model warmup, and `Server listening` on port `9090`.

## Register and persist the CNC workpiece estimator

Check the live installed assets before registering. If the verified CNC estimator ID is already present, reuse it.

```bash
inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version
```

On a fresh deployment where it is absent, register it once after the scene and estimator service are ready.

```bash
bazel run @intrinsic-core//intrinsic_perception/intrinsic/perception/service/ioc_train_service/tools:register_using_ioc_train_service -- \
  --address=localhost:17080 \
  --scene_object_id=ai.intrinsic.raw_stock_2x3x5 \
  --pose_estimator_id=ai.intrinsic.raw_stock_2x3x5_cnc_ab_rectangular_metal_block \
  --refinement_iters=5 \
  --confidence_threshold=0.15 \
  --visibility_threshold=0.15 \
  --text_prompt="rectangular metal block"
```

Keep this setting under `vision` in `configs/omts/app_config.yaml` and confirm that the app loader reads it. The registration command stores a DataAsset in the live registry. The YAML selects that asset, and the command above is the replay recipe for a new cluster.

```yaml
pose_estimator_id: "ai.intrinsic.raw_stock_2x3x5_cnc_ab_rectangular_metal_block"
```

When three retries return zero detections, correlate the camera and pose-service logs with that operation. In the reference CNC scene, the RGB-D frames and CAD reached the service. The `cuboid` prompt peaked at `0.1120` in a fixed-view A/B test and produced no pose at the `0.15` threshold. On the same capture, `rectangular metal block` kept eight initial SAM 3 proposals and returned three poses. The first matched the stock with a center error of 0.94 mm and a symmetry-adjusted rotation error of 0.59°. The other two were false positives. Compare the first returned mask and pose with the actual stock before using a prompt change for motion. This OMTS checkout consumes `estimates[0]`.

## Run one cycle and verify the result

Check that the current simulation is idle, the CNC models are present, and ICON reports `Operational Status: ENABLED`. Keep the Gazebo viewer open to the active simulation. Run one cycle from the OMTS checkout.

```bash
timeout 8s inctl icon status --address=localhost:17080 --instance_name=icon
GZ_PARTITION=intrinsic_sim timeout 8s gz model --list
bazel run //src:omts_app -- \
  --address=localhost:17080 \
  --config=configs/omts/app_config.yaml \
  --num_cycles=1
```

Match the Executive operation and Gazebo events by timestamp. Require the same `raw_stock_2x3x5` to attach to the gripper, settle on the Schunk vise, attach to the gripper again, and return to the infeed surface. The simulator records these transitions as `is attached to robot at link`, `Attaching to .../schunk_egp_64nnb/link/base_link`, and `Attaching to .../enclosure/link/base_link`. Require Executive `SUCCEEDED` and application `Execution successful` with exit code 0. When the kubelet log proxy returns HTTP 502, use the current Pod UID and the [local CRI log method](simulation-workflow.md#3-bind-model-assets-and-wait-for-the-service-listener).

The 2026-12-08 reference run produced two poses using the persisted CNC estimator. Executive operation `7ecc5597697d5dd342512fff2d7057ab` started at 12:38:01 and succeeded at 12:39:56 UTC+08, about 115 seconds later. Gazebo recorded vise contact at 12:39:07, pickup from the vise at 12:39:43, and final infeed contact at 12:39:57. The final stock center was `(0.414735, -0.046879, 1.063100)` m. The simulated CNC configuration sends a cycle-start pulse, sets `cycle_complete_input_pin` to `null`, and uses a two-second timed wait.
