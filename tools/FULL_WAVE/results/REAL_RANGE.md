# Can the row basis use only real arithmetic?

The [first profile](compression_profile.jsonl) identified range projection and the update of the residual as the main costs for a large rectangle. Repeat on the largest sector of the survey mesh of the 100 inch finned conductor. Order supports by the longest axis. Sweep 360 monostatic equatorial angles. Retain the active incident columns after symmetry folding and the independent linear combination test.

* Complex uses the usual random signed sketches and Householder QR on the complex strip A.
* Real uses the same range algorithm on the interleaved real and imaginary columns. One real basis Q approximates both. Adjacent columns of the short matrix are recombined as complex pairs.
* Plane first divides rows by exp(±ikz), choosing the sign from the order of the two intervals and z along the long axis. Restore that phase in the left basis.
* Moment instead rotates each row by half the argument of the sum of squared complex values over regularly spaced columns, favoring the real axis. Restore it after compression.

Retain both final factors in complex64. Real projections save multiplication work per column of Q. They can require more columns for oscillatory waves. A larger rank can increase factor storage or force a dense fallback.

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker and one BLAS thread sharing a four-core quota with other runs. Each comparison uses three trials in varying order. Times are medians. Project measures CPU inside the projection and update, including the norm and all passes. Errors and peak RSS use maxima. RSS includes the dense input and the additional validation work in the same process.

## Whole sector with a direct factor

Factor the entire ordered sector and evaluate all retained columns. One process per trial, starting after the matrix read and permutation. Use leaves at 1,024, up to 38% rank at each square join, 96 columns per range increment and 1e−5 relative tolerance without trimming the final increment. CPU ratio is complex time divided by trial time. Root ranks are upper and lower. Residual is the largest relative column norm against the uncompressed double matrix. For each active excitation use its receiving test on this one sector. Compare with a double dense solve of the same meshed problem. Band extends to −40 dB of this sector peak. Weak means lower. ΔF is the largest absolute complex difference divided by peak. These responses are partial contributions before adding other symmetry sectors.

| GHz | Method | Root ranks | Wall s | CPU s | Project CPU s | CPU ratio | MiB | Factors MB | Residual | Band dB | Weak dB | ΔF |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | complex | 192 × 192 | 2.517 | 1.098 | 0.264 | 1.000 | 304.3 | 38.06 | 3.048e-06 | 4.7423e-05 | 0.00012627 | 1.273e-07 |
| 2 | real | 288 × 288 | 3.838 | 1.598 | 0.300 | 0.687 | 306.0 | 43.29 | 2.033e-06 | 6.9134e-05 | 0.00015599 | 1.203e-07 |
| 2 | plane | 288 × 288 | 3.517 | 1.527 | 0.292 | 0.719 | 307.2 | 43.29 | 2.056e-06 | 3.3732e-05 | 0.00010745 | 9.156e-08 |
| 2 | moment | 288 × 288 | 2.389 | 1.326 | 0.211 | 0.828 | 307.2 | 43.29 | 2.229e-06 | 3.1538e-05 | 0.00013177 | 9.047e-08 |
| 3 | complex | 288 × 288 | 14.393 | 9.438 | 4.052 | 1.000 | 1294.0 | 146.73 | 4.471e-06 | 5.0297e-05 | 0.00029251 | 1.168e-07 |
| 3 | real | 384 × 384 | 21.364 | 10.559 | 2.640 | 0.894 | 1294.0 | 172.62 | 3.865e-06 | 3.9179e-05 | 0.00044152 | 1.546e-07 |
| 3 | plane | 384 × 384 | 21.642 | 8.862 | 2.240 | 1.065 | 1294.0 | 172.62 | 3.478e-06 | 4.6575e-05 | 0.00036823 | 1.025e-07 |
| 3 | moment | 384 × 384 | 32.894 | 10.339 | 2.832 | 0.913 | 1293.9 | 172.62 | 3.72e-06 | 3.0001e-05 | 0.00027988 | 1.499e-07 |

## Separate rectangles

Number groups from zero. Use tolerance 4.5e−6, batch 96 and the usual final trim with a common storage limit of 78%. On failure retain the full single matrix. The error then vanishes and time includes the rejected work. Reconstruct each accepted product in complex128 and compare with the complete complex64 input. Error is relative Frobenius norm. Largest entry Δ divides the maximum absolute change by the largest absolute entry. Use one process per frequency, so RSS includes previous rectangles.

