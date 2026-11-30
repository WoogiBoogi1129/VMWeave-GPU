#!/usr/bin/env bash
set -euo pipefail
campaign_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
analysis_python=${ANALYSIS_PYTHON:-python3}
"$analysis_python" "$campaign_root/scripts/analyze_campaign.py" main
"$analysis_python" "$campaign_root/scripts/analyze_e3_e5a.py"
"$analysis_python" "$campaign_root/scripts/analyze_e4.py"
"$analysis_python" "$campaign_root/scripts/build_failure_review.py"
"$analysis_python" "$campaign_root/scripts/failure_inventory.py"
"$analysis_python" "$campaign_root/scripts/make_figures.py"
"$analysis_python" "$campaign_root/scripts/cell_inventory.py"
"$analysis_python" "$campaign_root/scripts/audit_main.py"
"$analysis_python" "$campaign_root/scripts/model_inventory.py"
"$analysis_python" "$campaign_root/scripts/prepare_handoff.py"
