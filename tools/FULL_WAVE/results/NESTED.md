# Eliminate interior combinations before joining siblings

Reload the [same 4 GHz 100 inch impedance sector](TREES.md), 18,756 weighted currents and 128 incident columns. This is one sector of a monostatic calculation. Compare each contribution xᵀw with the fully factored control. These dB values test the algebra on a fixed operator. The RCS of the whole target requires the sum of its sectors.

Linux x64 on AMD EPYC 9V74 80-Core Processor with a four-core quota. Use a fresh low-priority process with one BLAS worker and other simultaneous jobs. Factor includes sample construction. Substitution includes corrections. Total is their sum, CPU is process time in the same interval. Peak MiB is RSS through solve and through audit. Exclude archive reading and the independent evaluation of the full matrix in complex double precision from the timed interval. Use wall and CPU time together because of variable contention.

Plain uses the production reciprocal factor. Prefix drops low-energy rows of existing strip factors for the inverse and retains the complete operator for corrections. The remaining methods use [nested elimination](../checks/nested_inverse.py). QR selects rows by column pivoting on the ordinary transpose of a complex sketch. Real puts the real and imaginary parts side by side, ID uses SciPy’s deterministic interpolative decomposition, and LU chooses rows from partial pivots. Gram forms the real row Gram matrix of the real representation and uses a fully pivoted Cholesky decomposition. This squares the condition number. Use double precision for that matrix below tolerance 0.002. A second independent sketch screens the interpolation before any elimination. Report failures with their actual fields when the iteration remained finite.

| Method | Factor s | Solve s | Total s | CPU s | Peak MiB | Audit MiB | Factors MB | Full residual | Sketch defect | Accepted |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| qr-0.01-768-r1 | 47.135 | 55.919 | 103.054 | 58.009 | 1639.5 | 1639.5 | 308.667 | 3.74e-06 | 1.16e-06 | False |
| real-0.01-768-r1 | 25.805 | 40.843 | 66.648 | 39.872 | 1202.8 | 1202.8 | 208.890 | 3.144e-06 | 1.16e-06 | False |
| id-0.01-768-r1 | 69.329 | 23.610 | 92.939 | 82.179 | 1626.8 | 1626.8 | 308.758 | 3.704e-06 | 1.16e-06 | False |
| lu-0.01-768-r1 | 21.878 | 25.040 | 46.919 | 44.019 | 1436.1 | 1436.1 | 381.147 | 54.89 | 6.978e-05 | False |
| prefix-0.03-r1 | 18.897 | 11.926 | 30.823 | 21.680 | 1192.0 | 1192.0 | 279.900 | 1.113e-06 | 1.16e-06 | True |
| plain-r1 | 69.182 | 3.891 | 73.073 | 53.532 | 926.4 | 1127.9 | 627.527 | 1.1e-06 | 1.16e-06 | True |
| real-0.004-768-r1 | 17.578 | 33.262 | 50.839 | 42.855 | 1209.2 | 1209.2 | 221.139 | 3.7e-07 | 1.16e-06 | True |
| gram-0.004-768-r1 | 19.971 | 14.438 | 34.409 | 30.003 | 1206.2 | 1206.2 | 221.097 | 3.619e-07 | 1.16e-06 | True |
| gram-0.002-1024-r1 | 12.717 | 18.393 | 31.111 | 28.821 | 1288.6 | 1288.6 | 234.853 | 4.368e-07 | 1.16e-06 | True |
| gram-0.001-1024-r1 | 37.187 | 21.008 | 58.196 | 42.831 | 1344.9 | 1344.9 | 259.179 | 1.137e-06 | 1.16e-06 | True |

Acceptance requires the final full-precision replay and the independent signed sketch defect below 2e−4. The relaxed inverses must also achieve a relative residual of 2e−6 against the retained single-precision operator in at most five substitutions. A false entry excludes that time from speed comparisons at equal accuracy. The [column errors](nested_errors.csv) include the weak terms below −40 dB relative to the peak contribution. Δx is the worst relative current change in a column.

