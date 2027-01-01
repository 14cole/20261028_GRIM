# Do nearby illuminations share a smaller correction space?

Linux x64, AMD EPYC 9V74 80-Core Processor, four native workers and four BLAS threads on a four-core quota. Lower-priority checks and input trials shared the machine. Use the 18,756-current reciprocal impedance sector at 4 GHz from [TREES](TREES.md). The control is the same sector with its full factor. This test measures the numerical error in that sector, without an estimate of the physical mesh error. Use the [decoded residual matrix](WARM.md). Reverse the order on the second pass. Wall and CPU include factor and solve and exclude the initial replay load and the independent all-row check. MiB is peak process RSS including that check.

Form residuals for 128 columns at once. Scale each column by the inverse norm of its excitation. **standard** applies the full correction. **observe** measures singular directions from the small complex Hermitian Gram matrix but otherwise takes the same steps. **eigen** discards the largest low-energy tail whose predicted omission on each individual column stays below 35% of the final residual target. **subset** skips individual columns already under that threshold. **project** uses the eigen directions and an extra minimum-residual fit over the first correction images. All methods reapply the original operator to the final currents. [Full spectra, residuals, control and reaction values](residual_basis.jsonl).

## Work and time

Correction columns exclude the initial block solve. Basis includes assembling the small Gram matrix and forming the reduced right-hand sides where used. Pass identifies the experiment order.

| Method | t | Pass | Columns | Products | Basis s | Factor s | Solve s | Wall s | CPU s | MiB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| standard | 0.03 | 1 | 256 | 3 | 0.0000 | 6.265 | 5.144 | 11.409 | 40.365 | 1186.8 |
| observe | 0.03 | 1 | 256 | 3 | 0.0780 | 4.606 | 5.057 | 9.662 | 34.359 | 1186.8 |
| eigen | 0.03 | 1 | 234 | 3 | 0.2764 | 5.647 | 5.910 | 11.557 | 41.902 | 1270.9 |
| subset | 0.03 | 1 | 256 | 3 | 0.0160 | 6.702 | 5.553 | 12.255 | 45.053 | 1186.4 |
| project | 0.03 | 1 | 234 | 4 | 0.3476 | 5.349 | 10.399 | 15.749 | 58.621 | 1300.7 |
| standard | 0.01 | 1 | 256 | 3 | 0.0000 | 5.909 | 6.798 | 12.706 | 46.735 | 1211.8 |
| observe | 0.01 | 1 | 256 | 3 | 0.0649 | 4.852 | 5.778 | 10.630 | 38.388 | 1212.6 |
| eigen | 0.01 | 1 | 219 | 3 | 0.2832 | 9.516 | 5.795 | 15.311 | 53.826 | 1295.3 |
| subset | 0.01 | 1 | 256 | 3 | 0.0235 | 5.381 | 11.113 | 16.493 | 61.053 | 1211.9 |
| project | 0.01 | 1 | 214 | 4 | 0.3899 | 5.004 | 9.319 | 14.323 | 53.070 | 1326.8 |
| project | 0.03 | 2 | 234 | 4 | 0.3793 | 4.351 | 9.056 | 13.407 | 49.893 | 1301.9 |
| subset | 0.03 | 2 | 256 | 3 | 0.0207 | 4.577 | 5.028 | 9.605 | 35.830 | 1186.2 |
| eigen | 0.03 | 2 | 234 | 3 | 0.6696 | 7.136 | 12.371 | 19.508 | 60.204 | 1269.4 |
| observe | 0.03 | 2 | 256 | 3 | 0.0739 | 7.787 | 5.192 | 12.980 | 42.816 | 1187.6 |
| standard | 0.03 | 2 | 256 | 3 | 0.0000 | 5.384 | 8.061 | 13.445 | 47.522 | 1186.5 |
| project | 0.01 | 2 | 214 | 4 | 0.2950 | 7.792 | 8.762 | 16.554 | 61.900 | 1326.1 |
| subset | 0.01 | 2 | 256 | 3 | 0.0152 | 7.284 | 8.367 | 15.651 | 54.502 | 1211.9 |
| eigen | 0.01 | 2 | 219 | 3 | 0.5680 | 19.744 | 11.929 | 31.673 | 100.826 | 1295.5 |
| observe | 0.01 | 2 | 256 | 3 | 0.0625 | 5.929 | 8.005 | 13.934 | 51.393 | 1211.2 |
| standard | 0.01 | 2 | 256 | 3 | 0.0000 | 6.968 | 9.817 | 16.786 | 54.052 | 1211.7 |

## Residual and reaction accuracy

Compare all columns, tracking the worst relative current change and the worst absolute complex reaction change divided by the control peak. Split the dB errors at 40 dB below that peak. Reload the unmodified saved sector for the all-row check.

