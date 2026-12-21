# Reproducing G2D-0040

This is a Linux diagnostic on main. It does not use a product patch or remote task input. Run in an empty scratch directory containing only copies of the Python files in this package. Use a repository clone containing these three commits, with a clean environment, four available CPUs and sufficient RAM. The absolute path to that clone is REPO. P is the absolute path to the Python interpreter. The solver and benchmark drivers run as trusted local software only after local inspection. No branch edits are necessary.

```bash
set -eu
set -o pipefail
export P REPO TMPDIR=/dev/shm
export KEEP=$(mktemp -d) G=$(mktemp -d) U=$(mktemp -d) K=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4:tools/GHOST | tar xf - -C "$G"
git -C "$REPO" archive c0cee53da8b379a958a57bd0451ef3f9142f2ddd:orchestration/tools/portfolio | tar xf - -C "$U"
git -C "$REPO" archive 876793169bad078cf49594c46871fb395aac7e2d src tables | tar xf - -C "$K"
export PYTHONPATH="$U:$K/src:$PWD"
"$P" -B campaign.py all.gz
PYTHONPATH="$G:$PYTHONPATH" "$P" -B audit.py all.gz audits.gz
PYTHONPATH="$G:$PYTHONPATH" "$P" -B replay.py all.gz checktile.gz offset gap insert
"$P" -B extend.py
"$P" -B history.py "$K" --write
"$P" -B score.py --write
"$P" -B opportunity.py --write
"$P" -B test_score.py
```

To verify the frozen result without launching any solver, use Python 3.11 or later and run the following in the published folder. Only history.py needs the old tables. The score checker runs on the summaries and stored digests. Reproduction of actual electromagnetic results requires the solver and the previous commands.

```bash
sha256sum --check --quiet SHA256SUMS
python3 -B score.py
python3 -B opportunity.py
python3 -B test_score.py
python3 -B history.py "$K"
```

## Workload

