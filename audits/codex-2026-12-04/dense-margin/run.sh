set -eu
D=audits/codex-2026-12-04/dense-margin
mkdir -p results
P="$PWD/subject"
{ git rev-parse HEAD; git -C "$P" rev-parse HEAD; uname -a; lscpu; free -b; df -h "$RUNNER_TEMP"; python -VV; python -m pip list; sha256sum "$D/input.geo" "$D/reference.npz" "$P"/tools/GHOST/ghost_backend/twod/assembly/native/*.so; cat /proc/self/cgroup; if test -r /sys/fs/cgroup/memory.max; then cat /sys/fs/cgroup/memory.max; fi; } > results/host.txt
python "$D/planner.py" "$P" "$D/input.geo" --ghz 382 --budget "$GRANT" --out results/forecast.json > results/forecast.txt
python "$D/measure.py" results/case python "$D/observe.py" "$D/cert.py" "$P" "$D/input.geo" 382 results/case --budget "$GRANT"
python "$D/score.py" results/case "$D/reference.npz"
