# Isolated comparison on the finned body

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. Launch each job in a fresh process and run only one solver at a time. Wall seconds include remeshing, assembly, factorization and field evaluation. Exclude imports, loading the test mesh and writing the comparison arrays. Peak memory is process RSS in MiB. Both harnesses include their final error calculation in the wall time. The comparison uses the 100 inch GRIM assembly rocket, 360 azimuths at zero elevation. The two solvers choose their own meshes. The external dense solver uses its default sizing at `9f3ea0a0147df0587cea2e44eb8eae80a0510d09`. Fins uses `fin_refine` with each listed algorithm. Standard uses the defaults at `adbd234`, before any automatic rim refinement. The original automatic choice of factor depended on available RAM. The harness now pins the historical factors for repeatability.

**Physical error remains unknown.** Use the smaller edge control from [EDGES.md](EDGES.md) at 1.5 GHz, and the fine [common controls](ROCKET.md) at 3 and 4 GHz. Their own errors may be correlated with the solver. The fin settings were informed by this body. Score each VV and HH value separately. Split weak samples below −40 dB relative to the joint reference peak at this frequency. The true in-plane cross channels vanish by symmetry. Retain the [raw complex fields](matched_fields.csv) and [all co-polar changes above 1 dB](matched_misses.csv), including weak values. The last two pairs of CSV columns are VH and HV for FULL_WAVE. The external solver supplies a single cross channel.

Show a speed ratio only for a run at least as accurate as the baseline on all five magnitude criteria and the peak-normalized complex error. The magnitude criteria are the percentage through the floor within 1 dB, the count over 3 dB and the worst change, with the last two also evaluated below the floor. A dash indicates a failed criterion. The complex error column also includes phase. ΔF is the largest complex difference divided by the reference peak. A better maximum does not imply a better value at every individual angle.

| GHz | Method | Unknowns | Wall s | MiB | Speed ratio | Through floor | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | External dense | 11,343 | 42.25 | 1333.8 | 1.00× | 716 | 92.18% | 9 | 12.2510 | 4 | 0 | 2.9503 | 0.01489 |
| 1.5 | Standard | 10,248 | 6.40 | 410.8 | 6.61× | 716 | 93.30% | 2 | 4.2208 | 4 | 0 | 1.8020 | 0.01071 |
| 1.5 | Fins auto | 14,544 | 8.26 | 679.3 | 5.12× | 716 | 99.44% | 0 | 1.3212 | 4 | 0 | 1.1459 | 0.004358 |
| 1.5 | Fins axial | 14,544 | 9.69 | 410.0 | 4.36× | 716 | 99.44% | 0 | 1.3212 | 4 | 0 | 1.1458 | 0.004358 |
| 3 | External dense | 24,156 | 265.92 | 5162.1 | 1.00× | 648 | 79.48% | 6 | 4.0364 | 72 | 26 | 13.3121 | 0.01095 |
| 3 | Standard | 34,248 | 39.03 | 2945.3 | 6.81× | 648 | 97.84% | 0 | 1.9046 | 72 | 8 | 9.7007 | 0.003479 |
| 3 | Fins auto | 44,796 | 89.79 | 4774.1 | 2.96× | 648 | 99.69% | 0 | 1.2842 | 72 | 0 | 2.4571 | 0.003077 |
| 3 | Fins axial | 44,796 | 67.04 | 1775.6 | 3.97× | 648 | 99.69% | 0 | 1.2844 | 72 | 0 | 2.4584 | 0.003077 |
| 4 | External dense | 35,343 | 761.04 | 10476.9 | 1.00× | 512 | 89.84% | 4 | 4.1043 | 208 | 43 | 13.2320 | 0.007741 |
| 4 | Standard | 56,928 | 125.61 | 7462.7 | 6.06× | 512 | 98.05% | 0 | 1.8263 | 208 | 4 | 3.9099 | 0.002692 |
| 4 | Fins auto | 78,972 | 135.89 | 3217.7 | 5.60× | 512 | 100.00% | 0 | 0.7763 | 208 | 4 | 3.0784 | 0.001416 |
| 4 | Fins axial | 78,972 | 116.26 | 3454.3 | 6.55× | 512 | 100.00% | 0 | 0.7762 | 208 | 4 | 3.0786 | 0.001416 |

## Where the time went

