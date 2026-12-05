# Copyright (c) 2026-2027 zh
"""
内容：
    将指定 Roborigo 重定向动作重采样为 SuperMimic 板端参考二进制。
    保存根位置、根姿态、根速度、关节位置和关节速度，供未来目标窗口生成。

用法：
    python tools/export_reference_bin.py --motion-dir data/lafan1_roborigo \
        --clip walk1_subject1 run1_subject2 dance1_subject1 --output /tmp/references
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

import numpy as np
import torch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
MAGIC = b"SMXGREF1"
ROW_FLOATS = 55
CONTROL_DT = 0.02


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--motion-dir", type=Path, required=True)
    parser.add_argument("--clip", nargs="+", required=True, help="一个或多个 CSV 文件名，不含扩展名")
    parser.add_argument("--output", type=Path, required=True, help="单个片段时为目标文件；多个片段时为输出目录")
    args = parser.parse_args()
    os.environ["SUPERMIMIC_ROBOT"] = "roborigo"
    from supermimic.kinematics import RobotKinematics
    from supermimic.motion import MotionLib
    from supermimic.rotations import mat_to_quat

    files = sorted(args.motion_dir.glob("*.csv"))
    sources = {path.stem: path for path in files}
    missing = [clip for clip in args.clip if clip not in sources]
    if missing:
        raise FileNotFoundError(f"动作 {', '.join(missing)} 不存在于 {args.motion_dir}")
    if len(args.clip) != len(set(args.clip)):
        raise ValueError("动作片段名称不能重复")
    motion = MotionLib.from_dir(str(args.motion_dir), RobotKinematics("cpu"), "cpu")
    output_directory = args.output if len(args.clip) > 1 else args.output.parent
    output_directory.mkdir(parents=True, exist_ok=True)
    for clip in args.clip:
        index = motion.names.index(clip)
        begin, end = int(motion.clip_start[index]), int(motion.clip_end[index]) + 1
        rows = np.concatenate((
            motion.root_p[begin:end].cpu().numpy(),
            mat_to_quat(motion.root_R[begin:end]).cpu().numpy(),
            motion.root_v[begin:end].cpu().numpy(),
            motion.root_w[begin:end].cpu().numpy(),
            motion.q[begin:end].cpu().numpy(),
            motion.qd[begin:end].cpu().numpy(),
        ), axis=1).astype("<f4")
        if rows.shape[1] != ROW_FLOATS or not np.isfinite(rows).all():
            raise ValueError(f"参考动作 {clip} 数据格式无效：{rows.shape}")
        output = args.output / f"supermimic_reference_{clip}.bin" if len(args.clip) > 1 else args.output
        with output.open("wb") as stream:
            stream.write(MAGIC)
            stream.write(struct.pack("<IIdI", 1, len(rows), CONTROL_DT, ROW_FLOATS))
            stream.write(rows.tobytes())
        digest = hashlib.sha256(output.read_bytes()).hexdigest()
        manifest = {"schema": "roborigo.supermimic.reference.v1", "clip": clip, "frames": len(rows),
                    "dt_s": CONTROL_DT, "row_floats": ROW_FLOATS, "sha256": digest,
                    "source_csv": str(sources[clip])}
        manifest_path = output.with_suffix(output.suffix + ".json")
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"REFERENCE_EXPORT_PASS clip={clip} frames={len(rows)} row_floats={ROW_FLOATS} sha256={digest} output={output}")


if __name__ == "__main__":
    main()
