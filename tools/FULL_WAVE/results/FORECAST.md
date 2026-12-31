# Surface time estimate calibration

Linux x64, AMD EPYC 9V74 80-Core Processor, 4 threads. Replay the post-mesh prediction on the saved 100 inch rocket measurements. This is retrospective calibration. Preflight had already built the mesh, so compare predictions to reported wall seconds minus the mesh stage. The MiB columns are the original planning allowance and actual process peak. Timing calibration does not change memory checks or incorporate future optimizations.

The last column is the largest VV or HH dB change down to 40 dB below the control peak. The control is the named field file in each JSON record and varies by run. A dash means no comparison. The residual is the linear solve check, projected for compressed runs. For physical limitations and complete run commands see [PEC](ROCKET.md), [large PEC](LARGE_PEC.md), [loaded skin](COATING.md) and [projection work](SHARED.md).

| Record | GHz | Method | Old s | Revised s | Measured s | Revised / actual | Plan MiB | Peak MiB | Residual | Δ dB |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| [rocket_standard](rocket_standard.jsonl) | 1.5 | dense | 9.1 | 6.2 | 7.6 | 0.83 | 714 | 450 | 4.106e-12 | 1.963 |
| [rocket_standard](rocket_standard.jsonl) | 3 | dense | 165.7 | 61.0 | 67.3 | 0.91 | 3855 | 2941 | 2.692e-11 | 1.905 |
| [rocket_standard](rocket_standard.jsonl) | 4 | dense | 668.0 | 203.3 | 188.9 | 1.08 | 9223 | 7461 | 8.55e-11 | 1.826 |
| [rocket_reference](rocket_reference.jsonl) | 1.5 | hierarchical | 43.3 | 61.8 | 46.2 | 1.34 | 1361 | 790 | 3.056e-06 | 5.381 |
| [rocket_reference](rocket_reference.jsonl) | 3 | hierarchical | 486.8 | 573.8 | 620.6 | 0.92 | 5075 | 2517 | 4.904e-06 | 4.652 |
| [rocket_reference](rocket_reference.jsonl) | 4 | hierarchical | 1928.3 | 2019.1 | 1984.8 | 1.02 | 10612 | 5573 | 1.074e-05 | 2.455 |
| [shared_pec](shared_pec.jsonl) | 3 | axial | 57.2 | 37.5 | 48.1 | 0.78 | 1639 | 872 | 4.777e-06 | 0.0002542 |
| [shared_pec](shared_pec.jsonl) | 4 | axial | 143.2 | 81.4 | 69.1 | 1.18 | 2664 | 1428 | 5.66e-06 | 0.0001317 |
| [shared_loaded](shared_loaded.jsonl) | 3 | symmetric | 268.5 | 124.0 | 116.0 | 1.07 | 1634 | 960 | 1.609e-06 | 0.000273 |
| [loaded_dense](loaded_dense.jsonl) | 1.5 | dense | 15.9 | 9.6 | 12.5 | 0.77 | 979 | 572 | 3.68e-13 | – |
| [loaded_dense](loaded_dense.jsonl) | 3 | dense | 453.4 | 145.0 | 136.6 | 1.06 | 7282 | 5498 | 1.101e-12 | – |
| [loaded_standard](loaded_standard.jsonl) | 1.5 | symmetric | 37.0 | 22.2 | 28.2 | 0.78 | 953 | 441 | 1.25e-06 | 1.565 |
| [loaded_fine](loaded_fine.jsonl) | 1.5 | symmetric | 178.9 | 160.5 | 136.6 | 1.17 | 1966 | 869 | 1.144e-06 | 4.428 |
| [layer_survey](layer_survey.jsonl) | 1.5 | symmetric | 666.9 | 201.9 | 255.5 | 0.79 | 1887 | 1246 | 1.078e-05 | – |
| [rocket_10_spill](rocket_10_spill.jsonl) | 10 | hierarchical | 9056.4 | 3640.4 | 3561.0 | 1.02 | 10179 | 7605 | 8.505e-06 | – |
| [ax10](ax10.jsonl) | 10 | axial | 9056.4 | 3640.4 | 3290.7 | 1.11 | 8476 | 7483 | 1.154e-05 | 0.00029 |

Across these 16 records, median absolute fractional time error went from 69.1% to 14.1%. Maximum error went from 253.6% to 33.8%.

Reproduce with `python -m checks.forecast_report`. The coefficients are in `fullwave/forecast.py`. This calibration excludes cyclic, volume, hybrid, off-core dense and interior-constrained runs. Additional disk transfers, angle checks, fallback, slow or competing BLAS workers, high numerical ranks, many interfaces and difficult near pairs can all increase cost.
