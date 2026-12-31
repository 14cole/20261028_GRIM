# Complementary low-rank transfer chains

Linux x64, AMD EPYC 9V74 80-Core Processor. One thread in each fresh process. Tests shared a four-core quota with a large sweep. Times exclude construction of the common dense matrix. CPU s is total process time during setup and application. MiB is peak process RSS, including the full dense control, Python, input and error evaluation. The matrix fraction counts complex entries retained by the operator, including all transfers and final bases. Identity transfers use no storage. Depth zero is an ordinary SVD. Every truncated block has relative Frobenius budget 1e-05.

## Connected conductor

Use the largest symmetry matrix of the 100 inch rocket, 2 GHz, 2646 rows, 32 independent columns. Order the supports along the long axis, split into 4 equal groups and retain the diagonal and its two neighbors in full. Use block LU on those three diagonals to precondition GMRES from the right, with 8 columns per batch, stopping at 1e−8. Only the six separated blocks use butterfly factors. Direct uses the full matrix in GMRES with the same preconditioner. Dense uses pivoted LU. Factor MB is the storage of the preconditioner or dense factor, separate from the matrix fraction. Residual is the maximum relative column residual against the original system. The dB columns compare sector reactions against the double solution, split at 40 dB below peak. They are not complete RCS measurements.

| Method | Depth | Matrix | Factor MB | Setup s | Solve s | CPU s | MiB | Steps | Residual | Worst dB | Weaker dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dense | – | 100.000% | 112.03 | 3.051 | 0.181 | 2.873 | 279.8 | 0 | 2.1e-15 | 1.88e-13 | 2.15e-13 |
| direct | – | 100.000% | 70.02 | 0.857 | 1.684 | 2.251 | 291.6 | 5 | 2.15e-10 | 4.88e-09 | 1.81e-10 |
| butterfly | 0 | 65.108% | 70.02 | 4.805 | 1.783 | 5.570 | 324.4 | 5 | 9.64e-07 | 5.12e-05 | 0.000299 |
| butterfly | 1 | 64.972% | 70.02 | 6.856 | 2.031 | 3.722 | 304.9 | 5 | 9.58e-07 | 7.92e-05 | 0.000195 |
| butterfly | 2 | 65.173% | 70.02 | 3.445 | 2.293 | 4.202 | 295.4 | 5 | 8.28e-07 | 0.000109 | 0.000146 |
| butterfly | 3 | 65.819% | 70.02 | 3.481 | 3.866 | 5.821 | 293.1 | 5 | 9.21e-07 | 7.67e-05 | 3.14e-05 |

## Long separated strips

Parallel strips 256 wavelengths long with their centerlines half that length apart. Use one diagonal edge per square of side one eighth wavelength on each strip. The resulting 2048 by 2048 EFIE interaction is Toeplitz. Build it once per run by translation and verify an evenly sampled submatrix by direct integration. Compare products with the same dense matrix applied to 32 complex Gaussian columns. Apply s is the average of 10 products. Error is the worst relative product error over the columns. This is a test of separated kernel compression without a solve.

| Depth | Matrix | Setup s | Apply s | CPU s | MiB | Relative discard | Error | Max ranks by level |
|:---|---:|---:|---:|---:|---:|---:|---:|:---|
| Dense | 100.000% | 0.000 | 0.07113 | 0.574 | 122.0 | 0 | 0 | – |
| 0 | 32.129% | 25.175 | 0.02115 | 20.452 | 444.2 | 5.4e-06 | 1.06e-05 | 329 |
| 2 | 11.971% | 6.371 | 0.00875 | 5.299 | 180.4 | 6.31e-06 | 9.46e-06 | 99, 118, 99 |
| 3 | 7.846% | 2.560 | 0.00764 | 2.093 | 153.8 | 6.5e-06 | 8.13e-06 | 55, 65, 65, 55 |
| 4 | 5.610% | 1.619 | 0.00614 | 1.367 | 150.2 | 6.37e-06 | 8.04e-06 | 32, 39, 41, 39, 32 |
| 5 | 4.552% | 1.072 | 0.00401 | 0.958 | 156.2 | 4.92e-06 | 5.8e-06 | 20, 24, 25, 25, 24, 20 |
| 6 | 4.202% | 1.094 | 0.00423 | 0.953 | 168.9 | 5.56e-06 | 6.06e-06 | 13, 16, 16, 17, 16, 16, 13 |

## Repeat

    python -m checks.butterfly_report --measure

Omit --measure to read the stored rows. The connected trial needs the assembly rocket from the pinned repository checkout.
