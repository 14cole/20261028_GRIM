# Compression after symmetry projection

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 thread, concurrent with the large sweep. Test the first physical row group against the far half of the scaled rocket. The loaded target has 100 + 15j ohms. Each case ran in one process. Times sum the extra compression in its five symmetry matrices. Exclude setup, original kernel assembly, the common sector projection and error scoring. Peak memory includes this common work. The ratio compares combined bytes for the two factors against the original interpolated representation. Errors use the full complex projected panels before and after compression. These local savings apply only where an axial interpolant was accepted.

| Skin | GHz | Rank before projection | Method | Wall s | CPU s | MiB | Retained | Worst relative Frobenius |
|:---|---:|---:|:---|---:|---:|---:|---:|---:|
| pec | 3 | 149 | sketch | 0.0787 | 0.0787 | 217.3 | 20.99% | 3.056e-06 |
| pec | 3 | 149 | full | 0.2242 | 0.1852 | 217.3 | 17.31% | 3.215e-06 |
| pec | 3 | 149 | sample | 0.1278 | 0.1275 | 217.3 | 18.23% | 4.218e-06 |
| pec | 4 | 148 | sketch | 0.3119 | 0.2389 | 233.7 | 21.82% | 3.313e-06 |
| pec | 4 | 148 | full | 0.3293 | 0.2839 | 233.7 | 18.28% | 3.019e-06 |
| pec | 4 | 148 | sample | 0.1174 | 0.1174 | 233.7 | 19.29% | 3.459e-06 |
| loaded | 3 | 199 | sketch | 0.4291 | 0.3241 | 293.7 | 19.54% | 3.217e-06 |
| loaded | 3 | 199 | full | 0.7449 | 0.6448 | 293.7 | 16.33% | 3.16e-06 |
| loaded | 3 | 199 | sample | 0.3287 | 0.2684 | 293.7 | 17.34% | 3.76e-06 |
| loaded | 4 | 198 | sketch | 0.6874 | 0.5684 | 410.7 | 20.58% | 3.339e-06 |
| loaded | 4 | 198 | full | 1.0347 | 0.8239 | 410.7 | 17.55% | 2.937e-06 |
| loaded | 4 | 198 | sample | 0.3666 | 0.2852 | 410.7 | 18.56% | 3.475e-06 |

Sketch uses repeated signed projections and a full residual test with target 4e−6. Full diagonalizes the covariance of all columns. Sample uses twice as many random columns as the number of rows. The sampled candidate exceeded the target on one block. The full eigensolve saved some additional space at higher CPU cost. Use the first method in the solver and retain the original if the attempt fails.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for kind in pec loaded; do for g in 3 4; do
    python -m checks.fold_cost --ghz "$g" --kind "$kind" --leaf 2048
done; done > results/fold_pilot.jsonl
python -m checks.fold_report
```
