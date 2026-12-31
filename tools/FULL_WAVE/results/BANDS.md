# Recompressing spatially ordered columns

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 worker and BLAS thread under a four-core quota. These low-priority runs overlap the 10 GHz impedance sweep. Each variant ran once on each listed problem. Use CPU times to judge the amount of computation and treat small differences as noise. Wall seconds cover compression. Peak MiB includes input, output, double-precision verification and earlier tests in the process.

Use the difficult last quarter of each [frozen matrix](STACKS.md). The blocks are adjacent on the 100 inch rocket with a 100 + 15j ohm surface. The columns nearest the row domain come first. Split at the listed fractions, then work from the distant end toward these columns. At each pass approximate a band by randomized projection, then project the closer columns onto the same basis. Carry just their residual to the next pass. A basis introduced later is zero on earlier bands in the right factor. The norm variant orthogonalizes the new basis before reuse. The svd variants compute a thin SVD for the last band. Current tries the checked interpolant before the original blocked range finder.

Give each of b bands a local absolute tolerance of 1.5e−6 times the starting Frobenius norm divided by √b. The local residual calculation omits rounding in applying the projections. Recompute the complete product in double, both directly and after lifting it with the original left factors. Both error columns are relative Frobenius norms. A dash means rank or error acceptance failed. There is no RCS comparison at this stage.

| GHz | Variant | Cuts from near end | Batch | Rank | CPU s | Wall s | MiB | Relative | Lifted |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| 4 | current | – | 96 | 507 | 1.2499 | 1.5659 | 247.0 | 9.223e-07 | 9.223e-07 |
| 4 | original | – | 96 | 526 | 1.7359 | 2.2230 | 272.5 | 1.063e-06 | 1.062e-06 |
| 4 | two | 0.125 | 96 | 596 | 0.8209 | 1.1099 | 277.5 | 1.042e-06 | 1.042e-06 |
| 4 | two32 | 0.03125 | 96 | 652 | 0.9156 | 1.3735 | 291.6 | 1.141e-06 | 1.14e-06 |
| 4 | tri | 0.25, 0.03125 | 96 | 672 | 0.4975 | 0.6452 | 291.6 | 1.359e-06 | 1.359e-06 |
| 4 | tri8 | 0.125, 0.015625 | 96 | – | 0.8892 | 1.1488 | 291.6 | – | – |
| 4 | quad | 0.5, 0.125, 0.03125 | 96 | – | 0.4858 | 0.6138 | 291.6 | – | – |
| 4 | norm | 0.25, 0.03125 | 96 | 672 | 0.5448 | 0.6812 | 291.6 | 1.358e-06 | 1.358e-06 |
| 4 | two | 0.125 | 48 | 586 | 0.9253 | 1.1501 | 258.0 | 1.085e-06 | 1.086e-06 |
| 4 | tri | 0.25, 0.03125 | 48 | 661 | 0.7053 | 0.8819 | 265.0 | 1.153e-06 | 1.152e-06 |
| 4 | quad | 0.5, 0.125, 0.03125 | 48 | – | 0.5852 | 0.7265 | 265.0 | – | – |
| 4 | norm | 0.25, 0.03125 | 48 | 665 | 0.8154 | 1.0352 | 265.6 | 1.172e-06 | 1.172e-06 |
| 4 | svd3 | 0.25, 0.03125 | 96 | 630 | 0.5225 | 0.6675 | 255.3 | 1.318e-06 | 1.318e-06 |
| 4 | svd | 0.0625 | 96 | 547 | 1.1098 | 1.7292 | 270.5 | 1.332e-06 | 1.332e-06 |
| 4 | svd32 | 0.03125 | 96 | 606 | 0.7324 | 0.7330 | 288.6 | 1.219e-06 | 1.219e-06 |
| 4 | svd8 | 0.125 | 96 | 527 | 1.1394 | 1.4142 | 288.6 | 1.341e-06 | 1.34e-06 |
| 4 | svdwide | 0.25, 0.0625 | 96 | 588 | 0.8159 | 1.0291 | 288.6 | 1.286e-06 | 1.286e-06 |
| 6 | current | – | 96 | 846 | 13.2565 | 17.1441 | 1070.3 | 1.049e-06 | 1.048e-06 |
| 6 | tri | 0.25, 0.03125 | 96 | 1032 | 5.0841 | 5.9454 | 1070.3 | 1.061e-06 | 1.061e-06 |
| 6 | two | 0.125 | 96 | 946 | 6.4537 | 7.9542 | 1070.3 | 1.05e-06 | 1.049e-06 |
| 6 | svd | 0.0625 | 96 | 855 | 11.7294 | 15.1849 | 1070.3 | 1.469e-06 | 1.469e-06 |
| 6 | svd3 | 0.25, 0.03125 | 96 | 937 | 4.2593 | 6.0974 | 1070.3 | 1.323e-06 | 1.323e-06 |

Keep the existing method for the production factors. Early termination of the distant part saves substantial processing time in some trials. It also increases the dimension of the correction at each join, which increases solve work and factor storage. The SVD can reduce that increase but absorbs much of the local saving. These are single-block measurements. They do not establish a faster complete sweep.

## Reproduce from tools/FULL_WAVE

```bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.stack_data >results/stack_data.jsonl
nice -n 15 python -m checks.stack_data --ghz 6 --tag stack6 >results/stack_data6.jsonl
nice -n 15 python -m checks.bands scratch/stack-3.npz --methods current original two two32 tri tri8 quad norm --batch 96 >results/bands4.jsonl
nice -n 15 python -m checks.bands scratch/stack-3.npz --methods two tri quad norm --batch 48 >results/bands4b.jsonl
nice -n 15 python -m checks.bands scratch/stack-3.npz --methods svd3 svd svd32 svd8 svdwide --batch 96 >results/bands4svd.jsonl
nice -n 15 python -m checks.bands scratch/stack6-3.npz --methods current tri two svd svd3 --batch 96 >results/bands6.jsonl
python -m checks.band_report
```
