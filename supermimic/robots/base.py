# Copyright (c) 2026-2027 zh
"""机器人描述数据类，供 kinematics / mdp / env / 工具脚本共享。

本模块只保存纯数据与派生维度，不导入 Isaac Lab；ArticulationCfg 的构造放在
``supermimic.robot``，这样渲染与数据检查工具可以在不启动仿真的前提下读取机器人参数。
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")


@dataclass(frozen=True)
class MotorSpec:
    """单关节的驱动参数（SI 单位）。"""

    effort: float
    velocity: float
    stiffness: float
    damping: float
    armature: float
    action_scale: float


@dataclass(frozen=True)
class RobotSpec:
    """一个机器人变体的完整描述。"""

    name: str
    joint_names: tuple[str, ...]
    tracked_bodies: tuple[str, ...]
    motors: dict[str, MotorSpec]
    default_joint_pos: dict[str, float]
    default_root_height: float
    root_body: str
    torso_body: str
    mjcf_path: str
    mesh_dir: str
    usd_path: str
    reward: dict[str, float] = field(default_factory=dict)

    # ---- 维度派生 ----
    @property
    def num_joints(self) -> int:
        return len(self.joint_names)

    @property
    def num_tracked(self) -> int:
        return len(self.tracked_bodies)

    @property
    def state_dim(self) -> int:
        return 13 + 2 * self.num_joints

    @property
    def obs_dim(self) -> int:
        return 3 * self.num_joints + 12

    @property
    def xi_dim(self) -> int:
        return self.num_joints + 4

    @property
    def inv_dim(self) -> int:
        return 2 * self.num_joints + 13

    @property
    def goal_frame_dim(self) -> int:
        return 2 * self.num_joints + 15

    @property
    def critic_extra(self) -> int:
        return self.num_joints + 3 * self.num_tracked + 3 + 6 + self.xi_dim

    # ---- 查询 ----
    def motor(self, joint_name: str) -> MotorSpec:
        return self.motors[joint_name]

    def action_scale(self, joint_name: str) -> float:
        return self.motors[joint_name].action_scale

    def default_positions(self) -> list[float]:
        return [float(self.default_joint_pos.get(n, 0.0)) for n in self.joint_names]
