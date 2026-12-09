#!/usr/bin/env bash
# Reproduce all results from the source files in data/ (see README.md).
# Set PYTHON to choose the interpreter, and TEDSD_DATA, TEDSD_WORK or TEDSD_RESULTS to use other folders.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python3}
"$PY" code/01_check_inputs.py || echo "Some source files differ from those used for the article. Results may differ."
for step in 02_build_cohort 03_flow_counts 04_nj_table18 05_analysis 06_ma_reporting_change 07_tables 08_figures 09_figure_two_conventions; do
  echo "== $step"
  "$PY" "code/$step.py"
done
