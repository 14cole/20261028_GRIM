#!/usr/bin/env bash
set -eu
audit_dir=audits/codex-2026-12-04/cubic-regroup-replays
mkdir -p results
lscpu > results/lscpu.txt
free -b > results/before.txt
git rev-parse HEAD > results/evidence_commit.txt
git rev-parse HEAD:tools/GHOST > results/product_tree.txt
python -m pip freeze > results/packages.txt
sha256sum "$audit_dir/cubic.py" "$audit_dir/pentagon500.geo" "$audit_dir/pent500_ref_dense.npz" > results/inputs.sha256
for trial in 1 2 3; do
    echo "Trial $trial began $(date -u)"
    set +e
    /usr/bin/time -v -o "results/time$trial.txt" timeout -k 30s 28m python "$audit_dir/cubic.py" "$PWD" "$audit_dir/pentagon500.geo" "results/cubic$trial" --cores 4 --angle 30 --reference "$audit_dir/pent500_ref_dense.npz" > "results/log$trial.txt" 2>&1
    rc=$?
    set -e
    echo "$rc" > "results/rc$trial.txt"
    echo "Trial $trial ended with process status $rc"
    tail -n 1 "results/cubic$trial.jsonl" | cut -c1-1200 || true
done
