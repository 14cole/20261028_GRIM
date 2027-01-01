# Reading shortened inverse blocks

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, 4 BLAS workers per process. Replay [the 18,756-current sector](TREES.md) on the airframe at 4 GHz with the same 128 independent right sides as in [DEFECT](DEFECT.md). The control for reaction errors uses all compressed strips with no further truncation for the inverse. Score the magnitude of each complex reaction against that control through 40 dB below peak, then score the weaker ones separately. Audit the full residual of each solved column in double precision against a reload of the stored input, before any 24-bit encoding or changes to the factorization. These errors apply to one part of the field on the same grid.

Before reads full factors, computes a rank cutoff from the right factor and then loads both factors again as needed. Prefix reads the shorter array directly when its layout permits. Rows also makes V row contiguous and Q column contiguous when writing QV. Hint computes the cutoff before storing the operator. Both combines those two changes with prefix reads. A different array layout can change the scaling groups with 24-bit packing. A hint applies only to a private copy of the inverse for a specific tolerance. The accurate residual product always uses the complete stored factors.

One process per line. Work is wall seconds from starting the scratch file transfers through the final projected residual check. Exclude loading the frozen input and checking the result against the unmodified tree. CPU sums all threads. Peak process RSS in MiB includes scoring. Reads count bytes copied from the work file, including reads satisfied from cache. MB is decimal.

| Method | Bits | Inverse | Write s | Factor s | Solve s | Work s | CPU s | MiB | Factor reads MB | Solve reads MB | Residual | Worst dB | Weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| before | 24 | 0.03 | 1.536 | 5.866 | 5.234 | 12.636 | 43.390 | 1152.9 | 577.264 | 1222.286 | 1.117e-06 | 2.583e-05 | 0.001144 |
| prefix | 24 | 0.03 | 1.328 | 4.334 | 5.666 | 11.328 | 39.949 | 1124.5 | 536.152 | 1222.286 | 1.117e-06 | 2.583e-05 | 0.001144 |
| hint | 24 | 0.03 | 1.740 | 11.825 | 7.427 | 20.991 | 76.282 | 1124.7 | 366.316 | 1222.286 | 1.117e-06 | 2.583e-05 | 0.001144 |
| rows | 24 | 0.03 | 1.578 | 4.742 | 5.655 | 11.975 | 41.989 | 1124.1 | 400.196 | 1222.286 | 1.117e-06 | 2.776e-05 | 0.001281 |
| both | 24 | 0.03 | 1.680 | 6.333 | 6.735 | 14.747 | 53.044 | 1124.3 | 230.361 | 1222.286 | 1.117e-06 | 2.776e-05 | 0.001281 |
| both | 24 | 0.03 | 2.552 | 6.753 | 4.246 | 13.551 | 44.921 | 1124.3 | 230.361 | 1222.286 | 1.117e-06 | 2.776e-05 | 0.001281 |
| rows | 24 | 0.03 | 1.488 | 4.407 | 6.228 | 12.122 | 43.134 | 1124.5 | 400.196 | 1222.286 | 1.117e-06 | 2.776e-05 | 0.001281 |
| hint | 24 | 0.03 | 1.677 | 3.659 | 5.051 | 10.387 | 36.127 | 1152.4 | 366.316 | 1222.286 | 1.117e-06 | 2.583e-05 | 0.001144 |
| prefix | 24 | 0.03 | 2.075 | 6.082 | 6.237 | 14.394 | 48.228 | 1152.8 | 536.152 | 1222.286 | 1.117e-06 | 2.583e-05 | 0.001144 |
| before | 24 | 0.03 | 1.862 | 5.839 | 5.557 | 13.259 | 45.100 | 1124.5 | 577.264 | 1222.286 | 1.117e-06 | 2.583e-05 | 0.001144 |
| before | 32 | 0.03 | 0.803 | 4.103 | 5.176 | 10.082 | 36.450 | 1123.8 | 714.239 | 1490.552 | 1.115e-06 | 2.87e-05 | 0.001238 |
| before | 24 | 0.002 | 1.340 | 5.389 | 3.333 | 10.062 | 35.392 | 1151.7 | 577.264 | 814.857 | 4.207e-07 | 1.647e-05 | 0.00147 |
| both | 32 | 0.03 | 1.965 | 6.080 | 5.475 | 13.521 | 47.527 | 1152.6 | 270.203 | 1490.552 | 1.115e-06 | 2.87e-05 | 0.001238 |
| both | 24 | 0.002 | 1.468 | 5.564 | 4.463 | 11.495 | 41.256 | 1151.4 | 271.237 | 814.857 | 4.23e-07 | 1.649e-05 | 0.00169 |

For each packing and tolerance divide the median before by the median for the stated variant. Treat small timing differences cautiously. File transfer savings are independent of cache hits.

| Bits | Inverse | Variant | Repeats | Factor reads ratio | All reads ratio | Work ratio | CPU ratio |
|---:|---:|:---|---:|---:|---:|---:|---:|
| 24 | 0.03 | prefix | 2 | 1.077× | 1.023× | 1.007× | 1.004× |
| 24 | 0.03 | hint | 2 | 1.576× | 1.133× | 0.825× | 0.787× |
| 24 | 0.03 | rows | 2 | 1.442× | 1.109× | 1.075× | 1.040× |
| 24 | 0.03 | both | 2 | 2.506× | 1.239× | 0.915× | 0.903× |
| 32 | 0.03 | both | 1 | 2.643× | 1.252× | 0.746× | 0.767× |
| 24 | 0.002 | both | 1 | 2.128× | 1.282× | 0.875× | 0.858× |

## Reproduce from tools/FULL_WAVE

Run the following or omit everything except the final line to use the committed records.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128
python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800
(
  python -m checks.prefix_trial before --threshold 0.03 || exit
  python -m checks.prefix_trial prefix --threshold 0.03 || exit
  python -m checks.prefix_trial hint --threshold 0.03 || exit
  python -m checks.prefix_trial rows --threshold 0.03 || exit
  python -m checks.prefix_trial both --threshold 0.03 || exit
  python -m checks.prefix_trial both --threshold 0.03 || exit
  python -m checks.prefix_trial rows --threshold 0.03 || exit
  python -m checks.prefix_trial hint --threshold 0.03 || exit
  python -m checks.prefix_trial prefix --threshold 0.03 || exit
  python -m checks.prefix_trial before --threshold 0.03 || exit
  python -m checks.prefix_trial before --threshold 0.03 --plain || exit
  python -m checks.prefix_trial before --threshold 0.002 || exit
  python -m checks.prefix_trial both --threshold 0.03 --plain || exit
  python -m checks.prefix_trial both --threshold 0.002 || exit
) >results/prefix_trials.jsonl
python -m checks.prefix_report
~~~
