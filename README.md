# Roborigo-SuperMimic

**An unofficial SuperMimic implementation for the 21-DoF Roborigo humanoid, with the 29-DoF Unitree G1 reproduction kept as a regression baseline.**

English | [简体中文](README_zh.md)

This repository reproduces *SuperMimic: Scaling Humanoid Whole-Body Control with One Differentiable
World Model* (Liao et al., CoRL 2026, [arXiv:2610.28480](https://arxiv.org/abs/2610.28480)) on
Isaac Lab 3 without Kit, using Newton with the MuJoCo-Warp solver. No official code was available
when this reproduction was built, so it is derived from the paper. It started from Chong Zhang's G1
reproduction; this fork adds a robot-parameterized training stack and the Roborigo embodiment.

> **Status.** Research code, not affiliated with the SuperMimic authors. The Roborigo baseline reaches
> **0.8177 normalized return with 0/40 early terminations** after 94k iterations and 10.1 GPU-hours
> on one RTX 4090, still **0.0023 below the 0.82 target**. The G1 reference reaches **0.8272 with
> 0/40** after 10k iterations and 1.32 h. The baseline checkpoint and ONNX export are in
> [`baseline/`](baseline/).

## Results

Target experiment: the controlled LAFAN1 comparison of Fig. 4a, with 40 retargeted clips (about
2.45 h of motion) on one GPU. Success means **normalized return >= 0.82 and 0/40 clips terminated
early**. Evaluation plays each clip once from its first frame with friction 1.0, no randomization,
no noise, and a deterministic policy.

### Roborigo

Four resumed runs (`roborigo_main` -> `_v2` -> `_v3` -> `_v4`); wall time is cumulative.

| Run | Iteration | Train time (h) | Normalized return | Failed clips |
|---|---:|---:|---:|---:|
| v1 | 2,000 | 0.22 | 0.4359 | 20/40 |
| v1 | 12,000 | 1.43 | 0.7690 | 1/40 |
| v3 | 52,000 | 5.68 | 0.8079 | 0/40 |
| v4 | 82,000 | 8.85 | 0.8172 | 0/40 |
| **v4** | **94,000** | **10.12** | **0.8177** | **0/40** |
| v4 | 100,000 | 10.75 | 0.8149 | 1/40 |

The run plateaued at 0.81-0.82 and did not cross 0.82 in the evaluated range. The best checkpoint is
`roborigo_main_v4/ckpt_094000.pt`. Checkpoints up to 120k exist locally but were not evaluated.
Walk clips score highest and `fallAndGetUp` clips lowest; per-clip values are in
`logs/roborigo_main_v4/ckpt_094000_eval.json`. The tracked first-run curve is
[`results/roborigo_success_curve.png`](results/roborigo_success_curve.png) (v1 only).

### G1 vs Roborigo

G1 is the 29-DoF reference. Below, both robots track the same LAFAN1 clip and reference; each panel
is auto-framed by robot height.

![G1 and Roborigo tracking the same LAFAN1 clip](results/g1_vs_roborigo.gif)

*Left: G1 (29 DoF, `ckpt_010000`). Right: Roborigo (21 DoF, `ckpt_012000`). Same clip
(`dance2_subject1`), solid robots only.*

## How it works

The simulator is used only for data collection. A differentiable world model then substitutes for
physics during policy optimization:

1. Collect transitions with the current policy, action noise, and return-based reset sampling. The
   analytic MDP heads label each transition with reward and termination.
2. Fit `f_omega(s, a, xi)` to predict frame-local state increments over `k`-step windows, using
   heading-invariant state features, actions, and the simulation context
   `xi` (friction, joint offsets, torso CoM offset).
3. Imagine `H = 32` steps from replay states, backpropagate through the analytic reward, and train
   the critic on GAE targets with a bootstrap.

The deterministic policy encodes the 10 future reference frames into a 32-D latent and decodes it
with a 10-frame observation history. Training uses 4096 envs, a 1000-step replay buffer per env,
UTD 0.4, 10 world-model batches of 2048 windows, and 4096 imagined rollouts per iteration.

## Robots

| | Roborigo | G1 |
|---|---|---|
| Degrees of freedom | 21 (12 legs, 1 torso, 8 arms) | 29 |
| Tracked bodies | 12 | 14 |
| Default root height | 0.3617 m | 0.76 m |
| Observation / state dim | 75 / 55 | 99 / 71 |
| Goal frame / action dim | 57 / 21 | 73 / 29 |
| Actuators | `roborigo-description/config/actuators.yaml` | BeyondMimic 10 Hz formula |
| CLI | `--robot roborigo` | `--robot g1` (default) |

Roborigo has mirrored leg limits and axes, 12 tracked bodies, and no wrist, head, or waist
pitch/roll joints. **The default robot is still `g1`; pass `--robot roborigo` for Roborigo
commands.** `SUPERMIMIC_ROBOT` can also select the robot.

## Layout

| Path | Contents |
|---|---|
| `supermimic/` | Training, world model, policy, MDP, simulator wrapper |
| `supermimic/robots/` | `RobotSpec` definitions for `g1` and `roborigo` |
| `tools/` | Setup, conversion, retargeting, tests, plotting, rendering, export |
| `baseline/` | Tracked Roborigo checkpoint, ONNX model, and metadata |
| `docs/` | Chinese reproduction, migration, and deployment notes |
| `docker/` | Kit-less runtime image and container launcher |
| `data/`, `logs/`, `IsaacLab/` | Generated locally; not tracked |
| `results/` | Tracked plots and the G1/Roborigo comparison GIF; videos are ignored |

## Setup

Requirements: Linux, an NVIDIA GPU (RTX 4090 tested; RTX PRO 6000 for the original G1 run), a CUDA
13-capable driver (580 tested), `git`, `uv`, `tmux`, `ffmpeg`, and about 20 GB of disk. Isaac Lab is
pinned to [`46d6cc3`](https://github.com/isaac-sim/IsaacLab/commit/46d6cc3d7b115906fad12efd372fbf69f4e3d3ed)
(VERSION 3.0.0) and used unmodified.

### Native / uv (tested)

Roborigo asset import and retargeting need two sibling checkouts that are not vendored here:

```bash
export ROBORIGO_DESCRIPTION=/path/to/roborigo-description
export RETARGET_REPO=/path/to/roborigo-retarget
tools/setup_local.sh
```

The script clones Isaac Lab, runs `uv sync --frozen --inexact --extra importers --extra test`,
downloads the G1 data, imports/converts both robots to MJCF/USD, and runs `tools/test_env.py` for
both. `SKIP_TEST=1` skips the smoke tests; `SKIP_DATA=1` skips the G1 download.

### Data

Neither Isaac Lab nor data is tracked. Each robot has 40 clips and 264,665 frames at 30 fps (about
2.45 h). A CSV has `7 + N` columns: root position, root quaternion `xyzw`, and `N` joint angles.

| Asset | Source | Destination | License |
|---|---|---|---|
| G1 LAFAN1 clips + description | HF `lvhaidong/LAFAN1_Retargeting_Dataset` | `data/lafan1_g1/`, `data/g1_description/` | CC BY-NC-ND 4.0; G1 BSD-3 |
| Roborigo description | `roborigo-description` sibling | `data/roborigo_description/` | Apache-2.0 |
| Roborigo clips | `roborigo-retarget` from the G1 clips | `data/lafan1_roborigo/` | Derived from LAFAN1; not redistributed |

```bash
tools/download_data.sh
tools/import_roborigo_assets.sh
PARALLEL=8 tools/retarget_lafan1_roborigo.sh
```

USD conversion is offline because the kit-less importers cannot run inside a live Isaac Lab
process; `tools/mjcf_to_usd.py` produces the `Physics=mujoco` variant once.

### Docker

```bash
tools/setup.sh
docker/run_container.sh 0 128g
```

`run_train.sh` detects the `supermimic` container and otherwise uses `.venv`. For Roborigo inside
Docker, make the description checkout available and set `PYTHON_BIN=python` for the asset scripts.
Do not use `ulimit -v`; cap memory with the container cgroup instead.

## Usage

```bash
# Verify
.venv/bin/python tools/test_env.py --num_envs 8
.venv/bin/python tools/test_env.py --robot roborigo --num_envs 8
.venv/bin/python -m pytest -q tools/test_motion_goal.py

# Train (tmux) and evaluate
./run_train.sh roborigo_v4 --robot roborigo
.venv/bin/python supermimic/evaluate.py --run_dir logs/roborigo_v4 --robot roborigo --watch

# Evaluate one checkpoint and record trajectories
.venv/bin/python supermimic/evaluate.py --run_dir logs/roborigo_main_v4 --robot roborigo \
  --ckpt logs/roborigo_main_v4/ckpt_094000.pt --record results/roborigo_traj_094000.npz

# Plot and render
.venv/bin/python tools/plot.py logs/roborigo_main --out results/roborigo_success_curve_v1.png
.venv/bin/python tools/render.py results/roborigo_traj_094000.npz results/roborigo_094000.mp4 \
  --robot roborigo --clips walk1_subject1 dance2_subject1 --seconds 10
```

Training writes checkpoints every 2000 iterations to `logs/<run>/`; the first iterations are slow
while `torch.compile` builds kernels. The evaluator scores every clip and appends to `eval.csv`.
Rendering uses MuJoCo EGL and `ffmpeg` and excludes collision proxies.

## Baseline and export

`baseline/baseline.pt` is a copy of `ckpt_094000.pt`; `baseline.onnx` is its policy export, and the
JSON manifest records the contract, checkpoint args, SHA-256, and parity result. Both large files
use Git LFS (`git lfs pull`).

| Tensor | Shape | Meaning |
|---|---|---|
| `obs_hist` | `[1, 10, 75]` float32 | 10-frame proprioceptive history |
| `goal` | `[1, 570]` float32 | 10 future reference frames, 57 values each |
| `actions` | `[1, 21]` float32 | normalized joint actions at 50 Hz |

The 75-D observation is `q - q_default - joint_offset` (21), `qd` (21), body angular velocity (3),
projected gravity (3), previous action (21), and reference-root relative orientation 6D (6). The
57-D goal is root position delta (3), root orientation 6D (6), root local linear/angular velocity
(3+3), joint positions (21), and joint velocities ×0.1 (21). At deployment the joint target is
`default_joint_pos + action_scale * action`; the joint-offset term is zero without randomization.

```bash
.venv/bin/python tools/export_policy_onnx.py --checkpoint baseline/baseline.pt \
  --output baseline/baseline.onnx

.venv/bin/python tools/export_reference_bin.py --motion-dir data/lafan1_roborigo \
  --clip walk1_subject1 run1_subject2 --output artifacts/references
```

The ONNX export is Roborigo-only and checks parity (`7.39e-6` max error for the baseline). The
reference binary is 50 Hz, starts with `SMXGREF1`, and stores 55 float32 values per frame (root
position/quaternion/velocities, 21 joint positions, 21 joint velocities) plus a JSON manifest. The
board-side controller is not included; see
[`docs/supermimic-deployment-design.md`](docs/supermimic-deployment-design.md).

## Implementation and validation

| Area | File |
|---|---|
| Robot specs and selection | `supermimic/robots/` |
| Simulator wrapper, randomization, reset sampling | `supermimic/env.py` |
| Motion library and differentiable FK | `supermimic/motion.py`, `kinematics.py` |
| Observation, reward, termination | `supermimic/mdp.py` |
| World model, policy, critic | `supermimic/networks.py` |
| Training loop / evaluation / export | `train.py`, `evaluate.py`, `tools/export_*.py` |

Checks from the migration: state round-trip 0, FK-vs-sim error 5.99e-7 m (G1) / 1.80e-7 m (Roborigo),
`tools/test_motion_goal.py` 3 passed, and ONNX/PyTorch parity 7.39e-6. G1 FK and reward values are
unchanged from before the robot-parameterization work.

## Limitations

- **Roborigo is 0.0023 below 0.82.** The best checkpoint has 0/40 terminations but the return
  plateaus around 0.81-0.82.
- Retargeting is human -> G1 -> Roborigo. For `dance1_subject2`, the measured position residual is
  1.7-4.3 cm, contact foot height is +0.9 cm, hip orientation error is about 15 degrees, and 38% of
  frames exceed the arm reach.
- Roborigo has no wrists/head/waist pitch-roll, 4-DoF arms, and 25 N m knees at about 9.55 kg (G1:
  139 N m, 33.3 kg). Its reward scales (0.15 m, 0.7 m/s, 0.15 m) are initial, untuned values.
- Self-collisions are disabled; asset import is offline; MLP matmuls use bf16. The repository
  trains and exports, but does not include a real-time board controller.

## License

Code is MIT (see [`LICENSE`](LICENSE)). Isaac Lab is BSD-3-Clause; Newton and MuJoCo-Warp are
Apache-2.0. LAFAN1 is CC BY-NC-ND 4.0; the G1 description is BSD-3-Clause; the Roborigo description
is Apache-2.0. Motion data, retargeted CSVs, full videos, and trajectories are not redistributed.
The tracked comparison GIF is illustrative and not covered by MIT.

Method: Q. Liao, Y. Shao, J. Long, K. Zakka, R. Horowitz, P. Abbeel, K. Sreenath, *SuperMimic:
Scaling Humanoid Whole-Body Control with One Differentiable World Model*, CoRL 2026,
[arXiv:2610.28480](https://arxiv.org/abs/2610.28480). Cite the paper if you use this code.
