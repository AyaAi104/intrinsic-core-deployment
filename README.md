# Intrinsic-Core-Deployment

[English](#english) | [简体中文](#简体中文)

## English

This Codex skill takes an Ubuntu host from a fresh Intrinsic Core installation to a verified OMTS load/unload cycle in Lab BB-01 or the default CNC simulation. It includes the pinned project commands, the reason for each stage, diagnostic decision points, and the evidence used to accept each stage. It also supports resuming an existing deployment.

Invoke it with `$intrinsic-core-deployment`. To install on another machine, place the entire `intrinsic-core-deployment` directory under your configured Codex skills directory, typically `~/.codex/skills/`, and start a new session. Keep the references and scripts alongside `SKILL.md`. The skill uses local logs and the installed tools on the target host and can start without the previous project's chat or artifacts.

| What you need | Where to start |
| --- | --- |
| Plan a fresh Ubuntu deployment | [Fresh deployment](references/fresh-deployment.md) |
| Install perception assets, visualize, and run one cycle | [Simulation workflow](references/simulation-workflow.md) |
| Register missing model and stock assets for the deployed workcell | [One-command perception restoration](references/simulation-workflow.md#restore-perception-with-one-command) |
| Switch between workcells or bring up a supported new scene | [Workcell switching and recovery](references/switch-workcells.md) |
| Run the default CNC cell and verify load into and retrieval from the vise | [CNC OMTS simulation](references/cnc-omts-simulation.md) |
| Diagnose a failure before retrying | [Incident catalog](references/incidents.md) |
| Resume after reboot or capture a handoff | [Operations](references/operations.md) |
| Look up commands from the original deployment | [Command history](references/command-history.md) |

The reference combination was Ubuntu 24.04.4 amd64, Intrinsic Core `20261022.0`, and OMTS `20261102.0`. On 2026-12-03, the reference host produced one camera pose estimate and the Lab BB-01 behavior tree completed with Executive `SUCCEEDED`. The simulation runbook records the proof and explains how to verify a fresh deployment independently.

## 简体中文

这个技能覆盖 Ubuntu 上从零部署 Intrinsic Core 和 OMTS，到用仿真相机识别工件、在 Gazebo 或 RViz 中观察工位，以及验收 Lab BB-01 或默认 CNC 工位的一轮上下料。英文手册逐阶段列出命令、执行原因、常见故障的定位和修复办法、成功判据，也支持接续已有部署。

在 Codex 中输入 `$intrinsic-core-deployment`。换机器时，把整个 `intrinsic-core-deployment` 文件夹放入 Codex 的技能目录，通常是 `~/.codex/skills/`，然后开启新会话。请一并保留 `SKILL.md`、`references/` 和 `scripts/`。从零开始可直接按新机器的证据逐项验证。

- [从零部署](references/fresh-deployment.md)从系统准备开始，覆盖 K3s、GPU、Core 和 OMTS。
- [感知与上下料](references/simulation-workflow.md)记录模型、估计器、可视化、完整循环和本次成功证据。
- [一条命令恢复感知](references/simulation-workflow.md#restore-perception-with-one-command)从本地包补装模型、注册目标工位的毛坯估计器并核验服务。
- [工位切换与恢复](references/switch-workcells.md)覆盖 Lab BB-01、CNC 和新场景的部署、资产复查、单轮验收及故障定位。
- [CNC 工位仿真](references/cnc-omts-simulation.md)记录估计器持久化、虎钳装料取回及单轮验收。
- [故障排查](references/incidents.md)按现象查原因、修复命令和后续核验。
- [重启与接续](references/operations.md)用于快检、网络诊断和交接记录。
- [历史命令](references/command-history.md)按原部署台账列出保留的命令，并注明原工作路径与脱敏范围。

本次实测系统为 Ubuntu 24.04.4 amd64。2026-12-03 的感知日志记录了 1 个工件姿态，Executive 确认 Lab BB-01 上下料行为树成功。新主机仍需按手册分别验证依赖、相机、Gazebo 和循环状态。
