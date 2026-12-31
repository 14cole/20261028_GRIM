# Compression sensitivity of the two-current surface

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. One process per sweep, four native and BLAS threads. Time includes remeshing through the field calculation and scoring. Peak memory is process RSS. The 100 inch finned body has exterior impedance 100 + 15j Ω at 3 GHz. Compare all 360 equatorial azimuths on the same survey discretization. This isolates algebraic effects. The impedance model, geometry and discretization have separate errors.

The historical [dense control](COATING.md) used 49,536 currents, 138.26 s and 5497.7 MiB, with relative residual 1.1e-12. Earlier concurrent work can affect this control time. The eight symmetry operations give four one-dimensional and one two-dimensional representation. The largest matrix has dimension 12,384. Change the maximum leaf width and requested local error, retaining automatic factor precision. There is no temporary disk in these comparisons.

Check VV and HH individually. The weak set is below 40 dB down from the joint dense peak. Cross-polarization vanishes by symmetry. Leak is the largest absolute cross amplitude. Report ΔF as the largest complex error relative to the joint control peak. See the [fields](skin_rank_fields.csv) and the [worst angles](skin_rank_errors.csv) for each case.

| Leaf | Tolerance | Wall s | MiB | Max rank | Factor MB | Residual | Worst dB | Weak worst dB | ΔF / peak | Leak m |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1280 | 1e-05 | 50.01 | 1364.2 | 946 | 638.1 | 1.625e-06 | 0.00027737 | 0.0015279 | 4.176e-07 | 4.49e-16 |
| 1280 | 3e-05 | 48.50 | 1372.7 | 860 | 593.8 | 5.347e-06 | 0.00074545 | 0.0076131 | 1.27e-06 | 4.49e-16 |
| 1280 | 6e-05 | 48.83 | 1368.8 | 809 | 565.0 | 1.291e-05 | 0.0012372 | 0.014407 | 2.192e-06 | 4.49e-16 |
| 1280 | 0.0001 | 43.74 | 1399.7 | 760 | 533.3 | 1.997e-05 | 0.0016698 | 0.025543 | 3.883e-06 | 4.49e-16 |
| 2048 | 1e-05 | 38.15 | 1333.7 | 946 | 641.0 | 1.419e-06 | 0.00020231 | 0.0031055 | 5.109e-07 | 4.49e-16 |
| 2048 | 3e-05 | 36.53 | 1386.0 | 837 | 597.5 | 4.62e-06 | 0.00061094 | 0.0041372 | 1.103e-06 | 4.49e-16 |
| 2048 | 6e-05 | 40.15 | 1371.6 | 805 | 569.9 | 1.101e-05 | 0.0010527 | 0.0094541 | 1.829e-06 | 4.49e-16 |
| 2048 | 0.0001 | 39.99 | 1362.0 | 756 | 553.4 | 1.574e-05 | 0.0018719 | 0.011143 | 4.476e-06 | 4.49e-16 |

## Timing and accuracy decision

The shortest recorded sweep was 36.53 s with maximum leaf 2,048 and local tolerance 3e-05. Across these trials, the largest changes were 0.0018719 dB through the floor and 0.025543 dB below it. Keep the default 1e−5. A wall with different loss, a deeper null or a resonance can be much more sensitive. Use larger blocks first when testing this geometry.

## Warnings and refusals

No run raised a diagnostic alert.

## Reproduce from tools/FULL_WAVE

These commands need the GRIM assembly example in the checkout. The report can also be regenerated from committed data by omitting `--collect`.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.coated_suite loaded dense --ghz 3 --options '{"quality":"survey","algorithm":"dense","threads":4}' >/dev/null
(
  python -m checks.coated_suite loaded scale1280_1e-5 --ghz 3 --reference dense --options '{"quality":"survey","algorithm":"symmetric","threads":4,"rank_tolerance":1e-05,"leaf_size":1280}' || exit
  python -m checks.coated_suite loaded scale1280_3e-5 --ghz 3 --reference dense --options '{"quality":"survey","algorithm":"symmetric","threads":4,"rank_tolerance":3e-05,"leaf_size":1280}' || exit
  python -m checks.coated_suite loaded scale1280_6e-5 --ghz 3 --reference dense --options '{"quality":"survey","algorithm":"symmetric","threads":4,"rank_tolerance":6e-05,"leaf_size":1280}' || exit
  python -m checks.coated_suite loaded scale1280_1e-4 --ghz 3 --reference dense --options '{"quality":"survey","algorithm":"symmetric","threads":4,"rank_tolerance":0.0001,"leaf_size":1280}' || exit
  python -m checks.coated_suite loaded scale2048_1e-5 --ghz 3 --reference dense --options '{"quality":"survey","algorithm":"symmetric","threads":4,"rank_tolerance":1e-05,"leaf_size":2048}' || exit
  python -m checks.coated_suite loaded scale2048_3e-5 --ghz 3 --reference dense --options '{"quality":"survey","algorithm":"symmetric","threads":4,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.coated_suite loaded scale2048_6e-5 --ghz 3 --reference dense --options '{"quality":"survey","algorithm":"symmetric","threads":4,"rank_tolerance":6e-05,"leaf_size":2048}' || exit
  python -m checks.coated_suite loaded scale2048_1e-4 --ghz 3 --reference dense --options '{"quality":"survey","algorithm":"symmetric","threads":4,"rank_tolerance":0.0001,"leaf_size":2048}' || exit
) >results/skin_rank.jsonl
python -m checks.rank_report --collect results/skin_rank.jsonl
~~~