All entries are wall seconds for portions of the runs above, with the same hardware, process peaks and error measurements. Fill means direct integration in FULL_WAVE. Reduce and compress also includes range interpolation and early merges. Solve and fields includes excitation, selection, expansion, radiation and residual checks. The external solver exposes a combined fields stage. Other includes setup, monitoring and any timing overlap.

| GHz | Method | Mesh | Fill | Reduce and compress | Factor | Solve and fields | Other |
|---:|:---|---:|---:|---:|---:|---:|---:|
| 1.5 | External dense | 0.98 | 12.98 | 0.00 | 21.34 | 6.95 | 0.00 |
| 1.5 | Standard | 0.58 | 1.50 | 0.14 | 1.49 | 1.99 | 0.70 |
| 1.5 | Fins auto | 0.75 | 2.69 | 0.32 | 2.02 | 1.91 | 0.56 |
| 1.5 | Fins axial | 1.09 | 3.82 | 1.30 | 1.03 | 1.52 | 0.93 |
| 3 | External dense | 2.48 | 62.33 | 0.00 | 183.32 | 17.78 | 0.00 |
| 3 | Standard | 2.04 | 10.01 | 1.36 | 15.59 | 9.11 | 0.92 |
| 3 | Fins auto | 2.48 | 23.05 | 2.99 | 43.17 | 16.84 | 1.27 |
| 3 | Fins axial | 2.72 | 26.89 | 17.13 | 13.04 | 6.23 | 1.03 |
| 4 | External dense | 4.05 | 138.73 | 0.00 | 579.38 | 38.89 | 0.00 |
| 4 | Standard | 3.73 | 26.19 | 3.68 | 66.75 | 24.09 | 1.17 |
| 4 | Fins auto | 5.23 | 63.30 | 36.58 | 20.91 | 8.37 | 1.50 |
| 4 | Fins axial | 4.28 | 46.73 | 30.42 | 23.94 | 8.29 | 2.60 |

## Diagnostics and worst locations

The maximum interior field is normalized to the incident field. The compressed methods evaluate residuals on a signed projection. The dense solver checks the uncompressed matrix. The external harness records neither diagnostic.

| GHz | Method | Algorithm | Worst through floor | Weak worst | Cross leak m | Residual | Interior | Alerts |
|---:|:---|:---|:---|:---|---:|---:|---:|:---|
| 1.5 | External dense | external | 294° HH | 308° HH | 0.0003161 | – | – | – |
| 1.5 | Standard | dense | 246° HH | 313° HH | 4.009e-16 | 4.004e-12 | 0.03748 | – |
| 1.5 | Fins auto | dense | 46° HH | 308° HH | 3.734e-16 | 4.849e-12 | 0.02625 | – |
| 1.5 | Fins axial | axial | 46° HH | 308° HH | 3.734e-16 | 3.749e-06 | 0.02625 | – |
| 3 | External dense | external | 42° VV | 49° HH | 0.0005836 | – | – | – |
| 3 | Standard | dense | 42° VV | 49° HH | 8.037e-16 | 2.594e-11 | 0.08705 | – |
| 3 | Fins auto | dense | 42° VV | 49° HH | 7.898e-16 | 3.333e-11 | 0.1026 | – |
| 3 | Fins axial | axial | 42° VV | 49° HH | 7.898e-16 | 6.389e-06 | 0.1026 | – |
| 4 | External dense | external | 102° HH | 50° VV | 0.0008894 | – | – | – |
| 4 | Standard | dense | 78° HH | 82° HH | 1.333e-15 | 8.641e-11 | 0.09282 | – |
| 4 | Fins auto | hierarchical | 259° HH | 121° VV | 9.75e-16 | 6.439e-06 | 0.08078 | – |
| 4 | Fins axial | axial | 259° HH | 121° VV | 9.75e-16 | 6.055e-06 | 0.08077 | – |

## Reproduce from tools/FULL_WAVE

Use the pinned external source as in [METHOD.md](../METHOD.md). The controls are generated before timing the comparison. Use Bash. With the archived fields and the JSON lines files, run the last command without `--collect` to rescore without the external dependency or any solver run.

```bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.rocket_suite run ref --ghz 3 4 --reference none >scratch/matched-ref.jsonl
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.edge_trial control --reference '' >scratch/matched-edge.jsonl
python -m checks.matched --ghz 1.5 3 4 --methods standard axial fins baseline >results/matched.jsonl
python -m checks.matched_report --collect results/matched.jsonl
```
