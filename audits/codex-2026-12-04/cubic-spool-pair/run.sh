set -eu
D=audits/codex-2026-12-04/cubic-spool-pair
M=audits/codex-2026-12-04/dense-margin
mkdir -p results/stock results/product
{ git rev-parse HEAD; uname -a; lscpu; free -b; df -h "$RUNNER_TEMP"; python -VV; python -m pip list; sha256sum "$M/input.geo"; } > results/host.txt
for tree in stock product; do
    { git -C "$tree" rev-parse HEAD; sha256sum "$tree"/tools/GHOST/ghost_backend/twod/assembly/native/*.so; cat /proc/meminfo; df -h "$RUNNER_TEMP"; } > "results/$tree/tree.txt"
    python "$M/planner.py" "$PWD/$tree" "$M/input.geo" --ghz 382 --budget 4.95 --out "results/$tree/forecast.json" > "results/$tree/forecast.txt"
    python "$M/measure.py" "results/$tree/case" python "$D/observe.py" "$M/cert.py" "$PWD/$tree" "$M/input.geo" 382 "results/$tree/case" --budget 4.95
done
python "$D/score.py" results
