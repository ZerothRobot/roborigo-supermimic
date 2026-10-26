# Copyright (c) 2026-2027 zh
"""Unitree G1（29 自由度）描述，数值与迁移前 ``supermimic/robot.py`` 完全一致。"""

from __future__ import annotations

import math
import os

from .base import DATA_DIR, MotorSpec, RobotSpec

ARMATURE_5020 = 0.003609725
ARMATURE_7520_14 = 0.010177520
ARMATURE_7520_22 = 0.025101925
ARMATURE_4010 = 0.00425

NATURAL_FREQ = 10.0 * 2.0 * math.pi  # 10 Hz
DAMPING_RATIO = 2.0

JOINT_NAMES = (
    "left_hip_pitch_joint", "left_hip_roll_joint", "left_hip_yaw_joint", "left_knee_joint",
    "left_ankle_pitch_joint", "left_ankle_roll_joint",
    "right_hip_pitch_joint", "right_hip_roll_joint", "right_hip_yaw_joint", "right_knee_joint",
    "right_ankle_pitch_joint", "right_ankle_roll_joint",
    "waist_yaw_joint", "waist_roll_joint", "waist_pitch_joint",
    "left_shoulder_pitch_joint", "left_shoulder_roll_joint", "left_shoulder_yaw_joint", "left_elbow_joint",
    "left_wrist_roll_joint", "left_wrist_pitch_joint", "left_wrist_yaw_joint",
    "right_shoulder_pitch_joint", "right_shoulder_roll_joint", "right_shoulder_yaw_joint", "right_elbow_joint",
    "right_wrist_roll_joint", "right_wrist_pitch_joint", "right_wrist_yaw_joint",
)  # fmt: skip

TRACKED_BODIES = (
    "pelvis", "left_hip_roll_link", "left_knee_link", "left_ankle_roll_link",
    "right_hip_roll_link", "right_knee_link", "right_ankle_roll_link", "torso_link",
    "left_shoulder_roll_link", "left_elbow_link", "left_wrist_yaw_link",
    "right_shoulder_roll_link", "right_elbow_link", "right_wrist_yaw_link",
)  # fmt: skip

# 关节名去掉左右与 _joint 后缀后的电机键 -> (effort, velocity, armature)
_MOTORS = {
    "hip_pitch": (88.0, 32.0, ARMATURE_7520_14),
    "hip_roll": (139.0, 20.0, ARMATURE_7520_22),
    "hip_yaw": (88.0, 32.0, ARMATURE_7520_14),
    "knee": (139.0, 20.0, ARMATURE_7520_22),
    "ankle_pitch": (50.0, 37.0, 2.0 * ARMATURE_5020),
    "ankle_roll": (50.0, 37.0, 2.0 * ARMATURE_5020),
    "waist_yaw": (88.0, 32.0, ARMATURE_7520_14),
    "waist_roll": (50.0, 37.0, 2.0 * ARMATURE_5020),
    "waist_pitch": (50.0, 37.0, 2.0 * ARMATURE_5020),
    "shoulder_pitch": (25.0, 37.0, ARMATURE_5020),
    "shoulder_roll": (25.0, 37.0, ARMATURE_5020),
    "shoulder_yaw": (25.0, 37.0, ARMATURE_5020),
    "elbow": (25.0, 37.0, ARMATURE_5020),
    "wrist_roll": (25.0, 37.0, ARMATURE_5020),
    "wrist_pitch": (5.0, 22.0, ARMATURE_4010),
    "wrist_yaw": (5.0, 22.0, ARMATURE_4010),
}

DEFAULT_JOINT_POS = {
    "left_hip_pitch_joint": -0.312,
    "right_hip_pitch_joint": -0.312,
    "left_knee_joint": 0.669,
    "right_knee_joint": 0.669,
    "left_ankle_pitch_joint": -0.363,
    "right_ankle_pitch_joint": -0.363,
    "left_elbow_joint": 0.6,
    "right_elbow_joint": 0.6,
    "left_shoulder_roll_joint": 0.2,
    "right_shoulder_roll_joint": -0.2,
    "left_shoulder_pitch_joint": 0.2,
    "right_shoulder_pitch_joint": 0.2,
}


def _key(joint_name: str) -> str:
    return joint_name.replace("left_", "").replace("right_", "").replace("_joint", "")


def _motor(joint_name: str) -> MotorSpec:
    effort, velocity, armature = _MOTORS[_key(joint_name)]
    stiffness = armature * NATURAL_FREQ**2
    damping = 2.0 * DAMPING_RATIO * armature * NATURAL_FREQ
    return MotorSpec(
        effort=effort,
        velocity=velocity,
        stiffness=stiffness,
        damping=damping,
        armature=armature,
        action_scale=0.25 * effort / stiffness,
    )


SPEC = RobotSpec(
    name="g1",
    joint_names=JOINT_NAMES,
    tracked_bodies=TRACKED_BODIES,
    motors={n: _motor(n) for n in JOINT_NAMES},
    default_joint_pos=DEFAULT_JOINT_POS,
    default_root_height=0.76,
    root_body="pelvis",
    torso_body="torso_link",
    mjcf_path=os.path.join(DATA_DIR, "g1_description", "g1_29dof.xml"),
    mesh_dir=os.path.join(DATA_DIR, "g1_description"),
    usd_path=os.path.join(DATA_DIR, "g1_usd", "g1_29dof", "g1_29dof.usda"),
    reward={
        "body_pos_std": 0.3,
        "body_ori_std": 0.4,
        "body_linvel_std": 1.0,
        "body_angvel_std": 3.14,
        "root_pos_std": 0.3,
        "root_ori_std": 0.4,
        "w_action_rate": -0.1,
        "w_joint_limit": -2.0,
        "soft_limit_factor": 0.9,
        "term_height": 0.25,
        "term_tilt": 0.8,
    },
)
