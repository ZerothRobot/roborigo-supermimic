#!/bin/bash
# Copyright (c) 2026-2027 zh
#
# 内容：
#     把 origo-description 的权威描述复制为 SuperMimic 的数据资产，并离线转换为
#     供 Isaac Lab 使用的 USD：data/origo_description/{mjcf,meshes,urdf} 与
#     data/origo_usd/origo/origo.usda。
#
# 用法：
#     tools/import_origo_assets.sh
#     ORIGO_DESCRIPTION=/path/to/origo-description tools/import_origo_assets.sh

set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${ORIGO_DESCRIPTION:-/home/zero/Zeroth-Origo/origo-description}/assets/origo"
PYTHON_BIN="${PYTHON_BIN:-$REPO/.venv/bin/python}"

[ -d "$SRC/mjcf" ] || { echo "[error] Origo asset source not found: $SRC" >&2; exit 1; }

mkdir -p "$REPO/data/origo_description/mjcf" "$REPO/data/origo_description/meshes"
cp -f "$SRC/mjcf/origo.xml" "$REPO/data/origo_description/mjcf/origo.xml"
cp -f "$SRC/urdf/origo.urdf" "$REPO/data/origo_description/origo.urdf"
cp -f "$SRC"/meshes/*.STL "$REPO/data/origo_description/meshes/"
echo "copied Origo description: $(ls "$REPO/data/origo_description/meshes" | wc -l) meshes"

if [ "${SKIP_USD:-0}" = "1" ]; then
  echo "skip USD conversion"
  exit 0
fi
"$PYTHON_BIN" "$REPO/tools/mjcf_to_usd.py" --robot origo >/dev/null
echo "generated USD: $REPO/data/origo_usd/origo/origo.usda"
