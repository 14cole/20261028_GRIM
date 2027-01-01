# Normal choice at finite electrical size

Use the same NPZ properties, loss, offset, input skin, reference series and receive grid as the [material wavelength check](GRID_WAVES.md). Test a closest facet, centered differences of the clipped fill fraction and the net outward area in the cell. Compare all four channels against the continuous profiles at 168 bistatic directions. Each pair below gives returns through 40 dB below the reference peak and then weaker finite returns. Treat reference amplitudes below 1e−12 of peak as zeros. Report the maximum complex error over all samples, including zeros, as a fraction of reference peak (ΔF). [Signed errors above 1 dB](cut_wave_misses.csv) include the two-grid test.

Linux x64, AMD EPYC 9V74 80-Core Processor, one worker on a shared four-core quota, NumPy 2.3.5 and SciPy 1.17.0. Wall and CPU time include the whole solve. Give the CPU milliseconds spent constructing normals separately. Peak process MiB are cumulative across the three methods at each size and material in table order.

| profile | k₀a | grid | normal | unknowns | steps | wall s | CPU s | normal ms | MiB | main % in 1 dB | worst dB | over 3 dB | ΔF |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| warped | 1.42 | 18 | closest | 22608 | 15 | 14.295 | 4.684 | 151.576 | 107.5 | 97.13 | 3.1958/6.3319 | 1/5 | 0.01155 |
| warped | 1.42 | 18 | gradient | 22608 | 15 | 7.670 | 4.077 | 0.924 | 108.2 | 96.97 | 3.0614/6.7423 | 2/5 | 0.01147 |
| warped | 1.42 | 18 | area | 22608 | 15 | 42.430 | 3.297 | 5.659 | 108.6 | 97.13 | 3.1954/6.3187 | 1/5 | 0.01155 |
| graded | 2.14 | 18 | closest | 11304 | 38 | 13.184 | 2.228 | 76.997 | 98.9 | 82.76 | 28.118/– | 12/0 | 0.06848 |
| graded | 2.14 | 18 | gradient | 11304 | 34 | 5.123 | 1.786 | 7.562 | 104.6 | 81.21 | 28.051/– | 12/0 | 0.0708 |
| graded | 2.14 | 18 | area | 11304 | 34 | 7.995 | 1.881 | 12.008 | 104.6 | 82.76 | 28.5/– | 12/0 | 0.06841 |
| radial | 1.85 | 18 | closest | 22608 | 15 | 14.808 | 2.969 | 41.422 | 108.7 | 100.00 | 0.79526/5.5107 | 0/2 | 0.01443 |
| radial | 1.85 | 18 | gradient | 22608 | 15 | 5.653 | 2.888 | 1.063 | 109.4 | 100.00 | 0.8462/6.3268 | 0/2 | 0.01481 |
| radial | 1.85 | 18 | area | 22608 | 15 | 8.039 | 2.280 | 3.497 | 109.6 | 100.00 | 0.79511/5.5065 | 0/2 | 0.01443 |
| uniform | 2.3 | 18 | closest | 22608 | 294 | 69.928 | 21.562 | 31.389 | 98.7 | 11.65 | 23.811/– | 417/0 | 0.886 |
| uniform | 2.3 | 18 | gradient | 22608 | 263 | 54.540 | 20.399 | 1.214 | 98.9 | 11.49 | 24.219/– | 418/0 | 0.9037 |
| uniform | 2.3 | 18 | area | 22608 | 260 | 44.617 | 15.896 | 14.652 | 99.2 | 11.65 | 23.809/– | 417/0 | 0.8856 |
| warped | 1.42 | 29 | closest | 88446 | 16 | 77.050 | 15.072 | 391.586 | 176.1 | 98.41 | 1.8154/4.461 | 0/2 | 0.00612 |
| warped | 1.42 | 29 | gradient | 88446 | 16 | 26.474 | 13.280 | 18.649 | 176.3 | 98.41 | 1.8029/4.6524 | 0/2 | 0.006062 |
| warped | 1.42 | 29 | area | 88446 | 16 | 20.931 | 9.984 | 9.590 | 176.7 | 98.41 | 1.8217/4.4691 | 0/2 | 0.006122 |
| graded | 2.14 | 29 | closest | 44223 | 39 | 20.338 | 7.579 | 222.289 | 133.2 | 95.81 | 6.5123/– | 2/0 | 0.03432 |
| graded | 2.14 | 29 | gradient | 44223 | 35 | 17.583 | 6.708 | 4.384 | 134.5 | 95.96 | 6.1285/– | 2/0 | 0.03564 |
| graded | 2.14 | 29 | area | 44223 | 35 | 6.425 | 4.803 | 5.066 | 134.5 | 95.81 | 6.5581/– | 2/0 | 0.03432 |
| radial | 1.85 | 29 | closest | 88446 | 15 | 12.316 | 6.500 | 132.962 | 175.5 | 100.00 | 0.4572/2.9743 | 0/0 | 0.007251 |
| radial | 1.85 | 29 | gradient | 88446 | 15 | 55.770 | 9.228 | 1.465 | 175.8 | 100.00 | 0.50077/3.3315 | 0/2 | 0.007478 |
| radial | 1.85 | 29 | area | 88446 | 15 | 24.041 | 8.326 | 33.924 | 175.8 | 100.00 | 0.45702/2.9722 | 0/0 | 0.007246 |
| uniform | 2.3 | 29 | closest | 88446 | 227 | 287.526 | 92.075 | 150.943 | 183.2 | 30.59 | 16.829/– | 162/0 | 0.3649 |
| uniform | 2.3 | 29 | gradient | 88446 | 219 | 276.954 | 78.517 | 10.271 | 184.1 | 29.19 | 17.541/– | 166/0 | 0.3789 |
| uniform | 2.3 | 29 | area | 88446 | 218 | 217.985 | 79.091 | 24.623 | 184.3 | 30.59 | 16.865/– | 162/0 | 0.3645 |