| GHz | Block | Method | Shape | Rank | Storage % | Wall s | CPU s | Project CPU s | MiB | Error | Largest entry Δ |
|---:|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 0,1 of 2 | complex | 1344 × 1344 | 159 | 23.66 | 0.1222 | 0.1218 | 0.0806 | 238.1 | 3.729e-06 | 3.112e-06 |
| 2 | 0,1 of 2 | real | 1344 × 1344 | 218 | 32.44 | 0.1537 | 0.1344 | 0.0890 | 238.1 | 3.811e-06 | 7.207e-07 |
| 2 | 0,1 of 2 | plane | 1344 × 1344 | 209 | 31.10 | 0.1656 | 0.1358 | 0.0822 | 238.1 | 3.869e-06 | 1.174e-06 |
| 2 | 0,1 of 2 | moment | 1344 × 1344 | 214 | 31.85 | 0.2907 | 0.2703 | 0.1494 | 238.1 | 3.744e-06 | 1.336e-06 |
| 2 | 0,1 of 4 | complex | 672 × 672 | full | 100.00 | 0.0935 | 0.0867 | 0.0570 | 238.1 | 0 | 0 |
| 2 | 0,1 of 4 | real | 672 × 672 | full | 100.00 | 0.0502 | 0.0502 | 0.0292 | 238.1 | 0 | 0 |
| 2 | 0,1 of 4 | plane | 672 × 672 | full | 100.00 | 0.1551 | 0.1307 | 0.0776 | 238.1 | 0 | 0 |
| 2 | 0,1 of 4 | moment | 672 × 672 | full | 100.00 | 0.1301 | 0.0998 | 0.0495 | 238.1 | 0 | 0 |
| 2 | 2,3 of 4 | complex | 672 × 672 | 175 | 52.08 | 0.0887 | 0.0429 | 0.0226 | 238.1 | 2.307e-06 | 1.222e-06 |
| 2 | 2,3 of 4 | real | 672 × 672 | 199 | 59.23 | 0.0529 | 0.0486 | 0.0270 | 238.1 | 3.483e-06 | 5.685e-07 |
| 2 | 2,3 of 4 | plane | 672 × 672 | 192 | 57.14 | 0.0361 | 0.0273 | 0.0155 | 238.1 | 3.594e-06 | 8.304e-07 |
| 2 | 2,3 of 4 | moment | 672 × 672 | 192 | 57.14 | 0.0216 | 0.0216 | 0.0100 | 238.1 | 4.182e-06 | 1.04e-06 |
| 2 | 0,2 of 8 | complex | 336 × 336 | full | 100.00 | 0.0061 | 0.0061 | 0.0032 | 238.1 | 0 | 0 |
| 2 | 0,2 of 8 | real | 336 × 336 | full | 100.00 | 0.0055 | 0.0055 | 0.0033 | 238.1 | 0 | 0 |
| 2 | 0,2 of 8 | plane | 336 × 336 | full | 100.00 | 0.0045 | 0.0045 | 0.0017 | 238.1 | 0 | 0 |
| 2 | 0,2 of 8 | moment | 336 × 336 | full | 100.00 | 0.0056 | 0.0056 | 0.0026 | 238.1 | 0 | 0 |
| 2 | 0,7 of 8 | complex | 336 × 336 | 17 | 10.12 | 0.0078 | 0.0050 | 0.0022 | 238.1 | 3.815e-06 | 1.258e-05 |
| 2 | 0,7 of 8 | real | 336 × 336 | 34 | 20.24 | 0.0249 | 0.0094 | 0.0026 | 238.1 | 3.51e-06 | 7.018e-06 |
| 2 | 0,7 of 8 | plane | 336 × 336 | 31 | 18.45 | 0.0035 | 0.0035 | 0.0010 | 238.1 | 3.549e-06 | 6.024e-06 |
| 2 | 0,7 of 8 | moment | 336 × 336 | 32 | 19.05 | 0.0040 | 0.0040 | 0.0011 | 238.1 | 3.563e-06 | 8.437e-06 |
| 3 | 0,1 of 2 | complex | 3093 × 3093 | 218 | 14.10 | 2.5818 | 1.5203 | 1.3342 | 928.9 | 3.705e-06 | 1.159e-06 |
| 3 | 0,1 of 2 | real | 3093 × 3093 | 340 | 21.99 | 1.5598 | 0.8881 | 0.6360 | 928.9 | 3.352e-06 | 4.621e-07 |
| 3 | 0,1 of 2 | plane | 3093 × 3093 | 329 | 21.27 | 1.4867 | 1.0265 | 0.7274 | 928.9 | 3.396e-06 | 4.573e-07 |
| 3 | 0,1 of 2 | moment | 3093 × 3093 | 333 | 21.53 | 2.5656 | 1.4734 | 1.0984 | 928.9 | 3.451e-06 | 5.881e-07 |
| 3 | 0,1 of 4 | complex | 1547 × 1547 | 497 | 64.25 | 0.8625 | 0.7830 | 0.6389 | 928.9 | 3.688e-06 | 7.175e-07 |
| 3 | 0,1 of 4 | real | 1547 × 1547 | full | 100.00 | 0.6575 | 0.5314 | 0.3158 | 928.9 | 0 | 0 |
| 3 | 0,1 of 4 | plane | 1547 × 1547 | full | 100.00 | 0.7977 | 0.4900 | 0.4025 | 928.9 | 0 | 0 |
| 3 | 0,1 of 4 | moment | 1547 × 1547 | full | 100.00 | 0.7744 | 0.4447 | 0.3382 | 928.9 | 0 | 0 |
| 3 | 2,3 of 4 | complex | 1546 × 1546 | 205 | 26.52 | 0.3416 | 0.2628 | 0.2100 | 928.9 | 3.867e-06 | 1.16e-06 |
| 3 | 2,3 of 4 | real | 1546 × 1546 | 306 | 39.59 | 1.3188 | 0.3217 | 0.2433 | 928.9 | 3.765e-06 | 4.297e-07 |
| 3 | 2,3 of 4 | plane | 1546 × 1546 | 295 | 38.16 | 0.4899 | 0.3806 | 0.2972 | 928.9 | 3.689e-06 | 3.635e-07 |
| 3 | 2,3 of 4 | moment | 1546 × 1546 | 297 | 38.42 | 0.5781 | 0.4359 | 0.2859 | 928.9 | 3.778e-06 | 3.78e-07 |
| 3 | 0,2 of 8 | complex | 774 × 773 | 171 | 44.21 | 0.0849 | 0.0586 | 0.0440 | 928.9 | 3.169e-06 | 4.382e-06 |
| 3 | 0,2 of 8 | real | 774 × 773 | 288 | 74.47 | 0.1189 | 0.0853 | 0.0413 | 928.9 | 3.995e-06 | 4.382e-06 |
| 3 | 0,2 of 8 | plane | 774 × 773 | 301 | 77.83 | 0.1322 | 0.1127 | 0.0756 | 928.9 | 3.644e-06 | 3.967e-06 |
| 3 | 0,2 of 8 | moment | 774 × 773 | full | 100.00 | 0.1017 | 0.0809 | 0.0499 | 928.9 | 0 | 0 |
| 3 | 0,7 of 8 | complex | 774 × 773 | 21 | 5.43 | 0.1069 | 0.0463 | 0.0315 | 928.9 | 3.533e-06 | 1.044e-05 |
| 3 | 0,7 of 8 | real | 774 × 773 | 41 | 10.60 | 0.0271 | 0.0169 | 0.0078 | 928.9 | 3.529e-06 | 9.532e-06 |
| 3 | 0,7 of 8 | plane | 774 × 773 | 39 | 10.08 | 0.0445 | 0.0216 | 0.0094 | 928.9 | 3.125e-06 | 6.42e-06 |
| 3 | 0,7 of 8 | moment | 774 × 773 | 39 | 10.08 | 0.1051 | 0.0488 | 0.0317 | 928.9 | 3.181e-06 | 7.712e-06 |