| Method | t | Pass | First residual | Final | All rows | Projection | Current | Reaction | Max dB | Weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| standard | 0.03 | 1 | 0.008167 | 1.128e-06 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 1.034e-07 | 2.58314e-05 | 0.00114359 |
| observe | 0.03 | 1 | 0.008167 | 1.128e-06 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 1.034e-07 | 2.58314e-05 | 0.00114359 |
| eigen | 0.03 | 1 | 0.008167 | 1.145e-06 | 1.125e-06 | 1.577e-06 | 5.133e-06 | 9.053e-08 | 2.64325e-05 | 0.000874212 |
| subset | 0.03 | 1 | 0.008167 | 1.128e-06 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 1.034e-07 | 2.58314e-05 | 0.00114359 |
| project | 0.03 | 1 | 0.008167 | 9.413e-07 | 9.142e-07 | 1.453e-06 | 4.827e-06 | 8.58e-08 | 2.53762e-05 | 0.0011942 |
| standard | 0.01 | 1 | 0.002778 | 3.281e-07 | 3.016e-07 | 1.197e-06 | 3.675e-06 | 9.049e-08 | 1.47795e-05 | 0.00181867 |
| observe | 0.01 | 1 | 0.002778 | 3.281e-07 | 3.016e-07 | 1.197e-06 | 3.675e-06 | 9.049e-08 | 1.47795e-05 | 0.00181867 |
| eigen | 0.01 | 1 | 0.002778 | 7.055e-07 | 6.83e-07 | 1.268e-06 | 3.856e-06 | 8.189e-08 | 1.88553e-05 | 0.00143259 |
| subset | 0.01 | 1 | 0.002778 | 3.281e-07 | 3.016e-07 | 1.197e-06 | 3.675e-06 | 9.049e-08 | 1.47795e-05 | 0.00181867 |
| project | 0.01 | 1 | 0.002778 | 7.101e-07 | 6.881e-07 | 1.267e-06 | 3.841e-06 | 7.91e-08 | 1.56783e-05 | 0.00152905 |
| project | 0.03 | 2 | 0.008167 | 9.413e-07 | 9.142e-07 | 1.453e-06 | 4.827e-06 | 8.58e-08 | 2.53762e-05 | 0.0011942 |
| subset | 0.03 | 2 | 0.008167 | 1.128e-06 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 1.034e-07 | 2.58314e-05 | 0.00114359 |
| eigen | 0.03 | 2 | 0.008167 | 1.145e-06 | 1.125e-06 | 1.577e-06 | 5.133e-06 | 9.053e-08 | 2.64325e-05 | 0.000874212 |
| observe | 0.03 | 2 | 0.008167 | 1.128e-06 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 1.034e-07 | 2.58314e-05 | 0.00114359 |
| standard | 0.03 | 2 | 0.008167 | 1.128e-06 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 1.034e-07 | 2.58314e-05 | 0.00114359 |
| project | 0.01 | 2 | 0.002778 | 7.101e-07 | 6.881e-07 | 1.267e-06 | 3.841e-06 | 7.91e-08 | 1.56783e-05 | 0.00152905 |
| subset | 0.01 | 2 | 0.002778 | 3.281e-07 | 3.016e-07 | 1.197e-06 | 3.675e-06 | 9.049e-08 | 1.47795e-05 | 0.00181867 |
| eigen | 0.01 | 2 | 0.002778 | 7.055e-07 | 6.83e-07 | 1.268e-06 | 3.856e-06 | 8.189e-08 | 1.88553e-05 | 0.00143259 |
| observe | 0.01 | 2 | 0.002778 | 3.281e-07 | 3.016e-07 | 1.197e-06 | 3.675e-06 | 9.049e-08 | 1.47795e-05 | 0.00181867 |
| standard | 0.01 | 2 | 0.002778 | 3.281e-07 | 3.016e-07 | 1.197e-06 | 3.675e-06 | 9.049e-08 | 1.47795e-05 | 0.00181867 |

## Width versus fraction of the final residual tolerance

Observe mode before each correction on pass one. The columns at the right give the number of singular directions needed to respect the indicated error allowance for each excitation simultaneously.

| t | Step | Active at 35% | 10% | 35% | 70% | 95% | 300% | 1,000% |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.03 | 1 | 128 | 128 | 121 | 121 | 121 | 119 | 117 |
| 0.03 | 2 | 128 | 123 | 113 | 112 | 111 | 99 | 57 |
| 0.01 | 1 | 128 | 128 | 121 | 120 | 120 | 117 | 116 |
| 0.01 | 2 | 128 | 126 | 98 | 76 | 64 | 9 | 0 |

## Reproduce

Use the same sector-generation commands as [THINNER](THINNER.md). The last line rescores the archived reactions alone.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
mkdir -p scratch
python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128
python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800
(
  python -m checks.residual_basis standard --tolerance 0.03 --trial 1 || exit
  python -m checks.residual_basis observe --tolerance 0.03 --trial 1 || exit
  python -m checks.residual_basis eigen --tolerance 0.03 --trial 1 || exit
  python -m checks.residual_basis subset --tolerance 0.03 --trial 1 || exit
  python -m checks.residual_basis project --tolerance 0.03 --trial 1 || exit
  python -m checks.residual_basis standard --tolerance 0.01 --trial 1 || exit
  python -m checks.residual_basis observe --tolerance 0.01 --trial 1 || exit
  python -m checks.residual_basis eigen --tolerance 0.01 --trial 1 || exit
  python -m checks.residual_basis subset --tolerance 0.01 --trial 1 || exit
  python -m checks.residual_basis project --tolerance 0.01 --trial 1 || exit
  python -m checks.residual_basis project --tolerance 0.03 --trial 2 || exit
  python -m checks.residual_basis subset --tolerance 0.03 --trial 2 || exit
  python -m checks.residual_basis eigen --tolerance 0.03 --trial 2 || exit
  python -m checks.residual_basis observe --tolerance 0.03 --trial 2 || exit
  python -m checks.residual_basis standard --tolerance 0.03 --trial 2 || exit
  python -m checks.residual_basis project --tolerance 0.01 --trial 2 || exit
  python -m checks.residual_basis subset --tolerance 0.01 --trial 2 || exit
  python -m checks.residual_basis eigen --tolerance 0.01 --trial 2 || exit
  python -m checks.residual_basis observe --tolerance 0.01 --trial 2 || exit
  python -m checks.residual_basis standard --tolerance 0.01 --trial 2 || exit
) >results/residual_basis.jsonl
python -m checks.residual_report
~~~