## Linear extrapolation on the saved fields

The nominal widths are the diameter divided by 18 or 29. Keep the finer result if the correction would exceed half of its peak. Apply the local [grid-change flags](ELECTRICAL.md) before any correction. A quiet miss exceeds 3 dB with no local flag.

| profile | normal | flags | fine worst dB | fine quiet | accepted | main % in 1 dB | projected worst dB | over 3 dB | projected quiet |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| uniform | closest | 661 | 16.829/– | 0/0 | False | 30.59 | 16.829/– | 162/0 | 0/0 |
| uniform | gradient | 661 | 17.541/– | 0/0 | False | 29.19 | 17.541/– | 166/0 | 0/0 |
| uniform | area | 661 | 16.865/– | 0/0 | False | 30.59 | 16.865/– | 162/0 | 0/0 |
| radial | closest | 24 | 0.4572/2.9743 | 0/0 | True | 100.00 | 0.62921/0.47027 | 0/0 | 0/0 |
| radial | gradient | 28 | 0.50077/3.3315 | 0/2 | True | 100.00 | 0.6215/0.48974 | 0/0 | 0/0 |
| radial | area | 25 | 0.45702/2.9722 | 0/0 | True | 100.00 | 0.62552/0.48155 | 0/0 | 0/0 |
| warped | closest | 30 | 1.8154/4.461 | 0/2 | True | 100.00 | 0.12784/0.18586 | 0/0 | 0/0 |
| warped | gradient | 28 | 1.8029/4.6524 | 0/2 | True | 100.00 | 0.16776/0.34079 | 0/0 | 0/0 |
| warped | area | 27 | 1.8217/4.4691 | 0/2 | True | 100.00 | 0.13756/0.29496 | 0/0 | 0/0 |
| graded | closest | 161 | 6.5123/– | 0/0 | True | 98.45 | 2.0948/– | 0/0 | 0/0 |
| graded | gradient | 165 | 6.1285/– | 0/0 | True | 98.60 | 2.0098/– | 0/0 | 0/0 |
| graded | area | 161 | 6.5581/– | 0/0 | True | 98.60 | 2.0357/– | 0/0 | 0/0 |

## Decision

Keep nearest facets in these electrically larger cases. The centered difference reduced the direct main maximum on the graded material, but increased the weak maximum on the radial tensor. It also increased the number of main misses on the dense uniform case. All three methods rejected that extrapolation. Use the automatic scalar reduction or a higher internal wavelength target before trusting these cuts.


## Repeat from the tool directory

Build the optional area experiment and extract `scratch/base` as in the [near-transparent study](INTERFACE.md).

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$PWD/scratch/base:$PWD"
for i in {0..7}; do
  nice -n 19 python -P -m checks.cut_wavelength "$i" || exit
done >results/cut_wavelength.jsonl
python -m checks.cut_wavelength_report
```
