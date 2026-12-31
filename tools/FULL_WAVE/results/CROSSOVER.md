# Dense and axial factor crossover

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. Each row uses a new process with no other solver sharing the host. Wall and CPU seconds include mesh preparation and the complete sweep. Peak RSS includes reference loading and scoring.

Use 360 monostatic azimuths in the equatorial plane for the finned rocket and at 13° elevation for the two wedges. The first wedge has two mirror planes. The offset wedge has a shifted nose with two additional vertex changes. The [shapes and commands](../checks/crossover.py) specify the exact meshes and solver options. The dense solution on the same mesh is the algebraic reference. It uses mixed precision with residual checks where the factor is large enough. None of these tests has known physical truth. For the separate comparison of discretizations see [MATCHED.md](MATCHED.md).

Evaluate all four channels. Reference magnitudes below 1e−12 of peak are reported as numerical zeros. Through-floor measurements include −40 dB from the reference peak. ΔF / peak measures the largest complex change among nonzero reference samples. Each weak value is scored separately. Any changes above 1 dB appear in the JSON records. Speed ratios use the dense run of the same problem.

| Shape | GHz | Solver | Currents | Max sector | Effective size | Wall s | CPU s | MiB | Speed | Worst dB | Weak worst dB | ΔF / peak | Zero leak m | Residual |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rocket | 2 | dense | 23,136 | 5,784 | 4,344 | 28.79 | 100.37 | 1490.2 | 1.000× | 0 | 0 | 0 | 4.66e-16 | 1.878e-11 |
| rocket | 2 | axial | 23,136 | 5,784 | 4,344 | 31.62 | 108.20 | 764.4 | 0.911× | 0.0001418 | 0.000437 | 4.216e-07 | 4.66e-16 | 4.152e-06 |
| rocket | 2.5 | dense | 33,696 | 8,424 | 6,323 | 65.21 | 231.41 | 2855.6 | 1.000× | 0 | 0 | 0 | 7.94e-16 | 4.105e-11 |
| rocket | 2.5 | axial | 33,696 | 8,424 | 6,323 | 46.42 | 157.53 | 1247.8 | 1.405× | 0.0001939 | 0.000414 | 3.643e-07 | 7.94e-16 | 7.062e-06 |
| offset | 2.1 | dense | 4,734 | 4,734 | 4,734 | 10.85 | 36.57 | 728.0 | 1.000× | 0 | 0 | 0 | 0 | 1.368e-11 |
| offset | 2.1 | axial | 4,734 | 4,734 | 4,734 | 9.29 | 30.87 | 346.2 | 1.168× | 0.0002229 | 0.001673 | 6.19e-07 | 0 | 3.196e-06 |
| offset | 2.7 | dense | 7,263 | 7,263 | 7,263 | 21.83 | 77.43 | 1535.9 | 1.000× | 0 | 0 | 0 | 0 | 8.604e-11 |
| offset | 2.7 | axial | 7,263 | 7,263 | 7,263 | 15.77 | 53.99 | 622.0 | 1.384× | 0.000168 | 0.002291 | 4.223e-07 | 0 | 3.18e-06 |
| offset | 3.5 | dense | 11,481 | 11,481 | 11,481 | 54.28 | 202.46 | 3613.2 | 1.000× | 0 | 0 | 0 | 0 | 1.569e-11 |
| offset | 3.5 | axial | 11,481 | 11,481 | 11,481 | 44.67 | 158.60 | 1204.2 | 1.215× | 0.0002624 | 0.004113 | 5.959e-07 | 0 | 4.779e-06 |
| wedge | 4.4 | dense | 20,352 | 5,248 | 5,093 | 34.17 | 122.77 | 2217.3 | 1.000× | 0 | 0 | 0 | 8.74e-17 | 4.034e-12 |
| wedge | 4.4 | axial | 20,352 | 5,248 | 5,093 | 20.61 | 72.46 | 769.3 | 1.658× | 0.0002816 | 0.0031 | 4.64e-07 | 8.74e-17 | 8.445e-06 |
| wedge | 5.5 | dense | 29,196 | 7,609 | 7,312 | 67.37 | 246.22 | 4253.8 | 1.000× | 0 | 0 | 0 | 5.38e-17 | 8.13e-12 |
| wedge | 5.5 | axial | 29,196 | 7,609 | 7,312 | 36.39 | 128.82 | 1201.0 | 1.852× | 0.000327 | 0.00562 | 5.96e-07 | 5.38e-17 | 8.09e-06 |
| wedge | 6.4 | dense | 38,004 | 9,813 | 9,511 | 119.42 | 448.18 | 6957.5 | 1.000× | 0 | 0 | 0 | 3.75e-17 | 7.203e-12 |
| wedge | 6.4 | axial | 38,004 | 9,813 | 9,511 | 60.75 | 216.66 | 1683.0 | 1.966× | 0.0005614 | 0.005895 | 9.056e-07 | 3.75e-17 | 9.578e-06 |

Effective size is the sum of cubed sector sizes divided by the sum of their squares. It compares the scaling of dense factor work with assembly. Axial interpolation depends on the distribution of sources along the body, and low-rank work depends on the local aspect ratio. No single threshold can be exact across platforms.

## Automatic choice

