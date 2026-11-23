#!/bin/bash
# Copyright (c) 2026-2027 zh
#
# 内容：
#     在 tmux 会话中启动 SuperMimic 训练。优先沿用容器 ``supermimic``；
#     没有容器时使用仓库内的 ``.venv`` 在本机运行。
#
# 用法：
#     ./run_train.sh lafan1_main
#     CPUS=0-23 ./run_train.sh lafan1_main
#     ./run_train.sh roborigo_main --robot roborigo
#     PYTHON_BIN=/path/to/python ./run_train.sh smoke --num_envs 256

set -euo pipefail

RUN="${1:-lafan1_main}"
shift || true
REPO="$(cd "$(dirname "$0")" && pwd)"
PIN=""
[ -n "${CPUS:-}" ] && PIN="taskset -c $CPUS"

if command -v docker >/dev/null 2>&1 && docker inspect supermimic >/dev/null 2>&1; then
  docker exec supermimic tmux new-session -d -s "$RUN" \
    "cd /workspace/supermimic && mkdir -p logs/$RUN && $PIN python supermimic/train.py --log_dir logs/$RUN $* 2>&1 | tee -a logs/$RUN/stdout.log"
  echo "started in container 'supermimic': tmux session '$RUN'"
  exit 0
fi

PYTHON_BIN="${PYTHON_BIN:-$REPO/.venv/bin/python}"
[ -x "$PYTHON_BIN" ] || { echo "[error] python not found: $PYTHON_BIN (run tools/setup_local.sh first)" >&2; exit 127; }
mkdir -p "$REPO/logs/$RUN"
# 每个机器人使用独立的编译缓存，避免不同关节数的 torch.compile 图互相复用。
ROBOT_NAME="g1"
for ((i = 1; i <= $#; i++)); do
  if [ "${!i}" = "--robot" ]; then
    j=$((i + 1))
    ROBOT_NAME="${!j}"
  fi
done
CACHE="$REPO/.cache/$ROBOT_NAME"
tmux new-session -d -s "$RUN" "cd $REPO && WARP_CACHE_PATH=$CACHE/warp TORCHINDUCTOR_CACHE_DIR=$CACHE/inductor MPLCONFIGDIR=/tmp/mpl PYTHONUNBUFFERED=1 $PIN $PYTHON_BIN supermimic/train.py --log_dir logs/$RUN $* 2>&1 | tee -a logs/$RUN/stdout.log"
echo "started natively: tmux session '$RUN' (robot=$ROBOT_NAME)"
