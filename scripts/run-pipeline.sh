#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
if [ "${1:-}" = "--archive" ]; then
  shift
  uv run --frozen dermascan data local-phase --archive "$@"
else
  uv run --frozen dermascan pipeline data/metadata/ham10000-v4.parquet data/raw/ham10000 reports/local-ham-candidate
fi
