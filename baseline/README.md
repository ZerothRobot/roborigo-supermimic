# RoboRigo SuperMimic 基线

本目录保存 RoboRigo SuperMimic 的基线训练检查点及其对应 ONNX 策略。

| 文件 | 说明 |
|---|---|
| `baseline.pt` | `logs/roborigo_main_v4/ckpt_094000.pt` 的副本，训练迭代数为 94000。 |
| `baseline.onnx` | 使用本仓库 `tools/export_policy_onnx.py` 从 `baseline.pt` 导出，并完成 PyTorch/ONNX 数值一致性检查。 |
| `baseline.onnx.json` | 导出元数据、检查点参数和 ONNX SHA-256。 |

## 已记录评估

`logs/roborigo_main_v4/eval.csv` 中迭代 94000 的结果为归一化回报 `0.8177`，40 段动作中 0 段提前终止。它是现有评估记录中回报最高且 40 段均未提前终止的检查点。评估阈值为回报 `0.82`，因此该基线尚未达到回报阈值。

检查点训练参数和 ONNX 输入输出定义见 `baseline.onnx.json`。ONNX 输入为观测历史 `[1, 10, 75]` 和动作目标 `[1, 570]`，输出为 21 维动作 `[1, 21]`。导出时使用 5 组随机输入与 PyTorch 输出比对，最大绝对误差记录在元数据文件中。

## 重新导出 ONNX

在仓库根目录运行：

```bash
.venv/bin/python tools/export_policy_onnx.py \
  --checkpoint baseline/baseline.pt \
  --output baseline/baseline.onnx
```

训练检查点使用 Git LFS 管理。LAFAN1 动作及其相关使用限制见仓库根目录 README 和许可说明；公开或再分发模型前应核对适用条款。
