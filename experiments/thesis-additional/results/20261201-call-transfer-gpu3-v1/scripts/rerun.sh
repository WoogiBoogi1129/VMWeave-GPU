#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
campaign_prefix="${1:?Provide a fresh run prefix, for example repeat-20261202}"
analysis_python="${ANALYSIS_PYTHON:-/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1/build/analysis-venv/bin/python}"
test ! -e "analysis/$campaign_prefix"
test ! -e "analysis/${campaign_prefix}-selection.json"
python3 scripts/campaign_main.py "${campaign_prefix}-AC" 10
python3 scripts/campaign_b.py "${campaign_prefix}-B" 10
python3 scripts/select_results.py "${campaign_prefix}-AC" "${campaign_prefix}-B" "$campaign_prefix"
"$analysis_python" scripts/analyze.py "$campaign_prefix"
