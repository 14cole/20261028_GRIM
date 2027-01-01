# Assigning integration work to CPU cores

Use the 100 inch finned GRIM rocket, survey settings and the historical ordering. PEC includes the magnetic test. Loaded uses the two-current 100 + 15j Ω wall. Take the test leaf just left of the middle of the axial tree. The source leaves begin immediately to the right except in near, where they start at the test leaf. Numbered cases take the indicated number of initial test rows. Near uses 128. Control takes 24 scattered rows. Each method uses the same row and column IDs.

Row assigns contiguous sets of test currents to workers. Source splits the column currents instead. Natural assigns consecutive test triangles, spatial clusters their centroids and band uses reverse Cuthill–McKee on the test adjacency graph. The last three evaluate each physical triangle pair once. When two workers contribute to a test current, give each additional contribution its own row and add them in a fixed order after the barrier.

All selections use compressed sparse columns. Cache the selected source maps over the series as in a repeated set of row slabs. Include test selection, partition, zeroing, native assembly, any worker startup and extra additions. The ratio of visits to distinct pairs measures duplication. Extra gives the private complex rows in MB. Report medians over shuffled trials and high process MiB including control and preceding trials in the same process. Compare all entries against the original one-thread operator. Relative is the Frobenius change and peak is the largest change divided by the largest entry magnitude. These are matrix comparisons only.

## loaded, 4 GHz, 1 source leaves, 3 trials

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. Serial pilot with 4 partitions. One low-priority worker shared the machine with the fine beveled coating job. Do not interpret the pilot as parallel throughput. 75,024 currents in 16 strips. 4,680 columns in the first rectangle.

| Rows | Method | Visits | Slowest group, pairs | Extra MB | Wall s | CPU s | Wall ratio | CPU ratio | MiB | Relative | Peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 24 | row | 1.467 | 9,696 | 0.000 | 0.00911 | 0.00911 | 1.000× | 1.000× | 116.7 | 0 | 0 |
| 24 | source | 1.108 | 6,900 | 0.000 | 0.00760 | 0.00760 | 1.198× | 1.199× | 116.7 | 8.23e-17 | 4.58e-16 |
| 24 | natural | 1.000 | 6,464 | 1.797 | 0.00950 | 0.00950 | 0.959× | 0.959× | 116.7 | 1.47e-16 | 2.22e-16 |
| 24 | spatial | 1.000 | 6,464 | 0.899 | 0.00853 | 0.00853 | 1.068× | 1.068× | 116.7 | 1.01e-16 | 2.22e-16 |
| 24 | band | 1.000 | 6,464 | 0.449 | 0.00880 | 0.00892 | 1.035× | 1.021× | 116.7 | 7.27e-17 | 1.24e-16 |
| 64 | row | 1.567 | 21,008 | 0.000 | 0.02618 | 0.02618 | 1.000× | 1.000× | 129.4 | 0 | 0 |
| 64 | source | 1.108 | 13,800 | 0.000 | 0.01972 | 0.01967 | 1.328× | 1.331× | 129.4 | 8.38e-17 | 4.21e-16 |
| 64 | natural | 1.000 | 12,928 | 2.546 | 0.02646 | 0.02646 | 0.989× | 0.989× | 129.4 | 1.06e-16 | 3.95e-16 |
| 64 | spatial | 1.000 | 12,928 | 1.797 | 0.02544 | 0.02544 | 1.029× | 1.029× | 129.4 | 8.84e-17 | 1.97e-16 |
| 64 | band | 1.000 | 12,928 | 1.048 | 0.02586 | 0.02586 | 1.012× | 1.012× | 129.4 | 6.69e-17 | 1.97e-16 |
| 128 | row | 1.370 | 30,704 | 0.000 | 0.04651 | 0.04652 | 1.000× | 1.000× | 152.8 | 0 | 0 |
| 128 | source | 1.108 | 24,840 | 0.000 | 0.04147 | 0.04147 | 1.122× | 1.122× | 152.8 | 8.53e-17 | 4.21e-16 |
| 128 | natural | 1.000 | 22,624 | 5.391 | 0.08731 | 0.06409 | 0.533× | 0.726× | 152.8 | 1.11e-16 | 3.95e-16 |
| 128 | spatial | 1.000 | 22,624 | 2.845 | 0.05737 | 0.04588 | 0.811× | 1.014× | 152.8 | 8.08e-17 | 1.97e-16 |
| 128 | band | 1.000 | 22,624 | 2.396 | 0.06578 | 0.04650 | 0.707× | 1.000× | 152.8 | 7.38e-17 | 1.97e-16 |
| control | row | 1.179 | 19,392 | 0.000 | 0.01919 | 0.01900 | 1.000× | 1.000× | 152.8 | 0 | 0 |
| control | source | 1.108 | 17,940 | 0.000 | 0.04747 | 0.04747 | 0.404× | 0.400× | 152.8 | 1.82e-16 | 4.28e-17 |
| control | natural | 1.000 | 16,160 | 0.973 | 0.01756 | 0.01756 | 1.093× | 1.082× | 152.8 | 9.23e-17 | 1.19e-17 |
| control | spatial | 1.000 | 16,160 | 0.674 | 0.01827 | 0.01827 | 1.050× | 1.040× | 152.8 | 7.78e-17 | 1.06e-17 |
| control | band | 1.000 | 16,160 | 0.150 | 0.02006 | 0.02006 | 0.957× | 0.947× | 152.8 | 3.44e-17 | 5.48e-18 |
| near | row | 1.370 | 30,856 | 0.000 | 0.45435 | 0.45387 | 1.000× | 1.000× | 152.8 | 0 | 0 |
| near | source | 1.119 | 25,056 | 0.000 | 0.32347 | 0.32326 | 1.405× | 1.404× | 152.8 | 4.59e-17 | 4.21e-17 |
| near | natural | 1.000 | 22,736 | 5.410 | 0.35237 | 0.35211 | 1.289× | 1.289× | 152.8 | 4.72e-17 | 8.17e-17 |
| near | spatial | 1.000 | 22,736 | 2.855 | 0.77228 | 0.63189 | 0.588× | 0.718× | 152.8 | 3.77e-17 | 8.17e-17 |
| near | band | 1.000 | 22,736 | 2.404 | 0.32200 | 0.31835 | 1.411× | 1.426× | 152.8 | 3.01e-17 | 8.17e-17 |

## Reproduce

[worker_pilot.jsonl](worker_pilot.jsonl).

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
(
nice -n 19 python -m checks.worker_trial loaded 4 --tiles 1 --workers 4 --tests 24 64 128 control near --repeats 3 --serial || exit
) >results/worker_pilot.jsonl
python -m checks.worker_report results/worker_pilot.jsonl
~~~
