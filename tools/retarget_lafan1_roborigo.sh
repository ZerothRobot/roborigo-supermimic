#!/bin/bash
# Copyright (c) 2026-2027 zh
#
# 内容：
#     用 roborigo-retarget 把 LAFAN1 的 G1 重定向动作批量转换为 Roborigo 关节轨迹，
#     输出到 data/lafan1_roborigo/*.csv（3 根位置 + 4 四元数 xyzw + 21 关节角），
#     可直接被 supermimic.motion.MotionLib 读取。
#
# 用法：
#     PARALLEL=8 tools/retarget_lafan1_roborigo.sh
#     RETARGET_REPO=/path/to/roborigo-retarget tools/retarget_lafan1_roborigo.sh

set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
RETARGET_REPO="${RETARGET_REPO:-/home/zero/Zeroth-Roborigo/roborigo-retarget}"
SRC_DIR="${SRC_DIR:-$REPO/data/lafan1_g1}"
OUT_DIR="${OUT_DIR:-$REPO/data/lafan1_roborigo}"
LOG_DIR="${LOG_DIR:-$REPO/logs/retarget}"
PARALLEL="${PARALLEL:-8}"
PYTHON_BIN="${PYTHON_BIN:-$RETARGET_REPO/.venv/bin/python}"

mkdir -p "$OUT_DIR" "$LOG_DIR"

retarget_one() {
  local src="$1"
  local stem
  stem="$(basename "$src" .csv)"
  local dst="$OUT_DIR/${stem}.csv"
  [ -s "$dst" ] && { echo "[skip] $stem"; return 0; }
  cd "$RETARGET_REPO"
  echo "[replay] $stem"
  "$PYTHON_BIN" scripts/robot_replay.py \
    --no-viewer \
    --motion-file "$src" \
    --source-robot-config config/robot/g1.yaml \
    --target-robot-config config/robot/roborigo.yaml \
    --fps 30
  echo "[retarget] $stem"
  "$PYTHON_BIN" scripts/robot_retarget.py \
    --config config/robot/roborigo.yaml \
    --keypoints-name "${stem}_from_g1" \
    --no-render-debug
  local produced="$RETARGET_REPO/output_data/robot_motion/${stem}_from_g1_roborigo.csv"
  [ -s "$produced" ] || { echo "[error] missing $produced" >&2; return 1; }
  cp "$produced" "$dst"
  echo "[done] $dst"
}

export -f retarget_one
export RETARGET_REPO OUT_DIR LOG_DIR PYTHON_BIN

ls "$SRC_DIR"/*.csv | sort | xargs -P "$PARALLEL" -I{} bash -c \
  'retarget_one "$1" > "$LOG_DIR/$(basename "$1" .csv).log" 2>&1 || echo "[failed] $1"' _ {}

echo "done: $(ls "$OUT_DIR"/*.csv 2>/dev/null | wc -l) clips in $OUT_DIR"
