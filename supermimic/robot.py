# Copyright (c) 2026-2027 zh
"""当前机器人的 ArticulationCfg 与兼容导出。

机器人参数（关节名、跟踪刚体、执行器数值、初始姿态、资产路径）由
:mod:`supermimic.robots` 提供；本模块只负责把它们组装成 Isaac Lab 的配置对象。
"""

from __future__ import annotations

import isaaclab.sim as sim_utils
from isaaclab.actuators import ImplicitActuatorCfg
from isaaclab.assets import ArticulationCfg

from .robots import ROBOT, RobotSpec

ROBOT_JOINT_NAMES = list(ROBOT.joint_names)
ROBOT_TRACKED_BODIES = list(ROBOT.tracked_bodies)


def action_scale(joint_name: str) -> float:
    return ROBOT.action_scale(joint_name)


def default_joint_pos_list() -> list[float]:
    return ROBOT.default_positions()


def _actuators(spec: RobotSpec) -> dict[str, ImplicitActuatorCfg]:
    acts = {}
    for name in spec.joint_names:
        m = spec.motor(name)
        acts[name.replace("_joint", "")] = ImplicitActuatorCfg(
            joint_names_expr=[name],
            effort_limit_sim=m.effort,
            velocity_limit_sim=m.velocity,
            stiffness=m.stiffness,
            damping=m.damping,
            armature=m.armature,
        )
    return acts


def build_cfg(spec: RobotSpec) -> ArticulationCfg:
    """把机器人描述组装为 Isaac Lab 的 ArticulationCfg。"""
    return ArticulationCfg(
        spawn=sim_utils.UsdFileCfg(
            usd_path=spec.usd_path,
            variants={"Physics": "mujoco"},
            activate_contact_sensors=False,
            rigid_props=sim_utils.RigidBodyPropertiesCfg(disable_gravity=False, linear_damping=0.0, angular_damping=0.0),
            articulation_props=sim_utils.ArticulationRootPropertiesCfg(enabled_self_collisions=False),
        ),
        init_state=ArticulationCfg.InitialStateCfg(
            pos=(0.0, 0.0, spec.default_root_height),
            joint_pos={name: float(spec.default_joint_pos.get(name, 0.0)) for name in spec.joint_names},
            joint_vel={".*": 0.0},
        ),
        soft_joint_pos_limit_factor=0.9,
        actuators=_actuators(spec),
    )


ROBOT_CFG = build_cfg(ROBOT)

# 兼容旧名（G1 专用调用点）
G1_CFG = ROBOT_CFG
G1_JOINT_NAMES = ROBOT_JOINT_NAMES
TRACKED_BODIES = ROBOT_TRACKED_BODIES