For these long bodies all symmetry operations leave the long axis unchanged. The automatic rule chooses axial from an effective size of 6,000, if the largest sector splits into at least four leaves. Use the rule in [forecast.py](../fullwave/forecast.py). The rocket and offset cases informed the decision. The cutoff was recorded in LOG.md before the first mirrored wedge result. Replay both alternatives on the held-out wedge without tuning the rule to that shape. The loss column gives time above the faster measured run divided by its time. The two plan columns show the forecast and actual wall seconds after meshing, on the same machine as the rows above. The individual preflight cost is a rough guide.

| Shape | GHz | Effective size | Rule | Faster | Loss | Dense plan / s | Axial plan / s |
|:---|---:|---:|:---|:---|---:|---:|---:|
| rocket | 2 | 4,344 | dense | dense | 0.0% | 26.3 / 27.2 | 33.2 / 30.3 |
| rocket | 2.5 | 6,323 | axial | axial | 0.0% | 58.7 / 63.2 | 66.6 / 44.3 |
| offset | 2.1 | 4,734 | dense | axial | 16.8% | 11.0 / 10.2 | 13.1 / 8.7 |
| offset | 2.7 | 7,263 | axial | axial | 0.0% | 26.1 / 20.9 | 27.8 / 14.9 |
| offset | 3.5 | 11,481 | axial | axial | 0.0% | 76.6 / 53.0 | 68.1 / 43.6 |
| wedge | 4.4 | 5,093 | dense | axial | 65.8% | 40.2 / 32.5 | 49.0 / 19.4 |
| wedge | 5.5 | 7,312 | axial | axial | 0.0% | 91.1 / 64.9 | 97.7 / 34.1 |
| wedge | 6.4 | 9,511 | axial | axial | 0.0% | 170.2 / 117.2 | 161.9 / 58.6 |

Median absolute time forecast error was 44.9%, maximum 186.5%. The original [calibration](FORECAST.md) included measurements recorded while other work was running.

## Where time was spent

All times below are wall seconds within the same runs above. Compression includes recompression during assembly. The factor column includes subsequent merges.

| Shape | GHz | Solver | Integrated / full | Mesh | Assembly | Reduction | Interpolation | Compression | Factor | Solve |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| rocket | 2 | dense | – | 1.62 | 8.78 | 1.10 | 0.00 | 0.00 | 9.79 | 1.62 |
| rocket | 2 | axial | 0.796 | 1.28 | 11.36 | 2.64 | 1.16 | 6.08 | 4.27 | 0.70 |
| rocket | 2.5 | dense | – | 2.05 | 18.41 | 3.20 | 0.00 | 0.00 | 25.84 | 3.55 |
| rocket | 2.5 | axial | 0.730 | 2.15 | 17.62 | 5.48 | 1.91 | 8.91 | 4.06 | 1.11 |
| offset | 2.1 | dense | – | 0.68 | 5.90 | 0.00 | 0.00 | 0.00 | 2.50 | 0.42 |
| offset | 2.1 | axial | 1.000 | 0.59 | 4.32 | 0.25 | 0.01 | 2.32 | 0.85 | 0.32 |
| offset | 2.7 | dense | – | 0.98 | 9.25 | 0.00 | 0.00 | 0.00 | 6.61 | 1.32 |
| offset | 2.7 | axial | 0.839 | 0.87 | 7.83 | 0.41 | 0.01 | 1.87 | 1.93 | 0.39 |
| offset | 3.5 | dense | – | 1.24 | 16.46 | 0.00 | 0.00 | 0.00 | 26.11 | 2.86 |
| offset | 3.5 | axial | 0.757 | 1.07 | 19.48 | 1.27 | 5.00 | 8.13 | 6.97 | 0.92 |
| wedge | 4.4 | dense | – | 1.69 | 10.88 | 1.03 | 0.00 | 0.00 | 12.47 | 2.03 |
| wedge | 4.4 | axial | 0.648 | 1.20 | 9.07 | 1.28 | 1.92 | 1.56 | 2.45 | 0.90 |
| wedge | 5.5 | dense | – | 2.52 | 20.96 | 1.49 | 0.00 | 0.00 | 26.69 | 3.64 |
| wedge | 5.5 | axial | 0.609 | 2.28 | 14.92 | 2.22 | 3.73 | 3.66 | 5.18 | 1.51 |
| wedge | 6.4 | dense | – | 2.23 | 29.24 | 2.41 | 0.00 | 0.00 | 58.22 | 8.09 |
| wedge | 6.4 | axial | 0.588 | 2.18 | 25.92 | 3.71 | 5.03 | 10.65 | 7.39 | 1.98 |


## Reproduce from tools/FULL_WAVE

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.crossover rocket 2.0 dense --tag dense --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover rocket 2.0 axial --tag axial --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover rocket 2.5 dense --tag dense --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover rocket 2.5 axial --tag axial --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover offset 2.1 dense --tag dense --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover offset 2.1 axial --tag axial --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover offset 2.7 dense --tag dense --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover offset 2.7 axial --tag axial --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover offset 3.5 dense --tag dense --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover offset 3.5 axial --tag axial --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover wedge 4.4 dense --tag dense --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover wedge 4.4 axial --tag axial --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover wedge 5.5 dense --tag dense --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover wedge 5.5 axial --tag axial --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover wedge 6.4 dense --tag dense --leaf 1280 --quality standard --rims || exit
  python -m checks.crossover wedge 6.4 axial --tag axial --leaf 1280 --quality standard --rims || exit
) >results/crossover.jsonl
python -m checks.crossover_report results/crossover.jsonl
~~~
