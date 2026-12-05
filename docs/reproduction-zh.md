# 本机复现与 Roborigo 迁移说明

## 1. 环境

复现主机未安装 Docker，因此不使用仓库原有的 kit-less 容器，而是在本机用 uv 建立
Python 3.12 虚拟环境，安装同一套 Isaac Lab 3 kit-less 依赖。仿真后端仍为
Newton + MuJoCo-Warp，不启用 Kit/PhysX。

| 项目 | 实际值 |
|---|---|
| GPU | NVIDIA GeForce RTX 4090（48 GB），驱动 580.178.04，CUDA 13.0 |
| CPU / 内存 | 30 线程 / 125 GB |
| 系统 | Ubuntu 22.04.5 LTS |
| Isaac Lab | `main` @ `46d6cc3`（VERSION 3.0.0），未修改 |
| Python | 3.12.15（uv 管理） |
| 关键依赖 | torch 2.11.0+cu130、warp-lang 1.17.0、mujoco 3.15.0、newton 1.8.0.dev0、isaaclab 41.0.0 |
| 虚拟环境 | `roborigo-supermimic/.venv`（不入库） |

系统包 `tmux`、`ffmpeg` 通过 apt 安装；EGL/GL/Vulkan 运行库沿用系统包。

### 安装

```bash
cd /home/zero/Zeroth-Roborigo/roborigo-supermimic
tools/setup_local.sh
```

脚本依次执行：

1. 克隆并检出 IsaacLab 固定提交；
2. `uv sync --frozen --inexact --extra importers --extra test`；
3. `tools/download_data.sh` 下载 LAFAN1 G1 数据与 G1 描述，并生成 MJCF/USD；
4. `tools/import_roborigo_assets.sh` 复制 Roborigo 描述并生成 USD；
5. `tools/test_env.py` 对 G1 与 Roborigo 各跑一次状态/FK 校验。

## 2. 数据

| 数据 | 路径 | 规模 |
|---|---|---|
| LAFAN1 → G1（29 关节） | `data/lafan1_g1/` | 40 段，264,705 帧 @30 fps（2.45 h） |
| LAFAN1 → Roborigo（21 关节） | `data/lafan1_roborigo/` | 40 段，264,705 帧 @30 fps（2.45 h） |

Roborigo 数据由 `roborigo-retarget` 从同一批 G1 动作重定向：

```bash
PARALLEL=8 tools/retarget_lafan1_roborigo.sh
```

每段先 `robot_replay.py --no-viewer` 提取关键点，再 `robot_retarget.py` 做 IK，
输出列格式为 `3 根位置 + 4 四元数 xyzw + 21 关节角`，关节顺序与 Roborigo MJCF 一致。
重定向配置为 `roborigo-retarget/config/robot/roborigo.yaml`。

## 3. G1 内部 demo 复现

```bash
./run_train.sh lafan1_main
tmux attach -t lafan1_main
```

评估 watcher 与训练并行：

```bash
.venv/bin/python supermimic/evaluate.py --run_dir logs/lafan1_main --watch
```

每 2000 次迭代保存检查点，评估全部 40 段动作（每段从首帧播放一次、摩擦 1.0、
无随机化与噪声、确定性策略）。成功判据沿用论文：归一化回报 ≥ 0.82 且 40/40 段不终止。

### 结果（RTX 4090 48 GB，4096 envs）

| 迭代 | 训练时长 | 归一化回报 | 终止段数 | 原 RTX PRO 6000 参考 |
|---|---|---|---|---|
| 2000 | 0.21 h | 0.5507 | 12/40 | 0.541, 12/40 |
| 4000 | 0.52 h | 0.7353 | 3/40 | 0.685, 4/40 |
| 6000 | 0.79 h | 0.7853 | 3/40 | 0.781, 1/40 |
| 8000 | 1.05 h | 0.7885 | 2/40 | 0.779, 2/40 |
| 10000 | 1.32 h | **0.8272** | **0/40** | 0.82 @ 1.2 h（12000）；40/40 @ 1.47 h（14000） |

两项判据在 it 10000 同时达成，训练于 it ~11150 手动停止。迁移后代码复评 ckpt_010000
得到 0.8275、0/40，与训练期评估一致。

产物：`results/success_curve_rtx4090.png`、`results/supermimic_rtx4090_g1.mp4`
（dance2_subject1、jumps1_subject1、fallAndGetUp1_subject4、sprint1_subject2 各 10 s）。

## 4. Roborigo 迁移

### 资产

`tools/import_roborigo_assets.sh` 把 `roborigo-description/assets/roborigo` 复制为：

```
data/roborigo_description/
├── mjcf/roborigo.xml
├── meshes/*.STL
└── roborigo.urdf
data/roborigo_usd/roborigo/roborigo.usda     # MJCF 离线转换，含 Physics=mujoco 变体
```

### 机器人参数

`supermimic/robots/roborigo.py` 的数值来源：

