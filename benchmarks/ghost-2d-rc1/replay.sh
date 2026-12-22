#!/usr/bin/env bash
# From a clean copy of the evidence folder. P is a Python executable, D the scratch root.
set -euo pipefail
: "${P:=python3}"
export P D="$PWD" PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
test -d stock/ghost_backend && test -d rc/ghost_backend
test ! -e data && test ! -e logs || { echo "Use empty scratch for a fresh comparison"; exit 1; }
mkdir data logs
"$P" q/kernels.py
"$P" q/manifest.py
bash q/suites.sh
(cd rc && GHOST_HMATRIX_PROJECTION_CHECK=1 "$P" -m unittest discover -s tests >"$D/logs/test-projection" 2>&1)
for lane in 0 1; do
  "$P" q/harness.py audit "$lane"
  "$P" q/harness.py hard "$lane"
  "$P" q/harness.py times "$lane"
done
"$P" q/harness.py threads
"$P" q/check_transfer.py
"$P" q/extra.py
"$P" q/larger.py
bash q/resources.sh >logs/resource 2>&1
bash q/physics.sh
for family in duet mantle;do
  "$P" q/sweep.py "$family"
  "$P" q/sweep.py "$family" repeat
done
"$P" q/sweep_summary.py
"$P" q/sweep_summary.py repeat
"$P" q/report.py
"$P" q/gather.py
"$P" q/verify.py --data-only
