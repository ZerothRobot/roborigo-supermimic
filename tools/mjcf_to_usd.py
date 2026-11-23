# Copyright (c) 2026-2027 zh
"""Convert a robot MJCF to USD with the standalone Isaac Sim MJCF importer (no Kit).

内容：
    读取 ``supermimic.robots`` 中对应机器人的 MJCF 路径，调用 Isaac Sim 独立
    MJCF 导入器生成带 ``Physics=mujoco`` 变体的 USD，供 Isaac Lab 在 kit-less
    模式下 spawn。

用法：
    python tools/mjcf_to_usd.py --robot g1
    python tools/mjcf_to_usd.py --robot roborigo
"""

import argparse
import os
import sys

from pxr import Plug

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import isaacsim.asset.importer.utils.impl as _iu
from supermimic.robots import get_robot

Plug.Registry().RegisterPlugins(os.path.join(os.path.dirname(_iu.__file__), "schemas"))
from isaacsim.asset.importer.mjcf import MJCFImporter, MJCFImporterConfig

parser = argparse.ArgumentParser()
parser.add_argument("--robot", default=os.environ.get("SUPERMIMIC_ROBOT", "g1"))
args = parser.parse_args()
spec = get_robot(args.robot)

dst = os.path.dirname(os.path.dirname(spec.usd_path))
print(MJCFImporter(MJCFImporterConfig(mjcf_path=os.path.normpath(spec.mjcf_path), usd_path=os.path.normpath(dst))).import_mjcf())
