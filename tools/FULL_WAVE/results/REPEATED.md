# Does the smaller inverse help when the time measurements alternate?

Linux x64, AMD EPYC 9V74 80-Core Processor. Four native and BLAS workers on a four-core quota. One process per trio. Use all permutations on the same loaded sector of the four GHz rocket as [the broader trial](THINNER.md). Take a clean copy of the tree from RAM for each method, write packed scratch blocks and use the same 128 incident columns and retained operator. Recheck full currents in double precision and score all 128 reactions after each solve. MiB is the largest process peak across the trio, including input copies and checks. Brief checks and report generation also shared the machine.

P uses leading rows. O orders rows by energy first. L takes the leading trim and diagonalizes the remaining covariance. Use the 0.03 inverse tolerance for all three. The accurate operator has the original tolerance for residual products. All times omit file preparation and the final independent check. CPU is summed over workers. Changes in dB are against the retained accurate reaction of this one sector.

| Order | Method | Factor s | Solve s | Total s | CPU s | Peak MiB | Factor MB | Residual | Worst dB | Weak dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| POL | prefix | 4.128 | 7.621 | 11.749 | 40.494 | 1933.8 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| POL | order | 5.192 | 6.257 | 11.449 | 43.056 | 1933.8 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| POL | leading | 9.690 | 10.579 | 20.269 | 62.074 | 1933.8 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |
| LOP | leading | 3.755 | 14.689 | 18.444 | 59.515 | 1941.8 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |
| LOP | order | 6.079 | 5.754 | 11.833 | 42.345 | 1941.8 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| LOP | prefix | 6.059 | 5.817 | 11.876 | 43.149 | 1941.8 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| OLP | order | 4.207 | 7.108 | 11.315 | 40.797 | 1935.7 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| OLP | leading | 5.554 | 7.124 | 12.677 | 46.904 | 1935.7 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |
| OLP | prefix | 5.556 | 6.152 | 11.708 | 43.258 | 1935.7 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| PLO | prefix | 4.598 | 4.803 | 9.401 | 34.243 | 1935.6 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| PLO | leading | 4.334 | 7.351 | 11.685 | 42.963 | 1935.6 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |
| PLO | order | 11.724 | 7.001 | 18.724 | 69.171 | 1935.6 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| LPO | leading | 5.956 | 5.866 | 11.822 | 43.608 | 1939.6 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |
| LPO | prefix | 3.662 | 9.172 | 12.833 | 47.985 | 1939.6 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| LPO | order | 10.604 | 5.082 | 15.687 | 56.043 | 1939.6 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| OPL | order | 7.831 | 7.668 | 15.500 | 57.824 | 1931.7 | 278.69 | 1.1e-06 | 2.3632e-05 | 0.0013281 |
| OPL | prefix | 4.719 | 10.295 | 15.014 | 54.331 | 1931.7 | 279.90 | 1.12e-06 | 2.5831e-05 | 0.0011436 |
| OPL | leading | 3.775 | 4.639 | 8.414 | 31.839 | 1931.7 | 270.27 | 1.61e-06 | 2.656e-05 | 0.001685 |

## Decision criterion

Require a paired median reduction of at least 10% for both elapsed time and CPU, and wins on both in at least 5 of 6 trios to justify further testing. Compute each reduction relative to the prefix in its own trio before taking medians. [Numerical records](inverse_repeat.jsonl).

| Method | Paired wall savings | Paired CPU savings | Wins | Advance |
|:---|---:|---:|---:|:---|
| order | -1.43% | -6.38% | 2 | no |
| leading | -16.29% | -16.95% | 2 | no |

## Repeat in tools/FULL_WAVE

Create the sector file and accurate solution as in [THINNER](THINNER.md). The final command needs only the retained records.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for batch in 1 2 3 4 5 6; do
  python -m checks.inverse_repeat "$batch" || exit
done >results/inverse_repeat.jsonl
python -m checks.inverse_repeat_report
~~~
