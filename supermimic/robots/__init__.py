# Copyright (c) 2026-2027 zh
"""机器人注册表：按名称或环境变量 ``SUPERMIMIC_ROBOT`` 选择当前描述。"""

from __future__ import annotations

import os

from . import g1, roborigo
from .base import DATA_DIR, MotorSpec, RobotSpec

SPECS = {spec.name: spec for spec in (g1.SPEC, roborigo.SPEC)}
DEFAULT_ROBOT = "g1"


def get_robot(name: str | None = None) -> RobotSpec:
    """返回机器人描述；未指定时读取 ``SUPERMIMIC_ROBOT``，缺省为 G1。"""
    key = (name or os.environ.get("SUPERMIMIC_ROBOT") or DEFAULT_ROBOT).lower()
    if key not in SPECS:
        raise ValueError(f"unknown robot {key!r}; choose from {sorted(SPECS)}")
    return SPECS[key]


ROBOT = get_robot()

__all__ = ["DATA_DIR", "DEFAULT_ROBOT", "MotorSpec", "ROBOT", "RobotSpec", "SPECS", "get_robot"]
