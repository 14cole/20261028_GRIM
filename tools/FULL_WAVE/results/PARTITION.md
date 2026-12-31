# Two lossy materials meeting on a disk

At 1.2 GHz, compare a direct surface solve and an independent Cartesian volume discretization of the same polygonal cylinder. See [the geometry and material constants](../checks/ghost_compare.py) under partition. GHOST requires a metal core here, so use fine cyclic transmission fields as a **numerical comparison**, without a known exact solution. Score every VV and HH at 15° intervals including the two end views. Use a joint peak and a −40 dB cutoff. See [all individual changes](partition_errors.csv) including weak views.

Linux x64 on AMD EPYC 9V74 80-Core Processor, 1 thread. Each row with a runtime is a fresh process. Other benchmarks used the CPU concurrently. Individual-grid seconds include geometry and the complete sweep. Extrapolation rows use the two saved fields and require both solves. Each volume solve emitted warnings.

| Run | Unknowns | s | MiB | Through floor | Within 1 dB | >3 dB | Worst dB | Polar angle and channel | Weak | Weak >3 | Weak worst dB | Complex / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|
| standard | 20016 | 28.51 | 317.4 | 26 | 100.00% | 0 | 0.0461 | 30° HH | 0 | 0 | 0.0000 | 0.00031787 |
| V14 | 5796 | 16.26 | 69.9 | 26 | 38.46% | 5 | 13.3009 | 30° HH | 0 | 0 | 0.0000 | 0.16585 |
| V20 | 16440 | 18.51 | 81.6 | 26 | 65.38% | 4 | 7.7618 | 30° HH | 0 | 0 | 0.0000 | 0.11556 |
| V28 | 43008 | 41.06 | 117.8 | 26 | 84.62% | 0 | 2.2035 | 15° HH | 0 | 0 | 0.0000 | 0.057799 |
| V40 | 122160 | 215.40 | 210.6 | 26 | 92.31% | 1 | 10.7634 | 30° HH | 0 | 0 | 0.0000 | 0.031427 |
| V56 | 326928 | 348.85 | 472.3 | 26 | 96.15% | 1 | 8.4608 | 30° HH | 0 | 0 | 0.0000 | 0.022786 |
| 14 to 20, order 1 | – | – | – | 26 | 65.38% | 1 | 8.8350 | 30° HH | 0 | 0 | 0.0000 | 0.07275 |
| 14 to 20, order 2 | – | – | – | 26 | 92.31% | 1 | 5.5082 | 30° HH | 0 | 0 | 0.0000 | 0.068193 |
| 20 to 28, order 1 | – | – | – | 26 | 76.92% | 1 | 9.2912 | 30° HH | 0 | 0 | 0.0000 | 0.091558 |
| 20 to 28, order 2 | – | – | – | 26 | 96.15% | 0 | 2.5987 | 30° HH | 0 | 0 | 0.0000 | 0.009879 |
| 28 to 40, order 1 | – | – | – | 26 | 92.31% | 1 | 4.5189 | 30° HH | 0 | 0 | 0.0000 | 0.036198 |
| 28 to 40, order 2 | – | – | – | 26 | 96.15% | 1 | 3.7216 | 30° HH | 0 | 0 | 0.0000 | 0.012169 |
| 40 to 56, order 1 | – | – | – | 26 | 96.15% | 0 | 1.5982 | 30° HH | 0 | 0 | 0.0000 | 0.0088814 |
| 40 to 56, order 2 | – | – | – | 26 | 96.15% | 1 | 3.1468 | 30° HH | 0 | 0 | 0.0000 | 0.014138 |

The fine surface reference used 28224 currents, 66.99 s and 480.0 MiB. Its relative linear residual was 8.777e-15. Its maximum difference from standard was 0.0461 dB above the cutoff. Both surface solves used 72 sides. The volume labels give cells across the longest dimension. Extrapolate complex F linearly in cell width (order 1) or its square (order 2). These are sensitivity checks using all adjacent pairs. The formal boundary order is uncertain.

## Reproduce from tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m checks.partition surface --high > results/partition.jsonl
python -m checks.partition standard --reference surface >> results/partition.jsonl
python -m checks.partition V14 --cells 14 --reference surface >> results/partition.jsonl
python -m checks.partition V20 --cells 20 --reference surface >> results/partition.jsonl
python -m checks.partition V28 --cells 28 --reference surface >> results/partition.jsonl
python -m checks.partition V40 --cells 40 --reference surface > results/partition_large.jsonl
python -m checks.partition V56 --cells 56 --reference surface >> results/partition_large.jsonl
python -m checks.partition_report results/partition.jsonl results/partition_large.jsonl
```