| Method | Through | ≤1 | >3 | Worst dB | Weak | >3 | Weak dB | ΔF / peak | Δx |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qr-0.01-768-r1 | 70 | 100.000% | 0 | 6.74173e-05 | 58 | 0 | 0.00246393 | 3.1715e-07 | 9.9232e-06 |
| real-0.01-768-r1 | 70 | 100.000% | 0 | 7.96012e-05 | 58 | 0 | 0.00294569 | 2.3766e-07 | 1.1187e-05 |
| id-0.01-768-r1 | 70 | 100.000% | 0 | 6.76805e-05 | 58 | 0 | 0.00262433 | 3.1856e-07 | 9.7295e-06 |
| lu-0.01-768-r1 | 70 | 5.714% | 59 | 41.5979 | 58 | 58 | 77.9921 | 2.5874 | 173.28 |
| prefix-0.03-r1 | 70 | 100.000% | 0 | 2.76916e-05 | 58 | 0 | 0.00118562 | 1.0612e-07 | 4.8211e-06 |
| plain-r1 | 70 | 100.000% | 0 | 1.39782e-05 | 58 | 0 | 0.000893643 | 5.8236e-08 | 2.5227e-06 |
| real-0.004-768-r1 | 70 | 100.000% | 0 | 1.47448e-05 | 58 | 0 | 0.00200534 | 9.1687e-08 | 3.6705e-06 |
| gram-0.004-768-r1 | 70 | 100.000% | 0 | 1.40933e-05 | 58 | 0 | 0.0021067 | 9.595e-08 | 3.7084e-06 |
| gram-0.002-1024-r1 | 70 | 100.000% | 0 | 1.67929e-05 | 58 | 0 | 0.00161473 | 9.1231e-08 | 3.6865e-06 |
| gram-0.001-1024-r1 | 70 | 100.000% | 0 | 2.7288e-05 | 58 | 0 | 0.00145594 | 9.8812e-08 | 4.7074e-06 |

## Nested work

Largest counts the maximum current indices in a local elimination. Skip counts interpolation attempts that failed screening or exhausted their training rank. Both keep the original indices. Stage times are wall seconds.

| Method | Largest | Skip | Samples | Front | Select | Eliminate | Products | Initial | Final |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| qr-0.01-768-r1 | 4481 | 8 | 12.916 | 0.824 | 15.565 | 17.819 | 5 | 0.06141 | 3.743e-06 |
| real-0.01-768-r1 | 1291 | 0 | 9.948 | 0.122 | 8.274 | 7.298 | 5 | 0.04916 | 3.145e-06 |
| id-0.01-768-r1 | 4481 | 8 | 5.294 | 0.570 | 53.562 | 9.884 | 5 | 0.06206 | 3.708e-06 |
| lu-0.01-768-r1 | 4137 | 8 | 5.054 | 0.547 | 3.685 | 12.582 | 5 | 7.89 | 54.89 |
| real-0.004-768-r1 | 1509 | 0 | 5.999 | 0.176 | 5.411 | 5.979 | 5 | 0.01895 | 3.633e-07 |
| gram-0.004-768-r1 | 1509 | 0 | 9.265 | 0.266 | 3.183 | 7.240 | 5 | 0.01944 | 3.576e-07 |
| gram-0.002-1024-r1 | 1727 | 0 | 6.267 | 0.131 | 2.041 | 4.268 | 4 | 0.008975 | 4.581e-07 |
| gram-0.001-1024-r1 | 2519 | 1 | 11.724 | 0.445 | 10.693 | 14.271 | 3 | 0.005135 | 1.157e-06 |

## Stopped before an answer

* gram-0.003-512-r1 after 4.737 s and 4.709 CPU s at 1139.2 MiB, Nested front too large for trial (6131)
* gram-0.006-512-r1 after 6.780 s and 5.878 CPU s at 1095.3 MiB, Nested front too large for trial (4925)

## Reproduce

Freeze the sector and create the current control as in [TREES](TREES.md) through the first `checks.tree_replay` command. Then run

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest checks.test_nested_inverse
(
  nice -n 19 python -m checks.nested_trial qr --tolerance 0.01 --width 768 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial real --tolerance 0.01 --width 768 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial id --tolerance 0.01 --width 768 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial lu --tolerance 0.01 --width 768 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial prefix --tolerance 0.03 --width 768 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial plain --tolerance 0.01 --width 768 --hold 96 --seed 291 --trial 1 || exit
) >results/nested_probe.jsonl
(
  nice -n 19 python -m checks.nested_trial real --tolerance 0.004 --width 768 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial gram --tolerance 0.004 --width 768 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial gram --tolerance 0.003 --width 512 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial gram --tolerance 0.002 --width 1024 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial gram --tolerance 0.006 --width 512 --hold 96 --seed 291 --trial 1 || exit
  nice -n 19 python -m checks.nested_trial gram --tolerance 0.001 --width 1024 --hold 96 --seed 291 --trial 1 || exit
) >results/nested_retry.jsonl
python -m checks.nested_report --extra
~~~
