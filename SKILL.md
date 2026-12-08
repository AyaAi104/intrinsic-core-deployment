---
name: intrinsic-core-deployment
description: Deploy, switch, and troubleshoot Intrinsic Core and OMTS workcell simulations on Ubuntu, including Lab BB-01, the default CNC cell, and supported new scenes. Covers K3s, NVIDIA and model assets, Gazebo or RViz, verified cycles, and recovery from startup, build, perception, or visualization failures.
---

# Intrinsic-Core-Deployment

Use the release-pinned Ubuntu runbooks to deploy, diagnose, and verify local OMTS simulations. The reference deployment used Ubuntu 24.04.4 amd64, Core `20261022.0`, OMTS `20261102.0`, Bazel `8.8.0`, and one NVIDIA GPU. The upstream getting-started guide names Ubuntu 26.04. The Ubuntu 24.04 adaptations were tested on the reference host with ROS 2 Jazzy. The Ubuntu 22.04 visualization route uses a separate Ubuntu 24.04 desktop or VM over SSH.

## Select the starting point

| Request or current state | Read |
| --- | --- |
| Empty host, fresh deployment, or install checklist | [Fresh Ubuntu deployment](references/fresh-deployment.md) |
| Add perception, open the Gazebo or RViz client, verify detection, or run load/unload | [Perception, visualization, and OMTS cycle](references/simulation-workflow.md) |
| Switch Lab BB-01, CNC, or another workcell and debug the transition | [Workcell switching and recovery](references/switch-workcells.md) |
| Run the default CNC cell with a Schunk vise, recover stock detection, or verify a complete CNC cycle | [CNC OMTS simulation](references/cnc-omts-simulation.md) |
| Resume Lab BB-01 after a reset, diagnose ICON faults or zero detections, or rerun a working cell | [Lab BB-01 reset and recovery](references/lab-bb-01-reset-recovery.md) |
| Command failed, download stopped moving, K3s or Bazel reports an error, or storage is full | [Observed incidents and repairs](references/incidents.md) |
| Reboot, resume automation, choose a network path, or update handoff records | [Recovery, verification, and records](references/operations.md) |
| Inspect earlier commands or map the original tracker to the runbook | [Historical command inventory](references/command-history.md) |

## Work from evidence

1. Establish the workspace and the selected stage. The worked example uses `/data/Intrinsic` with repos under `src/`. On an existing deployment read its `AGENTS.md`, latest ledger steps, and logs if present. On a new machine use the fresh runbook and choose a directory with adequate space.
2. Start recovery with the bundled [read-only status script](scripts/status.sh), or the relevant stage's focused checks. Reuse healthy services and verified artifacts. Discover current Pod names, versions, and network routes.
3. Use the command and verification for one affected stage at a time. Honor explicit sequencing and watch mode. When authorized to complete the whole deployment, advance only after verifying each dependency. Keep the solution deployment in `sim` mode. On a fresh deployment the default Executive mode drives Gazebo physics. If an earlier preview changed that mode, follow the simulation workflow's explicit override.
4. Separate installation, startup, and application success. For a complete demonstration, verify the three model assets and workpiece estimator, the pose RPC listener, a positive simulated-camera detection, and Executive `SUCCEEDED` for the requested cycle. Verify the viewer's connection and what was visibly observed separately. Capture a new date, command, status, key output, and any external sources for each step.

Use the bundled [Jazzy mesh client setup](scripts/setup-rviz-jazzy.sh) for the compatibility case described in the simulation workflow. The references and scripts travel with the skill. Older workspace files and cached artifacts can provide evidence or save downloads when available.
