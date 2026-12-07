#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ "${SKIP_DEPENDENCY_INSTALL:-0}" != "1" ]]; then
  python -m pip install -r requirements.txt
fi

# All directories removed here are generated outputs and can be rebuilt from the included data.
rm -rf processed outputs
mkdir -p processed

python code/generate_synthetic_export.py --out data --seed 20261110
UPLIFT_AS_OF=2026-10-28 python code/run_notebook.py --as-of 2026-10-28 --summary-only
UPLIFT_AS_OF=2026-11-10 python code/run_notebook.py --as-of 2026-11-10
rm -rf outputs/asof_2026-10-28

# Keep stable public filenames and a short documentation index.
mv outputs/asof_2026-11-10/Case_Reviews_full_evidence_asof_2026-11-10_v1.md \
   outputs/asof_2026-11-10/Case_Reviews_full_evidence.md
mv outputs/asof_2026-11-10/Case_Reviews_one_page_each_asof_2026-11-10_v1.docx \
   outputs/asof_2026-11-10/Case_Reviews_one_page_each.docx
cp outputs/asof_2026-11-10/Data_Definitions_and_Limits_asof_2026-11-10_v1.md docs/DATA_DEFINITIONS_AND_LIMITS.md
cp outputs/asof_2026-11-10/Decision_Log_asof_2026-11-10_v1.md docs/DECISION_LOG.md
cp outputs/asof_2026-11-10/Findings_Summary_asof_2026-11-10_v1.md docs/FINDINGS_SUMMARY.md

python code/finalize_public_metadata.py

# SQL implementation cross-checked against the Python outputs, then the review-economics model.
python code/sql_cross_check.py --write-report
python code/review_economics.py

echo "Pipeline complete."
echo "Processed data: processed/asof_2026-11-10"
echo "Findings and figures: outputs/asof_2026-11-10"
echo "Decision brief: outputs/decision_review"
