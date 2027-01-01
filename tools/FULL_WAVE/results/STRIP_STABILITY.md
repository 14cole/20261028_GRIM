# Stability of successive range projections

Linux x64 on AMD EPYC 9V74 80-Core Processor. One low-priority worker and one BLAS thread sharing a four-core quota. Use the same complex single-precision inputs as the [physical strip experiment](STRIPS.md), in one process. These CPU and wall times include rejected searches, excluding independent double checks. Use the sum of per-panel medians from forward and reverse order. The peak RSS through a search includes earlier tests in the same process.

Each method projects the complete residual in every pass. Ordinary uses the default. Adaptive varies the batch using the observed residual decay. Polish factors the complete returned left basis again by QR and moves the triangular factor to the right. Once projects a new sketch away from the previous blocks. Twice repeats after an intervening QR. Rotate uses a complex double Gram matrix of each new right block to reorder that block in decreasing singular value. Joint combines Twice and Rotate.

For each branch sample four expensive strips. Count a dense return at full storage with zero approximation error and no shortened prefix. Report the largest complete relative Frobenius error, the largest ratio of that error to the local tolerance, and the largest ‖QᴴQ − I‖F / √rank. The prefix uses the cost rule for an inverse with tolerance 0.03, separately from the operator. Compare each prefix product to the original input before any compression. The last column gives the largest absolute difference between that measured relative error and the discarded right-factor norm divided by the input norm. This is a heuristic for building a preconditioner. Only a residual against the saved operator tests that preconditioner in a solve.

