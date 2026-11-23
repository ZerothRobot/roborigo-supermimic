# Copyright (c) 2026-2027 zh
"""内容：
    分析记录的评估轨迹，定位终止原因并输出终止前的跟踪误差。

用法：
    python tools/analyze_failure.py results/roborigo_traj_12000.npz dance1_subject1 --robot roborigo
"""

import argparse
import os
import sys

import mujoco
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from supermimic.robots import get_robot

parser = argparse.ArgumentParser(description="分析记录的动作跟踪失败轨迹。")
parser.add_argument("trajectory", help="Recorded evaluation trajectory in NPZ format")
parser.add_argument("clip", help="Motion clip name stored in the trajectory")
parser.add_argument("--robot", default="g1", choices=["g1", "roborigo"], help="Robot variant used for evaluation")
args = parser.parse_args()

spec = get_robot(args.robot)
height_threshold = spec.reward.get("term_height", 0.25)
tilt_threshold = spec.reward.get("term_tilt", 0.8)
d = dict(np.load(args.trajectory))
names = list(d["names"])
c = names.index(args.clip)
alive = d["alive"][:, c]
f = d["f"][:, c]
T = int(alive.sum())
cs = int(d["clip_start"][c])
L = int(d["clip_len"][c])


def R_of(q):
    m = np.zeros(9)
    mujoco.mju_quat2Mat(m, q.astype(np.float64))
    return m.reshape(3, 3)


print(f"{args.clip}: clip length {L} frames ({L * 0.02:.1f}s), terminated after {T} steps (t={T * 0.02:.2f}s, {100 * T / (L - 1):.0f}% of clip)")
rows = []
for t in range(0, T + 1):
    fr = f[t]
    Rr = d["ref_root_R"][fr]
    R = R_of(d["root_quat"][t, c])
    e_z = d["ref_root_p"][fr][2] - d["root_p"][t, c][2]
    e_tilt = Rr[2, 2] - R[2, 2]
    e_xy = np.linalg.norm(d["ref_root_p"][fr][:2] - d["root_p"][t, c][:2])
    e_q = np.abs(d["ref_q"][fr] - d["q"][t, c]).mean()
    rows.append((t, fr - cs, d["root_p"][t, c][2], d["ref_root_p"][fr][2], e_z, R[2, 2], Rr[2, 2], e_tilt, e_xy, e_q))

print(" step  frame  z_robot z_ref   e_z   up_z_robot up_z_ref e_tilt  e_xy   mean|dq|")
for r in rows[max(0, T - 60) :: 5] + [rows[-1]]:
    print(" %4d  %5d  %6.3f %6.3f %6.3f   %6.3f    %6.3f  %6.3f  %5.2f  %6.3f" % r)

last = rows[-1]
reasons = []
if abs(last[4]) > height_threshold:
    reasons.append("height")
if abs(last[7]) > tilt_threshold:
    reasons.append("tilt")
print(
    f"terminated by: {', '.join(reasons) if reasons else 'none'} "
    f"(height threshold={height_threshold:.3f} m, tilt threshold={tilt_threshold:.3f})"
)
