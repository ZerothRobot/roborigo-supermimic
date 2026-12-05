# Copyright (c) 2026-2027 zh
"""Roborigo（21 自由度）描述。

数值来源：
- 关节名、顺序、限位、初始姿态：``roborigo-description/assets/roborigo``（资产 manifest）；
- 执行器刚度、阻尼、力矩、速度、armature、action_scale：``roborigo-description/config/actuators.yaml``；
- 跟踪刚体：``roborigo-rl-isaaclab`` 的 ``ROBORIGO_BODY_NAMES``（与重定向配置一致）。
"""

from __future__ import annotations

import os

from .base import DATA_DIR, MotorSpec, RobotSpec

JOINT_NAMES = (
    "left_thigh_pitch_joint", "left_thigh_roll_joint", "left_thigh_yaw_joint",
    "left_knee_joint", "left_ankle_pitch_joint", "left_ankle_roll_joint",
    "right_thigh_pitch_joint", "right_thigh_roll_joint", "right_thigh_yaw_joint",
    "right_knee_joint", "right_ankle_pitch_joint", "right_ankle_roll_joint",
    "torso_joint",
    "left_arm_pitch_joint", "left_arm_roll_joint", "left_arm_yaw_joint", "left_elbow_pitch_joint",
    "right_arm_pitch_joint", "right_arm_roll_joint", "right_arm_yaw_joint", "right_elbow_pitch_joint",
)  # fmt: skip

TRACKED_BODIES = (
    "base_link",
    "left_thigh_roll_link", "left_knee_link", "left_ankle_roll_link",
    "right_thigh_roll_link", "right_knee_link", "right_ankle_roll_link",
    "torso_link",
    "left_arm_roll_link", "left_elbow_pitch_link",
    "right_arm_roll_link", "right_elbow_pitch_link",
)  # fmt: skip

VELOCITY_LIMIT = 12.5663706144  # 120 rpm 输出轴额定转速

# 关节名 -> (effort, stiffness, damping, armature, action_scale)
_GROUPS = {
    "leg": (25.0, 100.0, 3.0, 0.02649, 0.125),
    "lateral": (10.0, 80.0, 2.5, 0.0067367, 0.0625),
    "ankle": (10.0, 40.0, 1.5, 0.0067367, 0.25),
    "arm": (10.0, 30.0, 1.2, 0.0067367, 0.0833333),
}
_GROUP_OF = {
    "thigh_pitch_joint": "leg",
    "knee_joint": "leg",
    "thigh_roll_joint": "lateral",
    "thigh_yaw_joint": "lateral",
    "torso_joint": "lateral",
    "ankle_pitch_joint": "ankle",
    "ankle_roll_joint": "ankle",
    "arm_pitch_joint": "arm",
    "arm_roll_joint": "arm",
    "arm_yaw_joint": "arm",
    "elbow_pitch_joint": "arm",
}

DEFAULT_JOINT_POS = {
    "left_thigh_pitch_joint": -0.1,
    "right_thigh_pitch_joint": 0.1,
    "left_knee_joint": 0.3,
    "right_knee_joint": -0.3,
    "left_ankle_pitch_joint": -0.2,
    "right_ankle_pitch_joint": 0.2,
    "left_arm_pitch_joint": -0.15,
    "right_arm_pitch_joint": 0.15,
    "left_arm_roll_joint": 0.05,
    "right_arm_roll_joint": -0.05,
    "left_elbow_pitch_joint": 0.6,
    "right_elbow_pitch_joint": -0.6,
}


def _key(joint_name: str) -> str:
    for side in ("left_", "right_"):
        if joint_name.startswith(side):
            return joint_name[len(side) :]
    return joint_name


def _motor(joint_name: str) -> MotorSpec:
    effort, stiffness, damping, armature, action_scale = _GROUPS[_GROUP_OF[_key(joint_name)]]
    return MotorSpec(
        effort=effort,
        velocity=VELOCITY_LIMIT,
        stiffness=stiffness,
        damping=damping,
        armature=armature,
        action_scale=action_scale,
    )


SPEC = RobotSpec(
    name="roborigo",
    joint_names=JOINT_NAMES,
    tracked_bodies=TRACKED_BODIES,
    motors={n: _motor(n) for n in JOINT_NAMES},
    default_joint_pos=DEFAULT_JOINT_POS,
    default_root_height=0.3617,
    root_body="base_link",
    torso_body="torso_link",
    mjcf_path=os.path.join(DATA_DIR, "roborigo_description", "mjcf", "roborigo.xml"),
    mesh_dir=os.path.join(DATA_DIR, "roborigo_description", "meshes"),
    usd_path=os.path.join(DATA_DIR, "roborigo_usd", "roborigo", "roborigo.usda"),
    # 奖励尺度按身高比例（0.368 / 0.793）收紧；姿态与角速度阈值沿用论文取值。
    reward={
        "body_pos_std": 0.15,
        "body_ori_std": 0.4,
        "body_linvel_std": 0.7,
        "body_angvel_std": 3.14,
        "root_pos_std": 0.15,
        "root_ori_std": 0.4,
        "w_action_rate": -0.1,
        "w_joint_limit": -2.0,
        "soft_limit_factor": 0.9,
        "term_height": 0.15,
        "term_tilt": 0.8,
    },
)
