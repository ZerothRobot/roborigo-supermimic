#!/bin/bash
# Copyright (c) 2026-2027 zh
#
# 内容：
#     无 Docker 的本机环境安装：克隆固定提交的 Isaac Lab、用 uv 建立 Python 3.12
#     虚拟环境并安装 kit-less 依赖，然后下载 LAFAN1 数据、生成 G1/Roborigo 资产。
#     已有虚拟环境会被复用（uv sync 为增量安装）。
#
# 用法：
#     tools/setup_local.sh
#     SKIP_DATA=1 tools/setup_local.sh          # 只装环境
#     SKIP_TEST=1 tools/setup_local.sh          # 不跑冒烟测试

set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
ISAACLAB_COMMIT=46d6cc3d7b115906fad12efd372fbf69f4e3d3ed
VENV="$REPO/.venv"
export UV_PROJECT_ENVIRONMENT="$VENV"
export UV_PYTHON_PREFERENCE=only-system

# ---------- 前置检查 ----------
command -v nvidia-smi >/dev/null || { echo "[error] nvidia-smi not found; an NVIDIA GPU is required" >&2; exit 1; }
command -v uv >/dev/null || { echo "[error] uv not found; install from https://docs.astral.sh/uv/" >&2; exit 1; }
command -v git >/dev/null || { echo "[error] git not found" >&2; exit 1; }
for bin in tmux ffmpeg; do
  command -v "$bin" >/dev/null || echo "[warn] $bin not found; needed by run_train.sh / render.py"
done

# ---------- Isaac Lab ----------
if [ ! -d "$REPO/IsaacLab" ]; then
  git clone --filter=blob:none https://github.com/isaac-sim/IsaacLab.git "$REPO/IsaacLab"
fi
git -C "$REPO/IsaacLab" checkout "$ISAACLAB_COMMIT"

# ---------- Python 环境 ----------
uv python install 3.12
(cd "$REPO/IsaacLab" && uv sync --frozen --inexact --extra importers --extra test)
"$VENV/bin/python" -c "import torch, warp, mujoco, newton, isaaclab; print('torch', torch.__version__, 'cuda', torch.cuda.is_available()); print('isaaclab', isaaclab.__version__)"

# ---------- 数据与资产 ----------
if [ "${SKIP_DATA:-0}" != "1" ]; then
  "$REPO/tools/download_data.sh"
fi
"$REPO/tools/import_roborigo_assets.sh"

# ---------- 冒烟测试 ----------
if [ "${SKIP_TEST:-0}" != "1" ]; then
  "$VENV/bin/python" "$REPO/tools/test_env.py" --num_envs 8
  "$VENV/bin/python" "$REPO/tools/test_env.py" --robot roborigo --num_envs 8
fi
