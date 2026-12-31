# Common finned-body comparison

Linux x64, AMD EPYC 9V74 80-Core Processor, 4 threads, 360 azimuths, zero elevation. The GRIM assembly rocket is scaled to 100 inches. These are measured end-to-end solver times and process high-water marks. Each solve has its own process. Some early timings overlapped short tests and builds. See LOG.md for provenance.

**These errors measure agreement with a finer full-wave mesh.** No exact or measured field is available for this rocket. Similar errors can persist on both meshes. Count each VV and HH sample separately. The floor is 40 dB below the joint peak of the finer mesh at that frequency. The [miss list](rocket_misses.csv) includes every magnitude difference over 3 dB, even below the floor.

| GHz | Solve | Currents | s | MiB | Speedup | Through floor | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak worst dB | Max complex / peak |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | Baseline | 11343 | 45.11 | 1300.7 | 1.00× | 714 | 94.26% | 3 | 5.381 | 6 | 2 | 10.893 | 0.01231 |
| 1.5 | Survey | 6636 | 4.58 | 359.0 | 9.84× | 714 | 92.72% | 4 | 3.885 | 6 | 4 | 4.908 | 0.0174 |
| 1.5 | Standard | 10248 | 8.16 | 450.1 | 5.53× | 714 | 95.80% | 0 | 1.963 | 6 | 0 | 2.863 | 0.007846 |
| 3 | Baseline | 24156 | 304.54 | 5169.6 | 1.00× | 648 | 79.48% | 6 | 4.036 | 72 | 26 | 13.312 | 0.01095 |
| 3 | Survey | 24768 | 31.83 | 1680.4 | 9.57× | 648 | 87.35% | 4 | 3.749 | 72 | 20 | 15.393 | 0.007645 |
| 3 | Standard | 34248 | 69.11 | 2940.8 | 4.41× | 648 | 97.84% | 0 | 1.905 | 72 | 8 | 9.701 | 0.003479 |
| 4 | Baseline | 35343 | 965.55 | 10417.4 | 1.00× | 512 | 89.84% | 4 | 4.104 | 208 | 43 | 13.232 | 0.007741 |
| 4 | Survey | 37512 | 83.50 | 1560.7 | 11.56× | 512 | 95.31% | 0 | 2.171 | 208 | 34 | 5.967 | 0.005111 |
| 4 | Standard | 56928 | 192.45 | 7461.4 | 5.02× | 512 | 98.05% | 0 | 1.826 | 208 | 4 | 3.910 | 0.002692 |

## Common finer meshes

The comparison used spacing 0.132, grading 0.55, fine quadrature and hierarchical tolerance 5e−6. The last column is a signed projection test of the linear residual. The absolute scattering error of the reference itself is unknown.

| GHz | Currents | s | MiB | Projected residual |
|---:|---:|---:|---:|---:|
| 1.5 | 19428 | 47.35 | 789.8 | 3.056e-06 |
| 3 | 61260 | 623.94 | 2517.2 | 4.904e-06 |
| 4 | 114948 | 1991.79 | 5572.7 | 1.074e-05 |

Survey is the early dense orbit-reduced run at 1.5 GHz, mixed dense run at 3 GHz and streamed hierarchical run at 4 GHz. Those development stages used the same survey profile. The baseline is the other branch pinned in checks/baseline.py. Standard is the same public default on all three frequencies at commit 4e6a365.

See [the finer control experiment](EDGES.md) before interpreting the 1.5 GHz results. Two HH returns that were weak here rose into the scored band. The standard mesh missed each by over 4 dB against that control.

Regenerate the table from stored scores with

```text
python -m checks.rocket_report results/standard_agreement.jsonl
```