| Surface | Branch | Method | Dense / trials | Wall s | CPU s | MiB | MB | Error | Ratio | Gram | Prefix error | Estimate gap |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| metal | exact | ordinary | 4 / 8 | 3.2336 | 2.0509 | 141.4 | 50.930 | 3.852e-06 | 0.8561 | 0.4136 | 0.014708 | 5.306e-09 |
| metal | exact | adaptive | 4 / 8 | 2.5932 | 1.5346 | 141.4 | 50.720 | 3.559e-06 | 0.7909 | 0.3368 | 0.014708 | 5.306e-09 |
| metal | exact | polish | 4 / 8 | 3.0127 | 1.6977 | 141.4 | 50.930 | 3.856e-06 | 0.857 | 4.633e-07 | 0.014708 | 4.546e-09 |
| metal | exact | once | 4 / 8 | 2.0003 | 1.6609 | 141.4 | 50.837 | 3.873e-06 | 0.8607 | 3.11e-05 | 0.014708 | 5.306e-09 |
| metal | exact | twice | 4 / 8 | 3.3506 | 2.4579 | 141.4 | 50.837 | 3.873e-06 | 0.8607 | 3.952e-07 | 0.014708 | 5.306e-09 |
| metal | exact | rotate | 4 / 8 | 3.0782 | 2.1994 | 141.4 | 49.609 | 3.75e-06 | 0.8334 | 0.005196 | 0.014793 | 1.077e-09 |
| metal | exact | joint | 4 / 8 | 2.6890 | 2.2296 | 141.4 | 49.609 | 3.75e-06 | 0.8333 | 4.401e-07 | 0.014793 | 1.077e-09 |
| metal | folded | ordinary | 0 / 8 | 0.2680 | 0.2660 | 141.4 | 9.233 | 3.115e-06 | 0.7789 | 0.0721 | 0.01456 | 4.172e-09 |
| metal | folded | adaptive | 0 / 8 | 0.2027 | 0.2000 | 141.4 | 9.351 | 2.928e-06 | 0.7319 | 0.0721 | 0.01456 | 4.172e-09 |
| metal | folded | polish | 0 / 8 | 0.2808 | 0.2704 | 141.4 | 9.233 | 3.12e-06 | 0.7801 | 2.443e-07 | 0.01456 | 8.192e-09 |
| metal | folded | once | 0 / 8 | 0.3007 | 0.2816 | 141.4 | 9.233 | 3.061e-06 | 0.7652 | 7.424e-06 | 0.01456 | 4.172e-09 |
| metal | folded | twice | 0 / 8 | 0.3038 | 0.2609 | 141.4 | 9.233 | 3.061e-06 | 0.7652 | 2.099e-07 | 0.01456 | 4.172e-09 |
| metal | folded | rotate | 0 / 8 | 0.3988 | 0.3565 | 141.4 | 8.716 | 3.376e-06 | 0.844 | 0.03594 | 0.014015 | 1.334e-09 |
| metal | folded | joint | 0 / 8 | 0.4230 | 0.3826 | 141.4 | 8.637 | 3.377e-06 | 0.8441 | 2.319e-07 | 0.014015 | 1.334e-09 |
| skin | exact | ordinary | 2 / 8 | 27.1321 | 5.0688 | 220.9 | 85.447 | 1.196e-05 | 0.886 | 0.02294 | 0.014768 | 6.107e-09 |
| skin | exact | adaptive | 2 / 8 | 13.8132 | 4.2822 | 220.9 | 85.663 | 9.78e-06 | 0.7245 | 0.03082 | 0.014755 | 3.319e-09 |
| skin | exact | polish | 2 / 8 | 13.8075 | 6.2089 | 220.9 | 85.447 | 1.196e-05 | 0.8861 | 3.238e-07 | 0.014768 | 6.559e-09 |
| skin | exact | once | 2 / 8 | 14.3873 | 5.3222 | 220.9 | 85.447 | 1.193e-05 | 0.8835 | 8.712e-06 | 0.014768 | 5.178e-09 |
| skin | exact | twice | 2 / 8 | 16.6727 | 5.6717 | 220.9 | 85.447 | 1.193e-05 | 0.8835 | 3.138e-07 | 0.014768 | 5.178e-09 |
| skin | exact | rotate | 2 / 8 | 13.4987 | 4.9409 | 220.9 | 84.149 | 1.177e-05 | 0.872 | 0.01564 | 0.014919 | 5.445e-09 |
| skin | exact | joint | 2 / 8 | 15.5661 | 5.3891 | 220.9 | 84.149 | 1.176e-05 | 0.8709 | 3.7e-07 | 0.014919 | 5.442e-09 |
| skin | folded | ordinary | 0 / 8 | 1.0658 | 0.8253 | 220.9 | 20.066 | 1.161e-05 | 0.9677 | 0.02408 | 0.014856 | 7.741e-09 |
| skin | folded | adaptive | 0 / 8 | 3.5220 | 0.6444 | 220.9 | 20.185 | 1.003e-05 | 0.8355 | 0.02374 | 0.014856 | 6.292e-09 |
| skin | folded | polish | 0 / 8 | 2.1738 | 0.8205 | 220.9 | 20.066 | 1.161e-05 | 0.9678 | 2.566e-07 | 0.014856 | 6.643e-09 |
| skin | folded | once | 0 / 8 | 1.0414 | 0.7753 | 220.9 | 20.066 | 1.16e-05 | 0.9669 | 2.473e-06 | 0.014856 | 7.741e-09 |
| skin | folded | twice | 0 / 8 | 0.9115 | 0.7146 | 220.9 | 20.066 | 1.16e-05 | 0.9669 | 2.14e-07 | 0.014856 | 7.741e-09 |
| skin | folded | rotate | 0 / 8 | 1.3166 | 0.8697 | 220.9 | 19.208 | 1.161e-05 | 0.9678 | 0.01437 | 0.014832 | 6.343e-09 |
| skin | folded | joint | 0 / 8 | 1.5857 | 1.0041 | 220.9 | 19.208 | 1.16e-05 | 0.9671 | 2.236e-07 | 0.014832 | 6.343e-09 |

## Reproduce from tools/FULL_WAVE

Run the two profiling commands with `--save-panels` in [STRIPS](STRIPS.md) first. The panel ranking uses elapsed process CPU, so the exact selection may change. The [raw trials](strip_stability.jsonl) identify the measured positions.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.strip_stability >results/strip_stability.jsonl
python -m checks.strip_stability_report
~~~
