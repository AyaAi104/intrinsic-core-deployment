# Switch workcells and verify the new scene

Use this for a deployed Intrinsic cluster when changing the OMTS workcell or bringing up another supported scene. The examples use the pinned OMTS checkout and local Gazebo simulation on `localhost:17080`. Use the target project's deployment entry point and the user's requested endpoint and mode for a different project.

## 1. Resolve the target before changing the live deployment

Identify the repository revision, solution target, setup selector, runtime operation mode, application entry point, and matching application config. Read the target README, `BUILD` and `.bazelrc`, then trace the chosen selector to its scene updates, simulator, robot, gripper, camera, and optional machine resources. Inspect the application config for the resource names, frames, workpiece, pose-estimator ID, and cycle options it expects. Record a distinctive robot asset and one or more Gazebo model names for the target so you can verify what was actually deployed.

For the pinned OMTS release, `BUILD` accepts these two values for `//:setup`.

| Target | Deployment selector | Application config | Runtime identity | Stock estimator |
| --- | --- | --- | --- | --- |
| Lab BB-01 | `--//:setup=lab_bb_01` | `configs/lab_bb_01/app_config.yaml` | UR3e and CAW enclosure | `ai.intrinsic.raw_stock_2x3x5_estimator_text` with `cuboid` |
| Default CNC | `--//:setup=omts` | `configs/omts/app_config.yaml` | UR5e, `cnc_enclosure`, and `schunk_egp_64nnb` | `ai.intrinsic.raw_stock_2x3x5_cnc_ab_rectangular_metal_block` after the [verified configuration change](cnc-omts-simulation.md#register-and-persist-the-cnc-workpiece-estimator) |

For a new scene, confirm that the target is wired to its resources and that all referenced frames and device capabilities exist. Confirm the selector's registration in `BUILD`. The pinned checkout includes `configs/kr_10` as a stub and registers the two UR setups above. If the user requests implementation of an unwired scene, first connect its solution target, scene updates, simulation resources, and matching app config in that project's build. Verify the build before changing a live deployment. When only a scene edit is requested inside the current solution, use the project's [cell customization workflow](https://github.com/intrinsic-ai/intrinsic-core/blob/20261022.0/developer_resources/learn/tutorials/cell_customization.md) and confirm how the edit is saved into the deployment baseline.

## 2. Capture the current state and confirm it is idle

Record the current checkout and deploy command, mode, matching app config, installed asset IDs, and any scene updates needed to restore it. Preserve model bundles and estimator registration commands locally. A Bazel client that has exited can leave an operation in the Executive. Check the current operation before changing the workcell. An active, suspended, or queued operation needs to reach its intended end or be handled according to the requested scope.

In the pinned OMTS checkout, the following checks require the already built OMTS app runfiles. The SDK query reads the current Executive operation. Use the target project's SDK environment and list all operations if its Executive exposes more than one.

```bash
GZ_PARTITION=intrinsic_sim timeout 8s gz model --list
inctl asset instance get ur_module --view basic --address=localhost:17080
inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version

rf="$PWD/bazel-bin/src/omts_app.runfiles"
RUNFILES_DIR="$rf" PYTHONDONTWRITEBYTECODE=1 timeout 15s \
  "$rf/_main/src/_omts_app.venv/bin/python3" - <<'PY'
from intrinsic.solutions import deployments

executive = deployments.connect(address="localhost:17080").executive
if executive.has_operation:
    operation = executive.operation
    print(operation.name, "done=", operation.proto.done,
          "state=", operation.metadata.operation_state)
else:
    print("No Executive operation")
PY
```

Use a terminal operation or an empty operation list as completion evidence. A failed query leaves the state unverified. Save a world snapshot with `inctl world print --address=localhost:17080 --world_id=world --output=json` when scene state matters. Use the saved project files and registration commands as the redeployment recipe.

## 3. Deploy the matching workcell

For an idle local deployment, use the target project's normal update path. The pinned `//:omts_solution` target uses the deployment update path, so CNC and Lab BB-01 can be switched directly while both are in simulation mode. Stop first when the documented transition calls for it. The pinned OMTS README requires `inctl solution stop --address=localhost:17080` for transitions between real and simulation mode. A world reset restores the active deployment's baseline. Deploy the target to change its setup, robot, or resource graph.

Run one of these commands from the OMTS checkout for the desired target.

```bash
# CNC to Lab BB-01
bazel run //:omts_solution -c opt --//:setup=lab_bb_01 -- \
  --address=localhost:17080 --operation_mode=sim
```

```bash
# Lab BB-01 to the default CNC workcell
bazel run //:omts_solution -c opt --//:setup=omts -- \
  --address=localhost:17080 --operation_mode=sim
```

Wait for solution deployment and resource readiness. Capture dependency, build, deployment, and readiness output and its exit code. These stages have distinct failure modes. For a new selector or target, target analysis with `bazel build --nobuild` and the intended build flags can catch wiring errors before replacing the current workcell.

## 4. Verify the identity and restore missing runtime dependencies

1. Query the deployed robot asset and Gazebo models again. For OMTS use `inctl asset instance get ur_module --view basic --address=localhost:17080` and `GZ_PARTITION=intrinsic_sim timeout 8s gz model --list`. The app's `cell:` log line reports its YAML, so use live resources to confirm the actual scene. For another workcell use the robot instance and distinctive objects identified in step 1.
2. Compare the post-switch asset list with the requirements of the new scene. The pinned deployment update clears and repopulates the runtime resource database from the deployable application. A stop also clears runtime assets. Manually installed model bundles and registered pose estimators may need restoration. Reuse the original local artifacts and restore the missing assets.
3. Verify service readiness in dependency order. For OMTS, confirm Gazebo models, ICON `ENABLED`, and the camera. Follow [the perception restoration order below](#restore-perception-from-existing-bundles) before running the app.
4. Load the intended application config through the project's own parser. Check that the selected vision service, camera, estimator, tool, and scene frame names resolve against the active target. Confirm camera visibility and a plausible pose before motion when the view, workpiece, or prompt has changed.

The pinned OMTS post-deployment checks include these commands.

```bash
inctl asset instance get ur_module --view basic --address=localhost:17080
GZ_PARTITION=intrinsic_sim timeout 8s gz model --list
timeout 8s inctl icon status --address=localhost:17080 --instance_name=icon
inctl asset list --address=localhost:17080 --asset_types=data --output_type=id_version
sudo k3s kubectl --request-timeout=8s -n app-resources get pod \
  rs-gazebo-simulator-0 rs-icon-0 rs-orbbec-camera-0 rs-nvidia-pose-estimator-service-0
```

### Restore perception from existing bundles

For the two pinned OMTS scenes, [restore the missing perception assets with one command](simulation-workflow.md#restore-perception-with-one-command). Use the following checks for manual recovery or to adapt the sequence to another scene.

1. Use [the registry and bundle check](simulation-workflow.md#check-installed-assets-and-local-bundles) after the new scene is active. Inventory the three model IDs and the stock estimator named by the target YAML. Resolve the three Bazel bundle paths before deciding what needs a rebuild.
2. [Install the missing model assets](simulation-workflow.md#register-missing-model-assets-from-local-bundles) in order from the local bundles. Verify each install and then all three IDs. If the pose service remains in `CrashLoopBackOff` with a missing-model `NOT_FOUND`, [recreate the estimator instance](simulation-workflow.md#3-bind-model-assets-and-wait-for-the-service-listener) after model registration. Wait for the new Pod, warmup, the listener log, and a ready endpoint. Keep an already healthy instance.
3. If the target stock estimator is missing, use the [Lab BB-01 cuboid registration](simulation-workflow.md#4-register-the-workpiece-and-test-the-camera) or the [CNC estimator recipe](cnc-omts-simulation.md#register-and-persist-the-cnc-workpiece-estimator). For another scene, use its configured estimator and matching scene-object CAD. Confirm the saved estimator ID in the live registry before attempting a cycle.

On 2026-12-08, the Lab BB-01 switch left the three model IDs and the Lab stock estimator absent. `UNAVAILABLE: no healthy upstream` came from an estimator Pod that was restarting on the first missing model ID, FoundationPose. Reusing all three local bundles, recreating the failed service, and registering the Lab `cuboid` estimator restored `1/1 Running` with zero restarts, `Server listening` on port 9090, a ready EndpointSlice, and the four expected asset IDs. This checkpoint verified asset registration and service startup. A separate operation verifies camera inference and the load/unload cycle.

## 5. Run and accept one cycle

Run the target's matching application once after the above checks. Use its own cycle limit if it differs from OMTS.

```bash
# Lab BB-01
bazel run //src:omts_app -- \
  --address=localhost:17080 --config=configs/lab_bb_01/app_config.yaml --num_cycles=1
```

```bash
# Default CNC workcell
bazel run //src:omts_app -- \
  --address=localhost:17080 --config=configs/omts/app_config.yaml --num_cycles=1
```

Match the new operation ID and timestamps across the app, Executive, and simulator. Require a successful app exit, Executive `SUCCEEDED`, and simulator evidence of the requested outcome. For CNC use [the vise contact, retrieval and return checks](cnc-omts-simulation.md#run-one-cycle-and-verify-the-result). For another scene name its expected physical transitions during discovery, then check those transitions or the equivalent simulator evidence. Record the command, actual outcome, and any condition left unresolved.

## Diagnose a failed switch and restore the previous workcell

| First failed stage | Investigation and recovery |
| --- | --- |
| Selector rejected, missing config, or build fails | Check the actual target, allowed selector values, version pins, and first build error. Fix source wiring or recover the indicated dependency using [the build and download incidents](incidents.md). Run deployment after the build succeeds. |
| Deploy succeeded but the wrong scene is active | Compare installed robot asset and unique model names with the intended pairing. Check the [effective endpoint and network path](operations.md#check-the-effective-network-path), runtime mode, and ChartAssignment events. Pair the deployed target with its matching app config before running a cycle. |
| Resources pending or scene absent | Use `sudo k3s kubectl get chartassignments` and `sudo k3s kubectl get pods -A` to discover actual names and states. Read the failing Pod's events and logs. Check for image pulls, storage, missing GPU allocation, or an accidentally selected real-mode deployment. |
| Pose RPC shows `no healthy upstream` | Check the target service endpoint and listener first. On `CrashLoopBackOff` with a missing model ID, restore the missing model asset and recreate the affected instance. Use [local CRI logs](simulation-workflow.md#3-bind-model-assets-and-wait-for-the-service-listener) if the kubelet proxy fails. |
| App fails on an unknown frame, device, or asset | Match the application YAML to the running manifest and current world. Validate the config and restore the exact referenced asset or fix the target's scene definition. |
| New scene fails while creating the world or starting ICON | A missing object during world creation points to scene update and instance names. An inconsistent hardware configuration can indicate a control-frequency mismatch. Check the module alias, update rate, and instance name across the manifest, hardware config, and ICON config. |
| ICON fault or a healthy pose RPC returns zero detections | Follow the corresponding [ICON or camera recovery branch](lab-bb-01-reset-recovery.md#diagnose-the-first-failed-stage). Check the target scene's actual RGB-D view and SAM 3 scores before adjusting a prompt or threshold. |
| Tree finishes but physical evidence is incomplete | Correlate the latest operation, simulator log, and app mode. Check whether the Executive is in preview. On a verified local simulation, use the [documented Executive mode override](simulation-workflow.md#6-run-and-verify-one-loadunload-cycle) when needed. |

If a failed target needs to be rolled back, use the recorded revision, previous deployment target, selector, mode, and app config. Reapply the previous scene's saved changes and restore its missing assets. Verify the live identity and readiness again, and run a cycle when the task calls for it. Report the restored workcell and the target failure separately.

In the pinned checkout, the supporting source includes OMTS `BUILD`, `.bazelrc`, and README §4.2–4.4, plus Core `intrinsic/kubernetes/workcell_spec/deploy_service.go` and `runtimedbtransfer.go` for runtime asset replacement.
