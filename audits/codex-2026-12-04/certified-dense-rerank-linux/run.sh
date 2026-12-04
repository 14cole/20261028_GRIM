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
runone candidate "$RUNNER_TEMP/candidate" 6
runone stock "$RUNNER_TEMP/base" 6
if python -c 'import json,sys; sys.exit(json.load(open("results/candidate.json"))["outcome"] != "published")'; then
    # Match the unstressed, earlier mesh for a successful remaining-Dense retry.
    # A later mesh/refinement still reports as unmatched unless the recorded hash is identical.
    runone reference "$RUNNER_TEMP/base" 13 --mode dense
fi
python "$study/check.py" "$job"
