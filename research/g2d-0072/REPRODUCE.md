# Reproducing G2D-0072

Use `python3 -I verify.py` in this folder to verify the published inventory and the summary arithmetic offline. No solver or third-party package is required for that check. For experiments, inspect the pinned sources first. Use fresh Linux scratch directories. No checkout or benchmark on a second machine is required.

## Sources

The immutable comparison is [G2D-0071](https://github.com/14cole/20261028_GRIM/blob/343cca17877da8d333f1c599ef6a04941b8dbd8b/research/g2d-0071/REPRODUCE.md) built from [main at 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4). Use its **Baselines** instructions, including the pinned G2D-0068 preparation. Stop immediately after `"$P" q/focus.py`. Call the resulting scratch root `W71`. Keep an unmodified copy of the published G2D-0071 folder with its results at `Q71`. The command sequence below assumes `Q72` points to this published folder. These directory variables must be absolute. The comparison needs the full material inputs and dependencies listed in G2D-0071.

Run with an isolated Python environment and a C compiler supporting C11 complex and the GCC target attributes. Use Linux x86-64 with sufficient scratch space, RAM and thread limits. [Engine fingerprints](results/identity.json) pin the solver source trees, libraries, generated C and compiled objects. A different compiler can produce different binary hashes. No generated shared libraries are distributed here.

```bash
set -eu
W72=$(mktemp -d)
cd "$W72"
mkdir -p q/results logs data
cp "$Q72"/*.py "$Q72"/*.sh "$Q72"/*.c q/
ln -s "$Q71" study71
for name in stock stable refined guard base share shared prior challenge; do
    ln -s "$W71/$name" "$name"
done
export P=$(command -v python3)
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
"$P" q/limits.py
"$P" q/prepare.py
ln -s refined tuned
"$P" q/wire.py
bash q/build.sh
"$P" q/farbuild.py
"$P" q/kernel_checks.py
"$P" q/partial.py
"$P" q/farbench.py
"$P" q/identity.py
```

`prepare.py` makes the timed child driver from 0071 and `wire.py` prepares a private copy of its dense-audit harness with explicit library routing. `limits.py` only edits new copies. `partial.py` additionally compiles the existing non-AVX configuration. Its upper-table test leaves a valid table during an observer integral, with |kr| above 160. The lower case must return a refusal. Full and clipped cases both compare payload digests. The independent 64-point quadrature is for well-separated pairs. Nearly touching panels also use comparison to the original method and solver-level checks.

## Full replay

Use one working directory throughout. Start fresh if interrupted mid-case. Preserve failed records. The scripts below contain fixed test names and take no instructions from any board. Timing arms alternate in separate, sequential child processes within a pair. For a quiet host run sequentially as shown. Our shared host used up to four concurrent one-CPU lanes, with a kernel microbenchmark on another logical CPU. Exact elapsed times and percentage changes are machine dependent.

```bash
"$P" q/probe.py pecnear extreme xfer_p2 skew400
"$P" q/more.py more 0
"$P" q/more.py more 1
"$P" q/pair.py fit
"$P" q/pair.py interval
"$P" q/broad.py 0
"$P" q/broad.py 1
"$P" q/replay.py broad
"$P" q/replay.py difficult
"$P" q/selection.py
"$P" q/pec.py
for name in pebbles talon sails; do
    "$P" q/transfer.py "$name"
done
"$P" q/quiet.py
bash q/physics.sh
"$P" jury/suite.py combined both >logs/test-combined 2>&1
bash q/fail.sh
"$P" q/gather.py
"$P" q/report.py
```

The raw timing files and transient dense validation arrays stay local. `report.py` checks array hashes, ordered input columns, mesh, geometry, per-channel field errors and all-row summaries before writing CSV files. It refuses incomplete coverage on a full run. Each compressed solution is tested on the dense operator before its temporary vector is removed. The four angle batches cover 256 and 105 columns per polarization. Seed variants change construction and validation draws together. They are stress checks, not independent geometry counts. Timed solves include interpreter startup and process shutdown in wall time. In-process solve and stage times are separate. Residual checks apply to the dedicated audit runs. The timing runs compare all returned fields to dense references and retain production quality checks.

Use [the compact verifier](verify.py) on the original published files. For a new experiment compare the new CSV rows by group, case, arm and repetition with the originals, checking scene, mesh, dense reference hashes, errors, backend, memory and ranks before comparing speed. The inventory of the original publication does not apply to generated results.
