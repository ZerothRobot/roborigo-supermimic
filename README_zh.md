# Roborigo-SuperMimic

**面向 21 自由度 Roborigo 人形机器人的 SuperMimic 非官方实现，并保留 29 自由度 Unitree G1 复现作为回归基线。**

[English](README.md) | 简体中文

本仓库在 Isaac Lab 3 的 kit-less 模式（不启用 Isaac Sim / Kit / PhysX）下复现
*SuperMimic: Scaling Humanoid Whole-Body Control with One Differentiable World Model*
（Liao 等，CoRL 2026，[arXiv:2610.28480](https://arxiv.org/abs/2610.28480)），
物理后端为 Newton + MuJoCo-Warp。复现时官方尚未公开代码，实现依据论文完成。项目从
Chong Zhang 的 G1 复现出发，本分支新增机器人参数化训练栈与 Roborigo 本体。

> **状态。** 研究代码，与论文作者无隶属关系。Roborigo 基线在单张 RTX 4090 上训练 94k 次迭代、
> 约 10.1 GPU 小时后达到 **归一化回报 0.8177、0/40 片段提前终止**，但仍比 0.82 的目标低
> **0.0023**。G1 参考路径在 10k 次迭代、1.32 h 后达到 **0.8272、0/40**。基线检查点与 ONNX
> 导出见 [`baseline/`](baseline/)。

## 结果

目标实验为论文 Fig. 4a 的受控 LAFAN1 对比：40 段重定向动作（约 2.45 h）、单卡训练。
成功判据为**归一化回报 ≥ 0.82 且 0/40 片段提前终止**。评估时每段从首帧完整播放一次，
摩擦系数 1.0，不做域随机化、不注入噪声，策略为确定性策略。

### Roborigo

四段连续训练（`roborigo_main` → `_v2` → `_v3` → `_v4`），训练时长累计。

| 运行 | 迭代 | 训练时长（h） | 归一化回报 | 提前终止 |
|---|---:|---:|---:|---:|
| v1 | 2,000 | 0.22 | 0.4359 | 20/40 |
| v1 | 12,000 | 1.43 | 0.7690 | 1/40 |
| v3 | 52,000 | 5.68 | 0.8079 | 0/40 |
| v4 | 82,000 | 8.85 | 0.8172 | 0/40 |
| **v4** | **94,000** | **10.12** | **0.8177** | **0/40** |
| v4 | 100,000 | 10.75 | 0.8149 | 1/40 |

曲线在 0.81–0.82 附近进入平台，在已评估范围内没有越过 0.82。最佳检查点为
`roborigo_main_v4/ckpt_094000.pt`；本地还有最多到 120k 的检查点，但未评估。walk 类片段得分
最高，`fallAndGetUp` 类最低，逐片段数值见 `logs/roborigo_main_v4/ckpt_094000_eval.json`。
已入库的 v1 曲线是 [`results/roborigo_success_curve.png`](results/roborigo_success_curve.png)。

### G1 与 Roborigo 对比

G1 为 29 自由度参考基线。下图让两个机器人跟踪同一段 LAFAN1 动作与参考，各自按身高自动取景。

![G1 与 Roborigo 跟踪同一段 LAFAN1 动作](results/g1_vs_roborigo.gif)

*左：G1（29 DoF，`ckpt_010000`）；右：Roborigo（21 DoF，`ckpt_012000`）。
同一片段（`dance2_subject1`），仅绘制实体机器人。*

## 方法

仿真器只用于采集数据，策略优化阶段由可微世界模型代替物理：

1. 用当前策略采集转移，加入动作噪声并按回报分箱 reset；解析 MDP 头生成奖励与终止标签。
2. 在 `k` 步窗口上拟合 `f_omega(s, a, xi)`，预测帧局部状态增量；输入为航向无关状态特征、
   动作与仿真上下文 `xi`（摩擦、关节零偏、躯干质心偏移）。
3. 从回放状态想象 `H = 32` 步，通过解析奖励反传，并用 bootstrap 在 GAE 目标上训练 critic。

确定性策略把未来 10 帧参考编码为 32 维隐变量，再结合 10 帧观测历史解码为动作。训练使用
4096 个环境、每环境 1000 步回放、UTD 0.4、每轮 10 个 2048 窗口的世界模型 batch，以及
4096 条想象 rollout。

## 机器人

| | Roborigo | G1 |
|---|---|---|
| 自由度 | 21（12 腿 + 1 躯干 + 8 臂） | 29 |
| 跟踪刚体 | 12 | 14 |
| 默认根高度 | 0.3617 m | 0.76 m |
| 观测 / 状态维度 | 75 / 55 | 99 / 71 |
| 单帧目标 / 动作维度 | 57 / 21 | 73 / 29 |
| 执行器 | `roborigo-description/config/actuators.yaml` | BeyondMimic 10 Hz 公式 |
| 命令行 | `--robot roborigo` | `--robot g1`（默认） |

Roborigo 左右腿限位与转轴互为镜像，共 12 个跟踪刚体，无腕、无头、无腰 pitch/roll 自由度。
**默认机器人仍是 `g1`；Roborigo 命令必须显式传 `--robot roborigo`。** 也可用
`SUPERMIMIC_ROBOT` 选择。

## 目录

| 路径 | 内容 |
|---|---|
| `supermimic/` | 训练、世界模型、策略、MDP、仿真包装 |
| `supermimic/robots/` | `g1` 与 `roborigo` 的 `RobotSpec` |
| `tools/` | 安装、转换、重定向、测试、绘图、渲染、导出 |
| `baseline/` | 入库的 Roborigo 检查点、ONNX 与元数据 |
| `docs/` | 中文复现、迁移与部署说明 |
| `docker/` | kit-less 镜像与容器启动脚本 |
| `data/`、`logs/`、`IsaacLab/` | 本地生成，不入库 |
| `results/` | 已跟踪的曲线与 G1/Roborigo 对比 GIF；视频不入库 |

## 安装

依赖：Linux、NVIDIA GPU（测试为 RTX 4090；原始 G1 运行为 RTX PRO 6000）、支持 CUDA 13 的
驱动（测试为 580）、`git`、`uv`、`tmux`、`ffmpeg`，约 20 GB 磁盘。Isaac Lab 固定为
[`46d6cc3`](https://github.com/isaac-sim/IsaacLab/commit/46d6cc3d7b115906fad12efd372fbf69f4e3d3ed)
（VERSION 3.0.0），不做修改。

### 本机 / uv（已验证）

Roborigo 资产导入与重定向依赖两个未随仓库分发的同级仓库：

```bash
export ROBORIGO_DESCRIPTION=/path/to/roborigo-description
export RETARGET_REPO=/path/to/roborigo-retarget
tools/setup_local.sh
```

脚本会克隆 Isaac Lab，执行 `uv sync --frozen --inexact --extra importers --extra test`，下载
G1 数据，导入并转换两个机器人为 MJCF/USD，并分别运行 G1、Roborigo 的 `tools/test_env.py`。
`SKIP_TEST=1` 跳过冒烟测试，`SKIP_DATA=1` 跳过 G1 数据下载。

### 数据

Isaac Lab 与数据均不入库。每个机器人 40 段、264,665 帧 @30 fps（约 2.45 h）。每段 CSV 为
`7 + N` 列：根位置、根四元数 `xyzw`、`N` 个关节角。

| 资产 | 来源 | 目标 | 许可 |
|---|---|---|---|
| G1 LAFAN1 动作 + 描述 | HF `lvhaidong/LAFAN1_Retargeting_Dataset` | `data/lafan1_g1/`、`data/g1_description/` | CC BY-NC-ND 4.0；G1 BSD-3 |
| Roborigo 描述 | 同级 `roborigo-description` | `data/roborigo_description/` | Apache-2.0 |
| Roborigo 动作 | `roborigo-retarget` 从 G1 动作生成 | `data/lafan1_roborigo/` | 派生自 LAFAN1，不再分发 |

```bash
tools/download_data.sh
tools/import_roborigo_assets.sh
PARALLEL=8 tools/retarget_lafan1_roborigo.sh
```

USD 转换离线完成，因为 kit-less 导入器无法在运行中的 Isaac Lab 进程内使用；
`tools/mjcf_to_usd.py` 一次性生成 `Physics=mujoco` 变体。

### Docker

```bash
tools/setup.sh
docker/run_container.sh 0 128g
```

`run_train.sh` 检测到 `supermimic` 容器时自动使用容器，否则使用 `.venv`。容器内处理 Roborigo
需要让容器访问描述仓库，并为资产脚本设置 `PYTHON_BIN=python`。不要使用 `ulimit -v`，
应通过容器 cgroup 限制内存。

## 使用

```bash
# 校验
.venv/bin/python tools/test_env.py --num_envs 8
.venv/bin/python tools/test_env.py --robot roborigo --num_envs 8
.venv/bin/python -m pytest -q tools/test_motion_goal.py

# 训练（tmux）与评估
./run_train.sh roborigo_v4 --robot roborigo
.venv/bin/python supermimic/evaluate.py --run_dir logs/roborigo_v4 --robot roborigo --watch

# 评估单个检查点并记录轨迹
.venv/bin/python supermimic/evaluate.py --run_dir logs/roborigo_main_v4 --robot roborigo \
  --ckpt logs/roborigo_main_v4/ckpt_094000.pt --record results/roborigo_traj_094000.npz

# 绘图与渲染
.venv/bin/python tools/plot.py logs/roborigo_main --out results/roborigo_success_curve_v1.png
.venv/bin/python tools/render.py results/roborigo_traj_094000.npz results/roborigo_094000.mp4 \
  --robot roborigo --clips walk1_subject1 dance2_subject1 --seconds 10
```

训练每 2000 次迭代写检查点到 `logs/<run>/`；前几次迭代因 `torch.compile` 编译较慢。
评估器对每段动作打分并追加到 `eval.csv`。渲染使用 MuJoCo EGL 与 `ffmpeg`，并剔除碰撞代理几何。

## 基线与导出

`baseline/baseline.pt` 是 `ckpt_094000.pt` 的副本；`baseline.onnx` 是其策略导出，JSON manifest
记录契约、检查点参数、SHA-256 与一致性结果。两个大文件使用 Git LFS（`git lfs pull`）。

| 张量 | 形状 | 含义 |
|---|---|---|
| `obs_hist` | `[1, 10, 75]` float32 | 10 帧本体观测历史 |
| `goal` | `[1, 570]` float32 | 未来 10 帧参考，每帧 57 维 |
| `actions` | `[1, 21]` float32 | 50 Hz 归一化关节动作 |

75 维观测为 `q - q_default - joint_offset`（21）、`qd`（21）、机体角速度（3）、投影重力（3）、
上一步动作（21）、参考根相对姿态 6D（6）。57 维目标为根位置差（3）、根姿态 6D（6）、根局部
线/角速度（3+3）、关节位置（21）、关节速度 ×0.1（21）。部署时关节目标为
`default_joint_pos + action_scale * action`；无随机化时关节零偏项为零。

```bash
.venv/bin/python tools/export_policy_onnx.py --checkpoint baseline/baseline.pt \
  --output baseline/baseline.onnx

.venv/bin/python tools/export_reference_bin.py --motion-dir data/lafan1_roborigo \
  --clip walk1_subject1 run1_subject2 --output artifacts/references
```

ONNX 导出目前只支持 Roborigo，并校验一致性（基线最大误差 `7.39e-6`）。参考二进制为 50 Hz，
以 `SMXGREF1` 开头，每帧 55 个 float32（根位置/四元数/速度、21 关节位置、21 关节速度），
并附带 JSON manifest。板端控制器不在本仓库；部署契约见
[`docs/supermimic-deployment-design.md`](docs/supermimic-deployment-design.md)。

## 实现与校验

| 模块 | 文件 |
|---|---|
| 机器人描述与选择 | `supermimic/robots/` |
| 仿真包装、随机化、reset 采样 | `supermimic/env.py` |
| 动作库与可微 FK | `supermimic/motion.py`、`kinematics.py` |
| 观测、奖励、终止 | `supermimic/mdp.py` |
| 世界模型、策略、critic | `supermimic/networks.py` |
| 训练 / 评估 / 导出 | `train.py`、`evaluate.py`、`tools/export_*.py` |

迁移校验：状态回灌误差 0，FK 与仿真误差 G1 `5.99e-7 m` / Roborigo `1.80e-7 m`，
`tools/test_motion_goal.py` 3 passed，ONNX/PyTorch 一致性 `7.39e-6`。G1 的 FK 与奖励数值与
机器人参数化之前一致。

## 已知限制

- **Roborigo 距 0.82 还差 0.0023。** 最佳检查点 0/40 提前终止，但回报在 0.81–0.82 平台。
- 重定向为“人体 → G1 → Roborigo”。`dance1_subject2` 的位置残差 1.7–4.3 cm、接触足高 +0.9 cm、
  髋姿态误差约 15°，38% 的帧超过手臂可达范围。
- Roborigo 无腕/头/腰 pitch-roll，手臂仅 4 自由度；膝峰值力矩 25 N·m、整机约 9.55 kg
  （G1 为 139 N·m、33.3 kg）。奖励尺度（0.15 m、0.7 m/s、0.15 m）是未调优初值。
- 仿真禁用自碰撞；资产转换离线；MLP 矩阵乘使用 bf16。仓库负责训练与导出，不包含实时板端控制器。

## 许可

代码为 MIT（见 [`LICENSE`](LICENSE)）。Isaac Lab 为 BSD-3-Clause；Newton 与 MuJoCo-Warp 为
Apache-2.0。LAFAN1 为 CC BY-NC-ND 4.0；G1 描述为 BSD-3-Clause；Roborigo 描述为 Apache-2.0。
动作数据、重定向 CSV、完整视频与轨迹不随本仓库分发；已跟踪的对比 GIF 仅用于说明，不受 MIT 覆盖。

方法：Q. Liao、Y. Shao、J. Long、K. Zakka、R. Horowitz、P. Abbeel、K. Sreenath，*SuperMimic:
Scaling Humanoid Whole-Body Control with One Differentiable World Model*，CoRL 2026，
[arXiv:2610.28480](https://arxiv.org/abs/2610.28480)。使用本代码请引用论文。