- 关节名、顺序、限位、初始姿态：资产 manifest；
- 刚度、阻尼、力矩、速度、armature、action_scale：`roborigo-description/config/actuators.yaml`；
- 跟踪刚体：`roborigo-rl-isaaclab` 的 `ROBORIGO_BODY_NAMES`（12 个）。

奖励尺度按身高比例收紧（位置 0.3→0.15 m、线速度 1.0→0.7 m/s、终止高度 0.25→0.15 m），
其余阈值与论文一致。该组参数为初值，未做系统调优。

### 训练与评估

```bash
./run_train.sh roborigo_main --robot roborigo
.venv/bin/python supermimic/evaluate.py --run_dir logs/roborigo_main --robot roborigo --watch
```

### 结果（RTX 4090 48 GB，4096 envs）

| 迭代 | 训练时长 | 归一化回报 | 终止段数 |
|---|---|---|---|
| 2000 | 0.22 h | 0.4359 | 20/40 |
| 4000 | 0.46 h | 0.5752 | 13/40 |
| 6000 | 0.72 h | 0.7047 | 3/40 |
| 8000 | 0.96 h | 0.7168 | 4/40 |
| 10000 | 1.19 h | 0.7287 | 4/40 |
| **12000** | **1.43 h** | **0.7690** | **1/40** |
| 14000 | 1.66 h | 0.7536 | 3/40 |
| 16000 | 1.90 h | 0.7622 | 3/40 |

训练在 it ~16450（1.97 h）停止，最优检查点为 ckpt_012000。迁移后代码复评该检查点得到
0.7680、1/40（唯一终止段为 dance1_subject1），与训练期评估的 0.7690 一致。

与 G1 的差距及已观察到的原因：

- 40 段均值 0.769，未达到论文的 0.82；曲线在 12000 次迭代后进入平台期（0.75–0.77）。
- 弱项集中在 fallAndGetUp 系列（0.58–0.69）与 dance1_subject1（0.617，唯一终止段）；
  walk/run 类多数在 0.8 以上。
- 参考动作经过「人体 → G1 → Roborigo」两段式重定向：`tool/motion_metrics.py` 对
  dance1_subject2 的统计为位置残差 1.7–4.3 cm、接触相足底均值 +0.9 cm、髋姿态残差约 15°，
  且 38% 的帧超过 Roborigo 手臂可达角（目标最大 95.5°，数据最大 143.8°）。
- 形态差异：Roborigo 21 个驱动关节，无腕、无头、无腰 pitch/roll，手臂仅 4 自由度；
  膝最大力矩 25 N·m / 9.27 kg，G1 为 139 N·m / 33.3 kg。
- 奖励尺度（0.15 m / 0.7 m·s⁻¹ / 0.15 m）为按身高比例给出的初值，未针对 Roborigo 调优。

以上归因中，重定向残差与形态差异有数据支撑；奖励尺度的影响未做消融，标记为未确认。

产物：`results/roborigo_success_curve.png`、`results/supermimic_rtx4090_roborigo.mp4`
（walk1_subject1、dance2_subject1、jumps1_subject1、fallAndGetUp1_subject1 各 10 s）。

### 渲染

```bash
.venv/bin/python supermimic/evaluate.py --run_dir logs/roborigo_main --robot roborigo \
  --ckpt logs/roborigo_main/ckpt_XXXXXX.pt --record traj.npz
.venv/bin/python tools/render.py traj.npz out.mp4 --robot roborigo --clips dance1_subject1 --seconds 10
```

`tools/render.py` 只绘制可视几何（MJCF 中 `contype="0"` 的 mesh），碰撞代理
（box / 凸包，Roborigo 的 `*_collision_*`）不会出现在渲染结果中；参考 ghost 同样只保留可视几何。

## 5. 校验

迁移过程中固定的回归检查：

| 检查 | G1 | Roborigo |
|---|---|---|
| `tools/test_env.py` 状态回灌最大误差 | 0 | 0 |
| FK 与仿真位置误差 | 5.99e-7 m | 1.80e-7 m |
| 参考刚体 vs FK 位置误差 | 6.01e-8 m | 6.66e-8 m |
| `tools/test_motion_goal.py` | 3 passed | 3 passed |
| 训练冒烟（collect + WM + BPTT） | 通过 | 通过 |
| 奖励开环回放（前 25 步归一化回报） | 0.6683 | 0.9273 |

G1 的 FK 误差与奖励数值与迁移前逐位一致。

## 6. 与仓库原有流程的差异

1. 不使用 Docker 镜像，改为本机 uv venv；转换与训练命令相同。
2. `run_train.sh` 在无 `supermimic` 容器时自动走本机 tmux 路径。
3. G1 与 Roborigo 使用独立的 `torch.compile`/Warp 缓存目录（`.cache/<robot>/`），
   避免不同关节数的编译图互相复用。
4. `data/` 与 `logs/` 仍不入库；Roborigo 资产由脚本从 `roborigo-description` 复制生成。
