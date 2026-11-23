# RoboRigo 资产迁移与机器人参数化设计

## 1. 目标

把 `roborigo-description/assets/roborigo` 的权威描述接入 `roborigo-supermimic`，使同一套
SuperMimic 实现（世界模型 + BPTT 策略）可以在 RoboRigo（21 自由度）与 G1（29 自由度）上运行。
G1 路径保持逐位不变，作为复现基线。

## 2. 资产来源与落位

| 源 | 目标 | 说明 |
|---|---|---|
| `roborigo-description/assets/roborigo/mjcf/roborigo.xml` | `data/roborigo_description/mjcf/roborigo.xml` | 与 `../meshes` 的相对路径保持一致 |
| `roborigo-description/assets/roborigo/meshes/*.STL` | `data/roborigo_description/meshes/` | 22 个连杆网格 |
| `roborigo-description/assets/roborigo/urdf/roborigo.urdf` | `data/roborigo_description/roborigo.urdf` | 仅作来源记录与 URDF 对照 |
| 由 MJCF 离线转换 | `data/roborigo_usd/roborigo/roborigo.usda` | 与 G1 相同：`Physics=mujoco` 变体 |

`data/` 已在 `.gitignore` 中，资产不入库，由脚本生成/复制。

## 3. 机器人描述抽象

新增 `supermimic/robots/` 包：

| 文件 | 职责 |
|---|---|
| `base.py` | `RobotSpec` 数据类：关节名、跟踪刚体、执行器参数、初始姿态、MJCF/USD 路径、维度派生属性 |
| `g1.py` | G1 29 自由度配置（数值与迁移前完全一致） |
| `roborigo.py` | RoboRigo 21 自由度配置，数值取自 `roborigo-description/config/actuators.yaml` 与资产 manifest |
| `__init__.py` | `get_robot(name)` 与按环境变量选择当前机器人 |

`supermimic/robot.py` 成为兼容门面：导出当前 `ROBOT`、`ROBOT_CFG`、`ROBOT_JOINT_NAMES`、
`ROBOT_TRACKED_BODIES`，并保留 G1 旧名，避免改动调用方语义。

机器人选择：命令行 `--robot {g1,roborigo}`，在导入 `supermimic.*` 之前写入
`SUPERMIMIC_ROBOT` 环境变量；未指定时默认 `g1`。这样 `mdp`/`networks` 在导入期计算维度。

## 4. 维度公式（N = 关节数，M = 跟踪刚体数）

| 常量 | 公式 | G1 (N=29,M=14) | RoboRigo (N=21,M=12) |
|---|---|---|---|
| `STATE_DIM` | 13 + 2N | 71 | 55 |
| `OBS_DIM` | 3N + 12 | 99 | 75 |
| `XI_DIM` | N + 4 | 33 | 25 |
| `INV_DIM` | 2N + 13 | 71 | 55 |
| `GOAL_FRAME_DIM` | 2N + 15 | 73 | 57 |
| `CRITIC_EXTRA` | N + 3M + 3 + 6 + XI_DIM | 118 | 100 |

`STATE_DIM` 的原值是 71，等于 3 + 4 + 3 + 3 + 2N（位置、四元数、线速度、角速度、关节角、关节速度），本次改为派生值。

## 5. 代码改动边界

| 文件 | 改动 |
|---|---|
| `supermimic/kinematics.py` | `G1Kinematics` 改名 `RobotKinematics`（保留别名），MJCF、关节名、跟踪刚体、关节限位来自 `ROBOT` |
| `supermimic/mdp.py` | 维度常量派生；`RewardCfg` 由机器人配置给出；观测/奖励保持公式不变 |
| `supermimic/networks.py`、`buffer.py` | 使用派生维度 |
| `supermimic/env.py` | 场景 robot 配置、动作缩放、仿真上下文 ξ、躯干刚体、关节数均来自 `ROBOT` |
| `supermimic/motion.py` | CSV 列数为 7 + N，读取时校验 |
| `supermimic/train.py`、`evaluate.py` | 新增 `--robot`，默认动作库目录按机器人选择 |
| `tools/mjcf_to_usd.py` | 新增 `--robot`，按 `RobotSpec` 路径转换 |
| `tools/render.py` | MJCF 路径、qpos 分段偏移按 N 派生 |
| `tools/test_env.py` | 新增 `--robot`，断言改用 `ROBOT` |
| `run_train.sh` | 无 docker 时走本机 venv/tmux 路径 |
| `tools/setup_local.sh` | 新增：uv 建 venv、安装 Isaac Lab kit-less 依赖、构建资产 |

## 6. 数据路径

- G1：`data/lafan1_g1/*.csv`（HF `lvhaidong/LAFAN1_Retargeting_Dataset`，29 关节）。
- RoboRigo：`data/lafan1_roborigo/*.csv`，由 `tools/retarget_lafan1_roborigo.sh` 调用
  `roborigo-retarget` 从同一批 LAFAN1 G1 动作重定向，格式为 3 根位置 + 4 四元数 xyzw + 21 关节角，
  列顺序与 RoboRigo MJCF 铰链顺序一致。

## 7. RoboRigo 特有取舍

1. 跟踪刚体取 `roborigo-rl-isaaclab` 已使用的 12 个：`base_link`、左右 `thigh_roll`、`knee`、
   `ankle_roll`、`torso_link`、左右 `arm_roll`、`elbow_pitch`。
2. 执行器取 `roborigo-description/config/actuators.yaml` 的刚度/阻尼/力矩/速度/armature/action_scale，
   不再使用 BeyondMimic 的 10 Hz 公式（RoboRigo 已有辨识值）。
3. 初始姿态取资产 manifest：基座高 0.3617 m，膝 ±0.3 rad、踝 ∓0.2 rad。
4. 奖励尺度按身高比例收紧：位置类标准差 0.3→0.15 m，线速度 1.0→0.7 m/s，
   终止高度 0.25→0.15 m；姿态与角速度阈值不变。该组参数为初值，不声称已调优。
5. 机器人没有头/腕自由度，重定向侧已在 `roborigo-retarget/config/robot/roborigo.yaml` 处理；
   SuperMimic 侧只使用 21 个驱动关节。

## 8. 验收

1. `tools/test_env.py --robot roborigo`：状态回灌误差 ~0，FK 与仿真位置误差 < 1e-4 m。
2. `python -m supermimic.train --robot roborigo --num_envs 512 --iterations 510` 跑通
   collect → 世界模型 → BPTT 策略更新。
3. `tools/render.py --robot roborigo` 能渲染评估轨迹（实机与参考 ghost）。
4. G1 侧回归：`tools/test_env.py` 结果与迁移前一致（FK 位置误差 < 1e-6 m）。
