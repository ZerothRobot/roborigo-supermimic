# Copyright (c) 2026-2027 zh
"""
内容：
    将 SuperMimic Roborigo 检查点中的策略网络导出为板端 ONNX 模型。
    导出模型接收 10 帧本体观测历史和 10 帧未来参考目标，输出 21 个动作。

用法：
    python tools/export_policy_onnx.py --checkpoint logs/roborigo_main/ckpt_016000.pt \
        --output artifacts/supermimic_policy.onnx
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import torch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--opset", type=int, default=17)
    args = parser.parse_args()
    os.environ["SUPERMIMIC_ROBOT"] = "roborigo"
    from supermimic.mdp import GOAL_FRAME_DIM, OBS_DIM, NUM_J
    from supermimic.networks import Policy
    from supermimic.robots import ROBOT

    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    training_args = checkpoint.get("args", {})
    hist = int(training_args.get("hist", 10))
    goal_frames = int(training_args.get("goal_frames", 10))
    if hist != 10 or goal_frames != 10:
        raise ValueError(f"板端契约要求 hist=10、goal_frames=10，实际为 {hist}、{goal_frames}")
    policy = Policy(OBS_DIM, GOAL_FRAME_DIM * goal_frames, hist=hist).eval()
    policy.load_state_dict(checkpoint["pi"])

    class ExportedPolicy(torch.nn.Module):
        def __init__(self, network: torch.nn.Module):
            super().__init__()
            self.network = network

        def forward(self, obs_hist: torch.Tensor, goal: torch.Tensor) -> torch.Tensor:
            return self.network(obs_hist, goal)

    model = ExportedPolicy(policy)
    obs = torch.zeros(1, hist, OBS_DIM, dtype=torch.float32)
    goal = torch.zeros(1, GOAL_FRAME_DIM * goal_frames, dtype=torch.float32)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(
        model,
        (obs, goal),
        args.output,
        input_names=["obs_hist", "goal"],
        output_names=["actions"],
        opset_version=args.opset,
        do_constant_folding=True,
        dynamo=False,
    )
    metadata = {
        "schema": "roborigo.supermimic.v1",
        "robot": "roborigo",
        "obs_dim": OBS_DIM,
        "history": hist,
        "goal_frames": goal_frames,
        "goal_frame_dim": GOAL_FRAME_DIM,
        "action_dim": NUM_J,
        "joint_names": list(ROBOT.joint_names),
        "default_joint_pos": ROBOT.default_positions(),
        "action_scale": [ROBOT.action_scale(name) for name in ROBOT.joint_names],
        "checkpoint": str(args.checkpoint),
        "checkpoint_iteration": checkpoint.get("iteration"),
        "checkpoint_args": training_args,
    }
    import onnx
    import onnxruntime as ort
    import numpy as np

    graph = onnx.load(str(args.output))
    for key, value in metadata.items():
        graph.metadata_props.add(key=key, value=json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value))
    onnx.save(graph, str(args.output))
    session = ort.InferenceSession(str(args.output), providers=["CPUExecutionProvider"])
    torch.manual_seed(20261030)
    max_abs_error = 0.0
    for _ in range(5):
        obs_sample = torch.randn(1, hist, OBS_DIM, dtype=torch.float32)
        goal_sample = torch.randn(1, GOAL_FRAME_DIM * goal_frames, dtype=torch.float32)
        with torch.no_grad():
            expected = model(obs_sample, goal_sample).numpy()
        actual = session.run(["actions"], {"obs_hist": obs_sample.numpy(), "goal": goal_sample.numpy()})[0]
        max_abs_error = max(max_abs_error, float(np.max(np.abs(expected - actual))))
    if max_abs_error > 1e-5:
        raise RuntimeError(f"PyTorch/ONNX 动作最大误差超过 1e-5：{max_abs_error:.9g}")
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    manifest = {**metadata, "onnx_sha256": digest, "parity_samples": 5, "parity_max_abs_error": max_abs_error}
    manifest_path = args.output.with_suffix(args.output.suffix + ".json")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "output": str(args.output), **manifest}, ensure_ascii=False))


if __name__ == "__main__":
    main()
