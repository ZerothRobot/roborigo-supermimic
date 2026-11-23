# SuperMimic reproduction — milestone log
Times are local time (CEST, UTC+2) unless marked UTC. One GPU (RTX PRO 6000 Blackwell), 48 CPU threads.

| Time | Milestone |
|---|---|
| 2026-10-21 16:55 | Task start; paper read (no public code: project page says "Coming soon") |
| 2026-10-21 17:00 | Cloned IsaacLab main @ 46d6cc3 (VERSION 3.0.0); started kitless image build (Dockerfile.kitless) |
| 2026-10-21 17:01 | Kitless image built (isaac-lab-kitless:main-46d6cc3, +tmux/ffmpeg -> supermimic:latest); container 'supermimic' up |
| 2026-10-21 17:07 | Task 1 done: stock Isaac-Velocity-Flat-G1 PPO trains kitless on Newton/MuJoCo-Warp (physics=newton_mjwarp), 4096 envs, ~224k steps/s |
| 2026-10-21 17:16 | G1 29-DoF asset working on MJWarp (URDF->MJCF->USD, BeyondMimic actuators): ~640k control steps/s @4096 envs |
| 2026-10-21 17:26 | Full SuperMimic pipeline (sim collect -> WM fit -> BPTT policy+critic) runs end-to-end; debugging WM loss scale and speed (0.66 it/s) |
| 2026-10-21 17:49 | Speed fixes (torch.compile, batched reward/critic/WM-error, bf16 MLPs): 0.66 -> 3.1 it/s. MAIN RUN STARTED: logs/lafan1_main (tmux 'lafan1_main' in container) |
| 2026-10-21 17:50 | Restarted main run with njmax=500/nconmax=128 (rare MJWarp constraint overflow during falls) |
| 2026-10-21 18:11 | First checkpoint (it 2000, 0.15 h train time): eval normalized return 0.541, 12/40 clips failed. Eval watcher started (tmux 'eval_main') |
| 2026-10-21 18:19 | it 4000 (0.41 h train time): eval normalized return 0.685, 4/40 failed |
| 2026-10-21 18:32 | it 6000 (0.62 h train time): eval normalized return 0.781, 1/40 failed |
| 2026-10-21 18:47 | it 8000 (0.82 h train time): eval normalized return 0.779, 2/40 failed. Failure analysis of fallAndGetUp1_subject5 (it 6000): genuine tracking failure in a get-up (robot rolls over), paper tilt termination fires correctly |
| 2026-10-21 18:39 | Success criterion set: eval return >= 0.82 AND 40/40 clips without termination |
| 2026-10-21 18:57 | it 10000 (1.04 h train time): eval normalized return 0.811, 1/40 failed (fallAndGetUp2_subject3) |
| 2026-10-21 19:10 | **RETURN TARGET REACHED**: it 12000 (1.24 h train time, ckpt saved 2026-10-21 17:05:52 UTC): eval normalized return 0.824 >= 0.82 (paper: 0.82 at 1.2 h on H100); 1/40 failed (jumps1_subject2) |
| 2026-10-21 19:23 | **REPRODUCED (both criteria)**: it 14000, 1.47 h train time (ckpt saved 2026-10-21 17:19:24 UTC = 19:19 CEST): eval normalized return 0.829 >= 0.82 AND 0/40 clips failed |
| 2026-10-21 19:31 | Training stopped by request at it ~15700 (1.67 h train time); last checkpoint ckpt_014000 (the 40/40 one) |
| 2026-10-21 19:44 | Reproduction video rendered (results/supermimic_lafan1_it14000_reproduced.mp4); container removed, GPU released |

## 2026-10-26 — 本机复现（RTX 4090 48 GB，无 Docker，原生 uv 环境）

时间均为 CST（UTC+8）。主机未安装 Docker，改用本机 Python 3.12 venv 安装同一套
Isaac Lab 3 kit-less 依赖（Newton + MuJoCo-Warp）。G1 主训练在机器人参数化之前启动，
迁移完成后以 `tools/test_env.py` 逐位回归确认 G1 的状态、FK 与奖励数值不变。

