#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="$PWD/src"
mkdir -p reports
python3 -m longtail_sentinel scan --demo \
  --out reports/demo-report.json \
  --html reports/demo-report.html \
  --audit-log reports/audit-log.jsonl
