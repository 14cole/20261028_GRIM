# Reproduce G2D-0037

Use clean checkouts or exports of these three pinned trees. Do not apply overlays to the product.

* G comes from [main, 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST), including its Linux libraries.
* K is the [G2D-0023 evidence tree](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5). We use its unmodified `src` driver and series, without its experimental patches.
* Z identifies the [G2D-0036 fixture tree](https://github.com/14cole/20261028_GRIM/tree/a896bcf9fb87321e90622004015672d26a7abf22). Use `scripts/cases.py` from that exact revision, including the 29 names, seeds and mesh settings. The source-order rule below matters because K also has a cases module.
* E identifies this evidence package and P the absolute path to the Python executable. Set these variables to absolute paths. Use a clean shell without external GHOST overrides. R should be a **new, empty** directory. Store temporary matrices in a dedicated empty scratch location with several GiB of free space. No prior solution files are needed. Set TMPDIR before running the commands.

## Offline checks

From this evidence directory, run the following with standard-library Python 3.13. Checking prior digests additionally requires Z. The verifier reconstructs the tables from gzip JSON Lines, checks row counts and closure, and matches each timed field digest to its audit. It does not repeat the electromagnetic solves.

```bash
sha256sum -c SHA256SUMS
python3 -IB scripts/report.py
python3 -IB scripts/report.py --previous "$Z"
```

## Fresh-process Linux tests

The original run used x86-64 Linux, Xeon Platinum 8573C, four CPU quota, 16 GiB limit, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, single BLAS and assembly thread, double-complex data, 8 GiB requested per solve, RAM-backed scratch. Jobs may share the CPU in the numerical studies. Time comparisons use one active solve, alternating fresh processes. Hardware frequency, power limits and other tenants were outside the experiment. No Windows measurements. The native files below are the pinned files on disk. Their hashes do not establish which individual kernels handled each query.

```text
compressed/hmatrix.py            33174230a303396074bddde4b4a7f4f691f356f454b784706c5a6e483c29c50b
twod/assembly/native/libghost_far.so     10f6f02dee62f943f3375be99eb6631632d930c93fd25695ab8cdf3846f62155
twod/assembly/native/libghost_near.so    38445ddcea6ad61bf5650aab851021f2048347e38ddef05eef54f2f03917b2ba
twod/assembly/native/libghost_table.so   b8bb1a4af83f3208a0d6ab5a116d0a4125a165a9b90018efcbfc1631939b7fa3
```

Review the scripts before running them. They modify Python callables in each disposable process. Keep your original environment and evidence tree separate. The study driver reads all fixture parameters from the named sources. Commands below group untimed jobs by experiment. They need not run concurrently with other groups.

```bash
set -eu
cd "$K"
source src/env.sh "$G"
export PYTHONPATH="$E/scripts:$Z/scripts:$PYTHONPATH"
export TMPDIR
mkdir "$R"
mkdir "$R/raw"
cp -R "$E/scripts" "$R/"
cd "$R"
J="$R/scripts/jobs.py"
U="$R/scripts/probes.py"
"$P" "$R/scripts/test_rule.py"
"$P" "$J" raw/attribution.gz trace 4 dense,stock,W lobes0 skew2 pinch1 test24 test19 mild2 lens2 sister0 lens0 ring288 test25 skew1 lobes1 skew0 ring416 ring576
"$P" "$J" raw/first.gz audit 3 dense,N,Nq,Wq skew2 test24 lens2
"$P" "$J" raw/rest.gz audit 4 dense,Nq,Wq lobes0 pinch1 test19 mild2 sister0 lens0 ring288 test25 skew1 lobes1 skew0 ring416 ring576
"$P" "$J" raw/controls.gz audit 4 dense,stock,Nq,W,Wq pinch0 mild0 sister1 lens1 mild1 lobes2 sister2 pinch2 test18 test20 test21 test22 test23
"$P" "$J" raw/mesh.gz audit 2 dense,stock,W,Wq lobes0fine skew2fine
"$P" "$U" raw/swap.gz trace 2 dense,stock lobes0 skew2 pinch1 test19
G2D37_BALANCE=1 "$P" "$U" raw/balanced.gz trace 2 dense,stock skew2 pinch1 lobes0 test19
"$P" "$U" raw/seeds.gz audit 2 dense,W,Wq skew2@1 skew2@3 test24@1 test24@3 lobes1@1 lobes1@3 lens2@1 lens2@3
"$P" "$J" raw/wall.gz time 1 stock,Nq,W,Wq skew2 lobes0
"$P" "$J" raw/wall2.gz time 1 stock,W,Wq test24
"$P" "$R/scripts/resolution.py" skew2 raw/skew2.gz
"$P" "$R/scripts/resolution.py" lobes0 raw/lobes0.gz
G2D37_BALANCE=1 "$P" "$U" raw/misses.gz trace 1 dense,Wq test24@3 skew2fine
"$P" -IB scripts/report.py --write
```

The last command writes tables only in the new run directory. Cross-platform runs may fail strict digest or count assertions calibrated to this Linux run. Keep their raw output and compare the numerical values. Repeat attempts must use fresh destinations. The only added environment variable, G2D37_BALANCE, selects a diagnostic dense replay in probes.py, never a solver mode.

## Reading the data

* Input geometry in metres, frequency in GHz, P1/P2, 361 monostatic incidences from 0 through 360 degrees inclusive. Two polarizations and angular batches of 256 and 105. Global mesh strategy. Compression forced on the CPU except the same-mesh dense references with direct incident columns. Mirror shortcut disabled. Stock angular mode is auto. The product gate is evaluated in diagnostic mode, allowing the harness to record rejected conditions. A false gate never counts as success.
* The seed in each record fixes validation draws only. Ordinary sketch seed 20261017 is unchanged. Suffixes @1 and @3 additionally vary the fit seed, leaving the validation seed alone. No acceptance criterion changes. The study is conditional on these draws.
* Each audit rebuilds the reference in a separate process, requires identical right-hand sides, reads all rows of both dense matrices and measures every returned column. No dense data enters fit selection or correction. The common setup uses a reproducible automatic-options profile with overrides documented in [study.py](scripts/study.py) and K/src/sample.py. Each subarray in checks gives maximum physical error, maximum equilibrated error, physical misses and equilibrated misses. Total, retained solve and operator terms share the same dense-reference denominators. Failure sets may overlap. In trace mode memory and wall include diagnostic work.
* Timing is solver wall time for a prepared geometry through returned fields. It excludes interpreter start, geometry generation, postprocessing, dense audits and serialization. Median peak RSS in MiB is process high water. Stage timers may nest. Do not sum them. The counter sum adds both operators' reports and may count shared assembly twice. Operator MiB is the sum of reported retained bytes over the two polarizations. It is distinct from live process peak. Rank and inverse are maxima. CPU seconds, paging, actual desktop commit and GUI export were not measured.
* The digest is SHA-256 of the ordered complex output array in this build. No dense matrices, solutions or scratch files are published. Counts identify archived driver records. Dense coarse reruns inside mesh checks contribute digests and comparisons but no separate timing records.


## Verification history

The initial toy inverse fixture returned a nominal residual that differed by one floating-point rounding step from the residual of the solution it actually supplied. Computing that fixture's residual from its returned solution restored the exact test without relaxing the assertion. All eight focused tests passed. These cover selection, a permuted buried source, skipping exposed interfaces, chunking, scaling refresh after tightening, rejection, worsening corrections and interruption. They are isolated tests of the study hook. No production unit suite or Windows run is claimed. Early table-generation checks were corrected to skip empty dense attribution entries. Numerical records were unchanged.
