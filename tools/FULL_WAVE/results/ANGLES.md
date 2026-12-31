# Interpolation on arbitrary surfaces

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 thread, 0.71 GHz. Run concurrently with the axial sweep. Timings can vary with contention. Each row uses two fresh processes. Wall time and CPU seconds include geometry, assembly, all polarizations, probes, factorization and field reconstruction. The process peak includes scoring. The reference is a solve on the same mesh at every requested direction, including exact symmetry reduction. This isolates angular errors. It does not estimate the physical error of either solution.

Use 1440 azimuths at 16 degrees elevation on a translated box. Move one vertex and rotate for the asymmetric case. The magnetic case has complex relative permittivity and permeability. The loaded case uses a rotated impedance skin at two azimuths with irregular elevations. The bistatic case has a fixed transmitter and rotated target. Pairs in the table are direct / interpolated. Compare all four channels.

| Model | Currents | Independent looks | Wall s | CPU s | Peak MiB | Worst dB to −40 | Worst weaker dB | Complex error / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| asymmetric | 666 | 1440 / 69 | 6.08 / 2.43 | 4.79 / 1.91 | 248.5 / 87.7 | 5.41e-13 | 5.77e-13 | 3.08e-15 |
| box | 792 | 363 / 21 | 3.14 / 2.45 | 2.45 / 1.93 | 92.7 / 67.1 | 1.77e-13 | 7.02e-13 | 2.16e-15 |
| loaded | 1488 | 2880 / 81 | 11.57 / 2.66 | 9.55 / 2.05 | 313.0 / 77.2 | 4.98e-13 | none | 6.29e-15 |
| magnetic | 1584 | 363 / 21 | 3.88 / 2.17 | 3.09 / 1.74 | 105.5 / 76.8 | 2.8e-13 | 8.16e-13 | 1.16e-14 |
| bistatic | 744 | 1440 / 61 | 5.12 / 1.62 | 4.42 / 1.34 | 107.2 / 67.1 | 1.53e-13 | 3.62e-13 | 1.14e-15 |

The JSON records include all held-out errors and stage profiles. The absolute error divided by the peak is the maximum of the complex differences, including weak channels. The dB floor for exact zeros is 1e−15 of peak. Use the separate per-look difference lists for changes exceeding 1 dB.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for method in direct checked; do
  for kind in asymmetric box loaded magnetic bistatic; do
    python -m checks.surface_angles "$method" "$kind"
  done > "results/angle_${method}.jsonl"
done
python -m checks.surface_angle_report
```
