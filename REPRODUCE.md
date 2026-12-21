# Reproduction on Linux

Use the root of a fresh checkout of this evidence branch as the working directory, plus an existing local GHOST checkout containing main at `9031e3af37857db4cd78c330b57722d0f03885a4`. Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1 and the shipped Linux kernels were used. The recorder reads process memory via Linux procfs. The heap diagnostic needs glibc. No external service is used. Run only after inspecting the sources.

## Check the published tables

```bash
sha256sum --check --quiet SHA256SUMS.txt
python3 -IB src/check.py
```

These checks verify files and recompute summaries from compact observations. They do not run the numerical solver. Do not overwrite the published tables when comparing new runs.

## Rebuild two disposable solver trees

Use a working copy of this kit for experiments. Point `REPO` at the local checkout and `P` at the absolute path of a Python interpreter with the dependencies above. Place the three extracted trees on executable storage. Set `TMPDIR` to RAM-backed scratch for the no-disk trials, with at least 4 GiB free for temporary audit matrices. Temp files are large. The original Linux host had a 4-core quota and about 16 GiB of memory.

```bash
export R=$(mktemp -d)
export TMPDIR=/dev/shm
source src/prepare.sh
source src/env.sh "$X"
( cd "$X" && "$P" -B -m unittest discover -s tests )
"$P" -B src/test_trial.py
```

`BASE` is the original product. `Q` adds only the [reviewed correction overlay](correction.patch). `X` adds [generation handling](consistency.patch) to Q. Setup checks the correction hash and regenerates the latter diff from [consistent.py](src/consistent.py). All three trees are independent. The solver code in the source checkout stays untouched.

For host identifiers, run `"$P" -B src/host.py` with G pointing to BASE. It lists available kernels, independent of which coefficients exercised them.

## Correctness and timing

Run the blocks sequentially. Every recorded method runs in a fresh interpreter. Correctness-only grids may run several at once. Time one process tree at a time. Scripts refuse most duplicate result names. Use clean output for a rerun.

```bash
bash src/initial.sh
bash src/generations.sh
bash src/target.sh
bash src/batch_time.sh
source src/env.sh "$Q"
"$P" -B src/cases.py audit 'q400 c768 s33 fine dual' 'dense R E' 2
"$P" -B src/cases.py audit big 'dense R E F L' 1
bash src/extra.sh
bash src/strength.sh
bash src/complete.sh
bash src/check_cost.sh
bash src/resonance.sh
bash src/triage.sh
bash src/resonance.sh timed
bash src/fit_cost.sh
bash src/throughput.sh
bash src/bench.sh
bash src/audit_sweep.sh
```

The last script starts with the reverse-order replicates in `repeat.sh`. The capture pass uses a disposable directory per sweep under TMPDIR. Clean up those directories after checking the results. Use a real disk for a separate portability control and note the scratch policy. It can materially change the fallback counts. The first diagnostic pilot, concurrent numerical audits and test-suite durations are excluded from sweep timing. Rejection and retry costs are included in wall time. Memory sampling at 250 ms can miss short peaks.

For comparing older controls, `PRIOR` is the root of the [previous evidence tree](https://github.com/14cole/20261028_GRIM/tree/876793169bad078cf49594c46871fb395aac7e2d). In a separate working copy, generate comparison tables using

```bash
"$P" -B src/report.py gen contrast timing sweeps
"$P" -B src/exceptions.py
"$P" -B src/context.py "$PRIOR"
```

The last command checks the old table hash and rejects different dense digests or a different digest on a repeated fit. On other platforms generate new controls using `cases.py` and fresh output. Avoid combining measurements from different BLAS builds. Do not assume that seed 101 will select the most important row elsewhere. The directed test discovers a local row and tries seeds in increasing order. If that draw changes no operator, report that result. The two injected runs give explicit transition coverage independently.

## Measurements

- [version.py](src/version.py) captures each batch before projection, retains the last complete 361-column sweep of each polarization and checks both against a same-mesh dense matrix. The optional injected value changes one sampled check to 2e−12. All subsequent refitting, inverse construction, projection and validation are genuine. Timed runs skip matrix capture. Diagnostic call counts include work later discarded.
- [sample.py](src/sample.py) generates the two interfaces and materials, records residual components against the same RHS and uses the same normalization for their individual contributions. Norms and maxima need not add. [series.py](src/series.py) matches fields and scaled normal derivatives on two circular boundaries and checks modal cutoffs 32 and 48. This is a discretization check on one family.
- [job.py](src/job.py) records reservations and copy checks in workers. [slack.py](src/slack.py) allocates some spare room before dispatch. The Linux trim arm calls malloc_trim only after a failed capacity test and repeats that test. It keeps the guard authoritative. [capture.py](src/capture.py) saves candidate currents for separate [dense validation](src/validate.py). Only final returned batches count. Timestamp and memory measurements from these capture runs are excluded from benchmark summaries.
- Physical backward error is the maximum residual magnitude divided by the matrix infinity norm times the current infinity norm plus the excitation infinity norm. The scaled check uses the solver's equilibrated norms on the dense reference. Complex differences use the reference peak separately by polarization and frequency. dB and wrapped phase apply at or above −80 dB. We retain absolute peak-normalized differences below that level. The proposed 0.00001 dB and 0.00001 degree criteria remain investigational.
