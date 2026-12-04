#!/usr/bin/env bash
set -eu
D=$(pwd)
study="audits/codex-2026-12-04/certified-dense-rerank-linux"
src="$D/subject"
harness="$D/claude/audits/claude-2026-12-04/certified-retry"
job="$D/results"
mkdir -p "$job" "$RUNNER_TEMP/base"
git -C "$src" archive 5d39208da8635c4390de291b92991aed0ff39937 tools/GHOST | tar -x -C "$RUNNER_TEMP/base"
python "$study/build_dense_subject.py" "$RUNNER_TEMP/base" "$RUNNER_TEMP/candidate"
geom="$harness/results/$FIXTURE.geo"
if test -f "$geom"; then
    cp "$geom" "$job/input.geo"
else
    case "$FIXTURE" in
      pentagon) python "$harness/poly.py" pentagon 1 0 "$job/input.geo" ;;
      strip_p30) python "$harness/poly.py" strip 1 30 "$job/input.geo" ;;
      strip_0) python "$harness/poly.py" strip 1 0 "$job/input.geo" ;;
    esac
fi
geom="$job/input.geo"
uname -a > "$job/host.txt"
lscpu >> "$job/host.txt"
free -b >> "$job/host.txt"
df -h "$RUNNER_TEMP" >> "$job/host.txt"
python --version >> "$job/host.txt"
python -m pip list >> "$job/host.txt"
sha256sum "$geom" "$study/"*.py "$harness/cert.py" "$RUNNER_TEMP/base/tools/GHOST/ghost_backend/twod/assembly/native/"*.so >> "$job/host.txt"
runone() {
    local label="$1" root="$2" grant="$3"; shift 3
    python "$harness/measure.py" "$job/$label.peak.json" python "$study/observe.py" "$harness/cert.py" "$root" "$geom" "$FREQ" "$job/$label" --budget "$grant" "$@"
    test -f "$job/$label.json"
}
python "$study/planner.py" "$RUNNER_TEMP/base" "$geom" --ghz "$FREQ" --budget 6 --out "$job/plan6.json" > "$job/plan6.txt"
python "$study/planner.py" "$RUNNER_TEMP/base" "$geom" --ghz "$FREQ" --budget 5.25 --out "$job/plan525.json" > "$job/plan525.txt"
if python - <<'CHECK'
import json
from pathlib import Path
p=json.loads(Path('results/plan525.json').read_text())
forecast=p['coarsening8_p3']
cost=forecast['candidates']['dense']['peak_gb']
grant=forecast['budget']
eligible=grant*.8 < cost <= grant
record=dict(grant=grant,preferred_limit=.8*grant,dense_peak_gib=cost,eligible=eligible)
Path('results/challenge.json').write_text(json.dumps(record,indent=2))
print(record)
raise SystemExit(0 if eligible else 1)
CHECK
then
    runone candidate "$RUNNER_TEMP/candidate" 5.25
    runone stock "$RUNNER_TEMP/base" 5.25
fi
