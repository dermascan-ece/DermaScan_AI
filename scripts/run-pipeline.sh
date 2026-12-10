#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
export DVC_SITE_CACHE_DIR="$PWD/.runtime/dvc-site-cache"
export DVC_GLOBAL_CONFIG_DIR="$PWD/.runtime/dvc-global"
export DVC_SYSTEM_CONFIG_DIR="$PWD/.runtime/dvc-system"
export DVC_NO_ANALYTICS=1
export DVC_STUDIO_OFFLINE=true
if [ "${1:-}" = "--acquire" ]; then
  uv run dermascan data acquire ham10000 data/acquired/ham10000
  uv run dermascan data extract data/acquired/ham10000/HAM10000_images_part_1.zip data/raw/ham10000/part1
  uv run dermascan data extract data/acquired/ham10000/HAM10000_images_part_2.zip data/raw/ham10000/part2
fi
uv run dvc repro