- Source definitions for the independent outlines and material conventions live in [shapes.py](https://github.com/14cole/20261028_GRIM/blob/c0cee53da8b379a958a57bd0451ef3f9142f2ddd/orchestration/tools/portfolio/shapes.py). The generating operations and four frequencies per case are in [work.py](work.py). FIRST uses 47% and SECOND uses 64% of a positive panel specification, rounded to the nearest integer with an eight-panel minimum. Negative automatic geometry settings are preserved. SECOND uses a fixed linear transformation of the coordinates except for the stock airfoil. The airfoil and backed coating swap positions relative to the original panel. These are changes to a test input set, never preprocessing for a user geometry.
- P1, global sizing and 361 integer azimuths inclusive of both end angles. Each frequency returns VV and HH. The solver chooses the backend and mesh at each frequency. Auto RHS, automatic BLAS and assembly with four total CPUs, strict gate, no mirror LU. Worker-thread overrides are made by the solver. No changes to tolerances, native binaries, estimator, workspace or resource checks.
- Each call launches a new Python interpreter through campaign.py. The harness derives run.py in a temporary folder from the [prior probe](https://github.com/14cole/20261028_GRIM/blob/876793169bad078cf49594c46871fb395aac7e2d/src/run.py) with strict gating enabled and status-file writes removed. The first campaign measured three rounds for FIRST and one for SECOND. After the replay audit we added two more rounds per SECOND case with the same rotating order and initial reference. The scoring script requires exact matching of the replay output hashes in those extra rounds too. On another system, if a different worker assignment appears only during the extension, audit that path separately before scoring. The original job.py wraps the actual frequency task. Rotating order over Automatic, two and four workers. Explicit one is added when Automatic uses the pool. The serial control otherwise is the measured in-process Automatic call. A width is a requested maximum. Some frequencies may run in the parent.
- One sweep at a time on Debian 13 Linux x86-64. Intel Xeon Platinum 8573C, four CPU quota, 16 GiB cgroup, 5.5 GiB solve budget, RAM-backed scratch. Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. The shipped Linux libraries are used from the source tree. SHA-256 of libghost_far.so is 10f6f02dee62f943f3375be99eb6631632d930c93fd25695ab8cdf3846f62155, libghost_near.so is 38445ddcea6ad61bf5650aab851021f2048347e38ddef05eef54f2f03917b2ba, libghost_table.so is b8bb1a4af83f3208a0d6ab5a116d0a4125a165a9b90018efcbfc1631939b7fa3. No Windows, ordinary disk scratch or other process-count extrapolation. Host load and power state outside the container were uncontrolled.

## Interpretation

- Wall covers run_fresh including dispatch, startup, retries and final assembly of results. Cold includes child launch, imports, instrumentation, geometry setup and export. It does not measure GUI latency. First is time to the first callback. End gap is the interval between the final two callbacks. Drain is time between the final callback and return. These intervals are observed, not additive estimates of avoidable work. Operator, factorization, linear solve and RHS compression times are sums of delivered frequency profiles. They can overlap, and some stages are nested. Lost attempts are included in elapsed time. A memory deferral recorded outside the backend is counted separately.
- Memory is the maximum of periodically sampled sums across the process tree from Linux smaps_rollup, about every 250 ms. RSS can double-count shared pages. PSS apportions them. Private here is private resident clean plus dirty. Windows commit is a separate measure. Short peaks can be missed. Per-job high water is cumulative over the worker process lifetime.
- The first audit reconstructs each distinct CPU allocation per input and frequency. It used default Automatic in a fresh process with the full budget. Three shapes needed the observed tiled backend to match. replay.py uses the recorded delivered backend and CPU grant, explicitly invoking compression for those tiles. The unchanged reference hashes, corrected plans and raw first attempts are all retained. On a different machine inspect mismatches to determine the exact set to replay. A parent retry uses the parent grant. It computes a second, direct-RHS dense reference, verifies the mesh by node and element hash and checks every solution column from the replay by multiplication against that reference matrix. It matches complex field bytes of the reconstructed plans to the timed sweeps. Timed solution vectors are not archived. Aggregate channel errors use the peak of that frequency and polarization. Wrapped phase in degrees and magnitude in dB cover samples at or above −80 dB of that peak. Below this threshold the absolute peak-normalized complex error is recorded separately. Results refer to the same discretization. No claim of continuum accuracy or use as an analytic reference.
- No new measurement of commit, resident scratch peak, native per-function attribution, condition-estimator stage time, separate angular projection time, power or CPU seconds. The small dense study does not measure high-rank storage. The original mixed study has per-frequency compressed rank, storage and requests. Independent physical references, higher-order convergence, energy and reciprocity are outside this scheduling comparison.
- history.py checks the original hashes of three CSV files and recomputes time with just one outstanding worker from worker start and end events. That worker may use several CPU threads. Time while the parent alone is working is excluded. The recorded callback gap uses the last two completions and is a different metric. No historical time is mixed into a new score.


## Retrospective estimator

opportunity.py asks how much of the total solver time might be saved by choosing only among the three tested widths. It uses one median time per width for each of the 16 shapes, with equal request counts. The best observed choice uses hindsight. Selecting the minimum of three noisy times can exaggerate the gain. This is a bound on the recorded table only. The lowest-RSS comparison uses the same procedure with tree RSS. RSS figures in this estimator are changes per shape, never sums of memory across sequential requests.

A second diagnostic varies only the existing minimum cost cutoff. Above or at the cutoff, use the specified two- or four-worker timing. Below it use the observed serial Automatic timing. For each family held out, minimize total time over the other seven families at the observed planning scores and at the shipping cutoff. Break ties towards the higher cutoff and evaluate the selected rule on the omitted family only. The two-worker calculation assumes the four-worker planning score is available. It is a counterfactual, not the behavior of main. The sweep order, thresholds and choice logic in production are untouched.

## Measurement exceptions

All timed inputs, limits and numerical methods stayed fixed. The first attempt to log a two-worker backed case hit a missing success marker in the recorder after four memory deferrals. The interrupted three-way comparison was excluded. A separate diagnostic rerun reproduced all four deferrals. The recorder now requires that every such marker correspond exactly to a reported memory deferral. Starting with that shape the entire set of comparisons was run again. The first four complete shapes stayed in the first data file. Each timed run in the final dataset includes every retry or deferral it incurred. The first audit and the corrected replay are both preserved. The timing scripts never overlap a reference calculation. All outputs are aggregate records or digests.