| 时间 | 里程碑 |
|---|---|
| 22:13 | 检查主机：RTX 4090 48 GB / 驱动 580 / CUDA 13.0；无 Docker，有可用的 sudo 与 uv |
| 22:16 | 克隆 IsaacLab `main` @ 46d6cc3，开始 `uv sync --frozen --extra importers --extra test`（22:24 完成） |
| 22:26 | LAFAN1 G1 数据（40 段、264,705 帧）与 G1 描述下载完成；生成 `g1_29dof.xml` 与 `g1_29dof.usda` |
| 22:30 | `tools/test_env.py` 通过：FK 位置误差 5.99e-7 m，状态回灌误差 0 |
| 22:34 | G1 主训练启动（`logs/lafan1_main`，4096 envs，tmux `lafan1_main`）；评估 watcher 启动 |
| 22:47 | 首个检查点 it 2000（0.21 h）：归一化回报 0.5507，12/40 终止（原 RTX PRO 6000：0.541，12/40） |
| 22:48 | RoboRigo 资产迁入：复制 MJCF/网格并生成 `roborigo.usda`；`supermimic/robots` 参数化完成 |
| 22:54 | RoboRigo 数据重定向完成：40 段、264,705 帧（2.45 h），与 G1 数据帧数逐一对应 |
| 22:58 | `tools/test_env.py --robot roborigo` 通过：FK 位置误差 1.80e-7 m；G1 回归数值逐位一致 |
| 23:00 | RoboRigo 训练冒烟通过（collect → 世界模型 → BPTT）；WM 误差收敛到 0.037 |
| 23:09 | G1 评估 it 4000（0.52 h）：归一化回报 0.7353，3/40 终止（原：0.685，4/40） |
| 23:40 | G1 评估 it 8000（1.05 h）：归一化回报 0.7885，2/40 终止（原：0.779，2/40） |
| 23:57 | **G1 两项判据同时达成**：it 10000（1.32 h）归一化回报 0.8272 ≥ 0.82，0/40 终止（原：0.82 @ 1.2 h，0/40 @ 1.47 h） |
| 00:05 | G1 训练在 it ~11150 手动停止（最后检查点 ckpt_010000）；释放 GPU 供 RoboRigo 使用 |
| 00:06 | 迁移后代码复评 ckpt_010000：0.8275，0/40，与原评估一致；渲染 `results/supermimic_rtx4090_g1.mp4`，绘制 `results/success_curve_rtx4090.png` |
| 00:06 | RoboRigo 主训练启动（`logs/roborigo_main`，4096 envs，tmux `roborigo_main`）；评估 watcher 启动 |
| 00:22 | RoboRigo 评估 it 2000（0.22 h）：0.4359，20/40 终止 |
| 00:37 | RoboRigo 评估 it 4000（0.46 h）：0.5752，13/40 终止 |
| 00:52 | RoboRigo 评估 it 6000（0.72 h）：0.7047，3/40 终止 |
| 01:07 | RoboRigo 评估 it 8000（0.96 h）：0.7168，4/40 终止 |
| 01:21 | RoboRigo 评估 it 10000（1.19 h）：0.7287，4/40 终止 |
| 01:35 | **RoboRigo 最优检查点** it 12000（1.43 h）：0.7690，1/40 终止（dance1_subject1） |
| 01:49 | RoboRigo 评估 it 14000（1.66 h）：0.7536，3/40 终止 |
| 02:03 | RoboRigo 评估 it 16000（1.90 h）：0.7622，3/40 终止；曲线进入平台期 |
| 02:05 | RoboRigo 训练在 it ~16450 停止（最后检查点 ckpt_016000，最优为 ckpt_012000） |
| 02:06 | RoboRigo 复评 ckpt_012000：0.7680，1/40；渲染 `results/supermimic_rtx4090_roborigo.mp4`，绘制 `results/roborigo_success_curve.png` |