## Dense controls

Fresh process per frequency. Include meshing, preparation, assembly, dense complex128 factorization, substitution and saving the physical inputs. Check all residuals after the timer. The reference arrays and tested responses are stored in [the controls](range_control.jsonl) and [the tests](range_sector.jsonl).

| GHz | Currents | Columns | Wall s | CPU s | MiB | Residual |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 2,688 | 122 | 91.183 | 25.923 | 637.9 | 3.486e-15 |
| 3 | 6,186 | 165 | 268.008 | 101.971 | 2374.1 | 5.405e-15 |

## Reproduce from tools/FULL_WAVE

To rescore archived data run only the last line.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for g in 2 3; do nice -n 19 python -m checks.real_range prepare --ghz "$g" || exit; done >results/range_control.jsonl
for g in 2 3; do nice -n 19 python -m checks.real_range blocks --ghz "$g" --repeat 3 || exit; done >results/range_blocks.jsonl
(
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 0 --methods complex || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 0 --methods real || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 0 --methods plane || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 0 --methods moment || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 1 --methods moment || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 1 --methods plane || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 1 --methods real || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 1 --methods complex || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 2 --methods real || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 2 --methods moment || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 2 --methods complex || exit
  nice -n 19 python -m checks.real_range factor --ghz 2 --trial 2 --methods plane || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 0 --methods complex || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 0 --methods real || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 0 --methods plane || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 0 --methods moment || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 1 --methods moment || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 1 --methods plane || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 1 --methods real || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 1 --methods complex || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 2 --methods real || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 2 --methods moment || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 2 --methods complex || exit
  nice -n 19 python -m checks.real_range factor --ghz 3 --trial 2 --methods plane || exit
) >results/range_sector.jsonl
python -m checks.real_range_report
~~~
