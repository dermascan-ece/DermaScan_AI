#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
command -v uv >/dev/null 2>&1 || { echo 'Installer uv : https://docs.astral.sh/uv/getting-started/installation/'; exit 1; }
export UV_CACHE_DIR="$PWD/.runtime/uv-cache"
export DVC_SITE_CACHE_DIR="$PWD/.runtime/dvc-site-cache"
export DVC_GLOBAL_CONFIG_DIR="$PWD/.runtime/dvc-global"
export DVC_SYSTEM_CONFIG_DIR="$PWD/.runtime/dvc-system"
export DVC_NO_ANALYTICS=1
export DVC_STUDIO_OFFLINE=true
uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking --extra reports
uv run dermascan --help
