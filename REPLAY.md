# Reproduction

Pin the solver at [9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST). This branch contains research scripts and data. It has no product history. Use a disposable checkout of this kit. Run from its root.

## Check the published tables

```sh
sha256sum -c --quiet SHA256SUMS.txt
python3 -I -B src/check.py
```

This checks identities, budgets, job and audit counts, convergence and the recorded metrics. Reproduction of fields requires the solver.

## Fresh runs

Linux x86-64, 4 CPU quota, 16 GiB cgroup, Intel Xeon Platinum 8573C. Python 3.13, NumPy 2.4.6, SciPy 1.17.1, OpenBLAS with existing Linux solver libraries. Use the normal GHOST environment. Check the CPU grant and use a private fast scratch area, particularly for the dense references. The driver samples aggregate RSS, PSS and private pages from procfs every 250 ms. Child timings within a sweep overlap. Do not add them as sequential wall time. RSS may count shared pages twice. A sampled peak can miss brief allocations.

Set REPO to a local clone with the pin, P to the absolute Python executable, R to an empty executable scratch location. Keep this shell throughout. Run only in a disposable checkout or copy. The initial tables will be regenerated.

```bash
source src/prepare.sh
PYTHONPATH="$X" "$P" -B src/test_mixed.py -v
"$P" -B src/test_boost.py -v
(cd "$X" && G="$X" PYTHONPATH="$X" "$P" -B -m unittest discover -s tests)
G="$X" PYTHONPATH="$X:$PWD/src" "$P" -B src/preview.py
bash src/air.sh
bash src/paired.sh
bash src/accuracy.sh
bash src/follow.sh
bash src/ibc.sh
bash src/timing.sh
"$P" -B src/report.py sweeps contrast timing
```

The preparation exports three trees. BASE is stock, X changes only frequency_sweep.py, Q is the previously reviewed [01 correction overlay](https://github.com/14cole/20261028_GRIM/tree/97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12) applied to stock. The last is bundled byte-for-byte for reproducibility. No scheduling patch is used for compression studies. Use no extra GHOST environment overrides. Mirror LU is disabled for consistency. Each experimental fit is installed in one child process, with the source in [contrast.py](src/contrast.py). No default or user-facing setting is added to the product.

Benchmarks use 361 integer incidence angles including 0 and 360, VV and HH, one frequency-specific mesh per point, P1 unless stated, and a 256-column batch followed by 105. Sweep arms use Automatic, the normal runtime forecasts and dispatcher. Solver quality gating is recorded with strict abort disabled in the research driver so failed cases remain visible. A failed gate excludes that result from accuracy qualification. The intentionally injected memory refusal in the IBC test happens before one worker calls the solver. It does not induce a real OS allocation failure. Benchmark output is one record per frequency, not one record per internal attempt.

The test order is grouped by experiment in these commands. Time studies use one run at a time. For clarity the pair-main run is retained as an excluded pilot because the earlier correctness checks overlapped it. pair-main2 is the clean control. One low-priority planner-only preview also ran during pair-smart. The other sweep comparisons used no concurrent solver tests. Algorithm audits can run concurrently. Their wall time and peak memory include diagnostic copies and products. Use only fold=timed for fit costs. The first full multi-frequency trials use fresh processes, with no shared cache across calls. Exact validation rows and resource headroom can vary. The data directories refuse to overwrite existing runs. Reuse of a dense case in the supplemental audits regenerates all dense matrices and checks the reference digest and metadata before continuing.

### Smaller smoke test

After preparation, in a separate scratch kit, these commands reproduce the high-contrast attribution without the long sweeps.

```bash
"$P" -B src/grid.py g400 260,400,grain,1.13,0,1,1,auto 'dense stock W I'
G="$Q" PYTHONPATH="$Q:$PWD/src" "$P" -B src/cases.py audit q400 'dense stock W I' 1
"$P" -B src/report.py contrast
```

### Scope of the comparison

[air_bound.csv](tables/air_bound.csv) is a separate cross-check against existing same-mesh direct-RHS dense LU results from the [previous airfoil campaign](https://github.com/14cole/20261028_GRIM/tree/75cf508037fb066acd70e484462b5127968b49d8/tables). With retained previous arrays, set PREV to that prior working kit and run src/air_bound.py. For each channel let e = previous stock to dense discrepancy divided by the dense peak, r = new to previous discrepancy divided by that previous peak. Triangle inequality gives e + r(1+e). Both terms and the previous sweep digest are recorded. Raw arrays are deliberately excluded. Without those arrays, reproduce the dense references using the earlier kit's src/air_reference.py with its input tag list changed to main, two and smart and the printed key changed from both to smart, and compare directly. No absolute accuracy claim is made from cross-schedule agreement.

The evidence index is [README.md](README.md). The raw directory is local only. If a new machine changes a backend, grant, activation or batch, report the difference before interpreting times.
