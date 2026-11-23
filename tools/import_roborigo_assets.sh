#!/bin/bash
# Copyright (c) 2026-2027 zh
#
# 内容：
#     把 roborigo-description 的权威描述复制为 SuperMimic 的数据资产，并离线转换为
#     供 Isaac Lab 使用的 USD：data/roborigo_description/{mjcf,meshes,urdf} 与
#     data/roborigo_usd/roborigo/roborigo.usda。
#
# 用法：
#     tools/import_roborigo_assets.sh
#     ROBORIGO_DESCRIPTION=/path/to/roborigo-description tools/import_roborigo_assets.sh

set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${ROBORIGO_DESCRIPTION:-/home/zero/Zeroth-RoboRigo/roborigo-description}/assets/roborigo"
PYTHON_BIN="${PYTHON_BIN:-$REPO/.venv/bin/python}"

[ -d "$SRC/mjcf" ] || { echo "[error] RoboRigo asset source not found: $SRC" >&2; exit 1; }

mkdir -p "$REPO/data/roborigo_description/mjcf" "$REPO/data/roborigo_description/meshes"
cp -f "$SRC/mjcf/roborigo.xml" "$REPO/data/roborigo_description/mjcf/roborigo.xml"
cp -f "$SRC/urdf/roborigo.urdf" "$REPO/data/roborigo_description/roborigo.urdf"
cp -f "$SRC"/meshes/*.STL "$REPO/data/roborigo_description/meshes/"
echo "copied RoboRigo description: $(ls "$REPO/data/roborigo_description/meshes" | wc -l) meshes"

if [ "${SKIP_USD:-0}" = "1" ]; then
  echo "skip USD conversion"
  exit 0
fi
"$PYTHON_BIN" "$REPO/tools/mjcf_to_usd.py" --robot roborigo >/dev/null
echo "generated USD: $REPO/data/roborigo_usd/roborigo/roborigo.usda"
