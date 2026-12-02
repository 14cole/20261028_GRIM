# Reproduction

Run from a clone of `14cole/20261028_GRIM` with the dependencies in `requirements.txt`. The worktrees below are disposable. On Linux and macOS set `OPENBLAS_NUM_THREADS=1` for the condition witnesses. The solver changes its BLAS budget inside the Dense and Compressed job scopes. CI recorded the actual host and the comparison jobs ran separately from the release tests.

```bash
git fetch origin main claude/stoic-johnson-3i6k4f codex/ghost-improvement-cross-examination-2026-12-02
ROOT=$(mktemp -d)
git worktree add --detach "$ROOT/stock" cd7b51d
git worktree add --detach "$ROOT/cache" 24bfaad
git worktree add --detach "$ROOT/legacy" 6c21cf3
git worktree add --detach "$ROOT/review" origin/codex/ghost-improvement-cross-examination-2026-12-02
mkdir "$ROOT/claude"
git archive 969d6af audits/claude-2026-12-02/improvement-study | tar -x --strip-components=3 -C "$ROOT/claude"
STUDY="$ROOT/review/audits/codex-2026-12-02/improvement-cross-examination"
```

## Release tests and thin-layer comparison

These commands exercise both product changes separately. Claude’s archived `prof.py` uses POSIX resource accounting. The Windows evidence branch provides the Windows driver. The held-out arc and 180-angle results are in the downloadable evidence package.

```bash
QT_QPA_PLATFORM=offscreen PYTHONPATH="$ROOT/cache/tools/GHOST" python -m unittest discover -s "$ROOT/cache/tools/GHOST/tests"
QT_QPA_PLATFORM=offscreen PYTHONPATH="$ROOT/legacy/tools/GHOST" python -m unittest discover -s "$ROOT/legacy/tools/GHOST/tests"
for rev in stock cache; do
  python "$ROOT/claude/prof.py" --noprofile --root "$ROOT/$rev" --geo "$ROOT/claude/results/thin1500.geo" --factorization compressed --cpus 2 --freq 9 --out "$ROOT/$rev-thin"
done
python - "$ROOT" <<'PY'
import sys
from pathlib import Path
import numpy as np
root = Path(sys.argv[1])
with np.load(root/'stock-thin.npz') as stock, np.load(root/'cache-thin.npz') as candidate:
    for channel in ('TE', 'TM'):
        diff = np.max(np.abs(candidate[channel]-stock[channel])) / np.max(np.abs(stock[channel]))
        print(channel, len(stock[channel]), diff)
PY
```

## Mixed-precision witnesses

`condition-candidate.patch` contains the semantic changes in Claude’s prototype. Normalize line endings in the following disposable worktree before applying it. The shipping and proposed estimate both call the product gate with its default condition limit. Each script run solves 181 columns twice and prints the estimated condition, residual, acceptance and actual solution error. The small blocks are in the script itself.

```bash
git worktree add --detach "$ROOT/relaxed" cd7b51d
python - "$ROOT/relaxed" "$STUDY/condition-candidate.patch" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1]); library = root/'tools/GHOST/ghost_backend/linalg'
for path in (library/'dense.py', library/'refined_lu.py'):
    path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n'))
(root/'research.patch').write_bytes(Path(sys.argv[2]).read_bytes().replace(b'\r\n', b'\n'))
PY
git -C "$ROOT/relaxed" -c core.autocrlf=false apply research.patch
for rev in stock relaxed; do
  OPENBLAS_NUM_THREADS=1 PYTHONPATH="$ROOT/$rev/tools/GHOST" python "$STUDY/condition_witness.py"
done
```

## Conductor crossover

On an actual Linux machine with at least eight available physical cores, the following runs the previously untested hardware point. The tool rejects CPU grants above the visible affinity/cgroup capacity or below the required host core count. Reserve the requested physical cores on the host when pinning or submitting to a scheduler. Both commands use the same stored meshes, two GHz, both polarizations and 180 angles, and both print the complex field comparisons. On a physical 32 GB system also record the live solve budget, CPU model, residual storage, BLAS backend and whether swapping occurred.

```bash
python "$STUDY/conductor_ladder.py" "$ROOT/stock" "$ROOT/claude" "$ROOT/forward8" --cores 8 --min-physical 8
python "$STUDY/conductor_ladder.py" "$ROOT/stock" "$ROOT/claude" "$ROOT/reverse8" --cores 8 --min-physical 8 --reverse
```

The Linux regression suite, Windows suite, Windows thin-layer benchmarks, airfoil schedule and conductor timing runs are identified by their workflow IDs in `REPORT.md`. Cross-host wall times and simulated memory budgets are identified separately. The `measurements/` records contain the scalar results for cross-checking.

## Independent fixtures and instrumentation

The strip job emits the raw complex fields and a JSON record for each process. Pick two permitted CPUs on the Linux host. On our host they were 0 and 1. Set `PYTHONPATH` per run as below when using the public-API planner and hierarchical instrumentation. The native microbenchmark requires GCC and AVX2 support to run all four builds.

```bash
mkdir -p "$ROOT/jobs"
python "$STUDY/replay/arc.py" 820 "$ROOT/jobs/arc.geo"
for attempt in stock-first cache-first cache-second stock-second; do
  rev=${attempt%-*}
  OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 GHOST_TILE_PROCESSES=2 taskset -c 0,1 python "$STUDY/replay/strip_job.py" "$ROOT/$rev" "$ROOT/jobs/arc.geo" "$ROOT/jobs/$attempt" compressed
done
cp "$STUDY/replay/routing.py" "$ROOT/jobs/routing.py"
CLAUDE_RESULTS="$ROOT/claude/results" PYTHONPATH="$ROOT/stock/tools/GHOST" OPENBLAS_NUM_THREADS=1 python "$ROOT/jobs/routing.py"
cp "$ROOT/claude/results/dense10000.geo" "$ROOT/jobs/"
cp "$ROOT/claude/native/call_b1.npz" "$ROOT/claude/native/far_stock.c" "$ROOT/claude/native/far_batched.c" "$ROOT/jobs/"
cd "$ROOT/jobs"
GRIM_ROOT="$ROOT/stock" PYTHONPATH="$ROOT/stock/tools/GHOST" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 taskset -c 0 python "$STUDY/replay/assembly_profile.py"
taskset -c 0 python "$STUDY/replay/native_batch.py" --reuse-output
```
