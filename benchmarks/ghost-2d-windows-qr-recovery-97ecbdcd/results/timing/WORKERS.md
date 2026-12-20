# Worker processes and tiled assembly

Among the original clean calls, 54 had a solver-process CPU counter flat for at least half a second. Of these, 54 used separately accounted worker processes. See [native memory](tree_native.csv). The main cost tables always use the solver-process CPU, working set and commitment. They exclude descendant counters. Process wall time covers the full wait.

## Separate repeated measurements

Each row is the median of six additional four-thread runs. Times are seconds. Memory values are MiB. The first solver time is the original measurement. The next is from the follow-up with a separate process-tree observer. CPU is the sum of final kernel and user times from retained Windows handles. The RSS and private sums use concurrent live samples. They are separate maxima, not sums of individual peaks. Shared pages can count more than once in RSS. Short-lived activity between samples can go unseen.

| Input | Arm | Original solver | Replay solver | Parent CPU | Children CPU | Tree CPU | Tree RSS | Tree private | Flat parent | Flat tree |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tiled4 | B | 19.20 | 19.35 | 17.83 | 34.33 | 52.23 | 1307.80 | 1774.55 | 2.49 | 0.06 |
| tiled4 | Q | 19.20 | 19.35 | 17.98 | 34.24 | 52.26 | 1301.49 | 1772.62 | 2.48 | 0.06 |
| tiled4 | R | 20.61 | 20.70 | 19.45 | 34.30 | 53.84 | 1334.67 | 1810.91 | 2.48 | 0.06 |
| wideasymP3 | B | 12.85 | 12.91 | 11.69 | 23.47 | 35.16 | 972.65 | 1449.70 | 2.33 | 0.06 |
| wideasymP3 | Q | 12.85 | 12.91 | 11.72 | 23.38 | 35.02 | 971.08 | 1449.11 | 2.33 | 0.06 |
| wideasymP3 | R | 14.00 | 14.07 | 13.84 | 23.41 | 37.30 | 1001.93 | 1480.61 | 2.33 | 0.09 |
| widebig640 | B | 29.56 | 29.75 | 28.76 | 52.09 | 80.84 | 1815.98 | 2278.46 | 2.61 | 0.06 |
| widebig640 | Q | 29.52 | 29.74 | 28.55 | 52.01 | 80.58 | 1816.58 | 2289.75 | 2.61 | 0.06 |
| widebig640 | R | 31.12 | 31.32 | 30.48 | 52.09 | 82.67 | 1846.02 | 2317.45 | 2.52 | 0.06 |

## Matching contrasts

The medians below use paired changes within the follow-up runs. Tree CPU includes child activity outside any flat interval. Δ is R minus the named control. Native and follow-up times are not pooled.

| Input | Control | Solver Δ % | CPU Δ % | RSS Δ MiB | Private Δ MiB |
| --- | --- | --- | --- | --- | --- |
| tiled4 | B | 6.98 | 3.25 | 26.87 | 36.36 |
| tiled4 | Q | 7.00 | 3.06 | 30.75 | 40.32 |
| wideasymP3 | B | 8.96 | 6.41 | 28.98 | 27.64 |
| wideasymP3 | Q | 8.90 | 6.49 | 30.09 | 30.81 |
| widebig640 | B | 5.30 | 2.34 | 30.47 | 39.07 |
| widebig640 | Q | 5.33 | 2.33 | 30.00 | 28.66 |

## Stack probes

These dedicated diagnostic runs add a Python observer thread. Wait samples contain a main-thread call to the tile process implementation, a future result and a wait. The CPU column counts descendants between the first and last observed waits, including any intervening work. These times are excluded from performance comparisons.

| Input | T | Arm | Worker count | Wait samples | All samples | CPU between waits |
| --- | --- | --- | --- | --- | --- | --- |
| tiled4 | 4 | B | 4 | 77 | 191 | 33.70 |
| tiled4 | 4 | Q | 4 | 73 | 192 | 33.53 |
| tiled4 | 4 | R | 4 | 87 | 233 | 36.59 |
| tiled1 | 1 | R | 0 | 0 | 292 | — |
| wideinner100 | 4 | R | 0 | 0 | 109 | — |
| wideasymP3 | 4 | B | 4 | 52 | 132 | 22.81 |
| wideasymP3 | 4 | Q | 4 | 53 | 132 | 23.20 |
| wideasymP3 | 4 | R | 4 | 53 | 141 | 22.70 |
| widebig640 | 4 | B | 4 | 123 | 308 | 53.05 |
| widebig640 | 4 | Q | 4 | 113 | 289 | 51.67 |
| widebig640 | 4 | R | 4 | 113 | 300 | 51.25 |

See [replays](tree_runs.csv), [medians](tree_medians.csv), [paired changes](tree_pairs.csv), [individual processes](tree_handles.csv), [sampled counters](tree_samples.csv.gz) and [Python stack locations](tree_stacks.csv.gz). Slot 0 is the actual solver. Later slots denote its observed descendants. The active array gives slot, cumulative CPU, working set bytes, private bytes and OS threads. Original samples of the tree are taken about once per second. Follow-up samples use a nominal 50 ms interval plus observer overhead. Each series retains its own counters and original labels.
