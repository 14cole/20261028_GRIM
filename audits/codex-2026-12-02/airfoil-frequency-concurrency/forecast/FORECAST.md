# Airfoil desktop scheduler forecasts

The forecast harness uses the Solver tab's file parser, standard monostatic request builder, worker argument builder and setup preflight. It enters the same full-sweep preparation and sizing scopes as the GUI and calls compute_parallel with recovery enabled. The file defines no fixed mesh reference in this request. Per-frequency selection therefore sizes each frequency independently. Recovery workers would return completion records to the parent. The harness stops at pool construction.

The CPU and memory probes are replaced with the listed usable physical CPU counts and effective solver budgets. For each memory budget in GiB the solver sees the corresponding available RAM divided by its 0.90 headroom factor (for example, 16 GiB effective corresponds to 17.78 GiB available). Installed machine RAM is never used as the budget. Every real geometry mesh forecast runs through the repository's Automatic selection, with both polarizations and both comparison meshes. The cache retains numerical resource records between scenarios and the selector reprices each record under the current scenario. Each frequency record gives estimated peak GiB by backend and the selected numerical reservation, including the margin. Pool interpreters consume an additional 0.5 GiB per reserved slot.

Use a Python environment with GHOST GUI dependencies, including PySide6 (on releases that support PySide2 it is also accepted). Set BASELINE and CANDIDATE to the two checkouts. From this directory run:

```sh
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python forecast.py "$BASELINE" main.json
python forecast.py "$CANDIDATE" candidate.json
python analyze.py main.json main-overlap.json
python analyze.py candidate.json candidate-overlap.json
```

The initial frequency set comes from the scheduler's descending cost order and RAM fit. The overlap analyzer enumerates every possible nonempty subset of active jobs finishing at each scheduler poll, without elapsed-time or failure assumptions beyond every admitted job eventually succeeding. Its minimum and maximum are bounds on the peak simultaneous submitted jobs for the respective scenario. They are unrelated to the instantaneous number of BLAS threads or to observed timing. The separate complete numerical sweeps supply observed PID overlap, peak RSS, field coefficients and wall time.
