#!/usr/bin/env bash
set -euo pipefail

# Placeholder wrapper.
# Preferred path: use official TPC-H tools from the TPC current specifications page.
# Fallback path: use DuckDB's built-in TPC-H extension during local development.

SCALE_FACTOR="${1:-0.125}"
OUT_DIR="${2:-data/tpch/sf_${SCALE_FACTOR}}"

mkdir -p "${OUT_DIR}"

cat <<MSG
TPC-H data generation placeholder
scale_factor=${SCALE_FACTOR}
out_dir=${OUT_DIR}

Next implementation step:
1. Try official TPC-H dbgen if present.
2. Otherwise use DuckDB tpch extension to materialize tables.
MSG

