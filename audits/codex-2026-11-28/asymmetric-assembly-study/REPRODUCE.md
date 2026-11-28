# Reproducing the asymmetric GHOST experiments

The production checkout for the experiment is `fd73eb9dfc51f7397d8b809b912cf538a0efa3a3` in `14cole/20261028_GRIM`. This is the head of PR #8 during the runs. SHA checks in `cross-checks/sources.json` match GitHub's blob identities for all five listed production modules. The only trial logic is in the research drivers. [Production revision](https://github.com/14cole/20261028_GRIM/commit/fd73eb9dfc51f7397d8b809b912cf538a0efa3a3)

Extract `EVIDENCE.tar.xz` to an empty directory, set `CHECKOUT` to the absolute path to the production checkout, and use a Python environment with the project's dependencies. The original runs used Linux with the distributed native libraries. CPU affinity masks in the examples are specific to that host. The archive includes per-run records and raw output so the comparison scripts can also be run without repeating the solves.

## Two-core scheduling, entry reuse and angle-batch memory studies

The scripts and exact geometries are in `scheduling/`, `sample-reuse/` and `dense/`. Their report and reproduction notes are `scheduling/REPORT.md`, `sample-reuse/README.md` and `dense/README.md`. Choose fresh output names, or move the corresponding captured results directory aside before replaying a batch that uses the original names. Original result records are intentionally protected from overwrite by several drivers. The two-core scheduler timing used fresh processes in opposite orders on its two fixtures. Some single-core controls for the other studies ran concurrently on separate CPUs of the same four-core quota.

## Four-core certified cambered airfoil

The benchmark added a smooth vertical camber to the source airfoil while preserving the horizontal extent, segment connectivity, thickness at each station and all material properties. Its maximum displacement is about 0.21 inch. Each 10 GHz job used Automatic, Standard certification, one frequency, 0–359° in one-degree steps, both polarizations and four CPU threads. Run from the archive's `certified/` directory. For the timing sequence use separate, otherwise idle cores. In fresh output directories:

```sh
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1
python make_camber.py "$CHECKOUT/airfoil.geo" cambered.geo
taskset -c 0-3 python run.py "$CHECKOUT" repeat_base_trace reference --trace
taskset -c 0-3 python run.py "$CHECKOUT" repeat_ready_trace ready --trace
taskset -c 0-3 python run.py "$CHECKOUT" repeat_ready_clean ready
taskset -c 0-3 python run.py "$CHECKOUT" repeat_rhs_clean rhs
taskset -c 0-3 python run.py "$CHECKOUT" repeat_base_clean reference
taskset -c 0-3 python run.py "$CHECKOUT" repeat_base_clean2 reference
taskset -c 0-3 python run.py "$CHECKOUT" repeat_rhs_clean2 rhs
python compare.py
```

`compare.py` uses the recorded `base_trace` for its full-field reference. All input files have geometry hashes. Each export is reopened during the run and its amplitudes are compared against the recovery records. The reported clock includes parsing, fresh solving, certification, export and readback, and excludes interpreter startup and writing research logs. RAM is the Linux process lifetime high-water mark. Timing scopes inside the solver can overlap.

## Independent checks

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python cross-checks/verify_rhs_work.py "$CHECKOUT"
python cross-checks/replay_queue.py scheduling/results/layer_at.json scheduling/results/bean_at.json certified/base_trace/trace.json
```

The first command exercises the actual Dense solver on strided, read-only and zero columns, a basis restart, previously retained vectors, a rejected batch, a sampled basis and a nonfinite input. It compares the complete solution hashes and compression diagnostics, and evaluates residuals against the original complex matrix. The second command replays recorded far-task durations with fixed costs. Its theoretical minimum ignores task-launch, memory, and shared-resource effects and assumes the measured per-task costs remain fixed.

The optional `empty-basis.patch` applies against the pinned repository with `git apply`. The study verified `git apply --check` on the original CRLF source. The in-process driver is sufficient to reproduce all trial measurements.
