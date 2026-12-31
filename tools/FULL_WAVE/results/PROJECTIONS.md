# Projecting physical rows into symmetry sectors

Linux x64, AMD EPYC 9V74 80-Core Processor, one thread. These low-priority processes shared a four-core host with a large sweep and meridian checks. The CPU column reduces the effect of scheduling delays. Clocks start after assembling the common input and allocating the common destination buffers. Preparatory work on the maps is timed. MiB is peak process RSS for the run, including the control, input and results.

Use 112 physical rows of the 4 GHz assembly rocket on the survey mesh with 37512 source columns. Each trial projects them through 6 signed maps into all sectors, with permuted and signed output rows. A natural column order comes from assembly. The axial order groups columns around their common orbit representative. Compare every complex entry against a SciPy sparse multiply. The operation order of the six methods is shuffled in each cycle.

Original branches on the sign. Signed flips the high bits of the pair of doubles. Forward packs active signed input indices. Grouped gathers inputs in order by destination. Unroll also specializes four and eight terms. Production calls the solver including its shape and sign checks. In Trial it used the original kernel. In Group and Repeat it chose signed or unroll according to clustering and row count. In Final it uses forward for large unclustered inputs. All kernels preserve summation order. The initial meridian check finished before Repeat and Final. The large impedance sweep was active throughout.

| Run | Layout | Method | Cycles | Median s | Median CPU s | MiB | Max absolute |
|:---|:---|:---|---:|---:|---:|---:|---:|
| Trial | natural | original | 4 | 0.8873 | 0.1916 | 308.1 | 0 |
| Trial | natural | signed | 4 | 0.7688 | 0.1525 | 308.1 | 0 |
| Trial | natural | forward | 4 | 0.6233 | 0.1640 | 308.1 | 0 |
| Trial | natural | grouped | 4 | 1.9671 | 0.3161 | 308.1 | 0 |
| Trial | natural | unroll | 4 | 1.1440 | 0.2854 | 308.1 | 0 |
| Trial | natural | production | 4 | 0.6889 | 0.2344 | 308.1 | 0 |
| Trial | axial | original | 4 | 0.2893 | 0.1736 | 436.3 | 0 |
| Trial | axial | signed | 4 | 0.3409 | 0.1779 | 436.3 | 0 |
| Trial | axial | forward | 4 | 0.1395 | 0.1266 | 436.3 | 0 |
| Trial | axial | grouped | 4 | 0.1507 | 0.1101 | 436.3 | 0 |
| Trial | axial | unroll | 4 | 0.0826 | 0.0681 | 436.3 | 0 |
| Trial | axial | production | 4 | 0.2349 | 0.1763 | 436.3 | 0 |
| Group | natural | original | 7 | 0.4662 | 0.1423 | 307.6 | 0 |
| Group | natural | production | 7 | 0.9267 | 0.1675 | 307.6 | 0 |
| Group | axial | original | 7 | 0.6426 | 0.1730 | 435.8 | 0 |
| Group | axial | production | 7 | 0.2267 | 0.0618 | 435.8 | 0 |
| Repeat | natural | original | 9 | 0.1950 | 0.1546 | 308.2 | 0 |
| Repeat | natural | signed | 9 | 0.1845 | 0.1412 | 308.2 | 0 |
| Repeat | natural | forward | 9 | 0.1339 | 0.1040 | 308.2 | 0 |
| Repeat | natural | unroll | 9 | 0.3649 | 0.2659 | 308.2 | 0 |
| Repeat | natural | production | 9 | 0.1981 | 0.1737 | 308.2 | 0 |
| Repeat | axial | original | 9 | 0.2018 | 0.1610 | 436.4 | 0 |
| Repeat | axial | signed | 9 | 0.1749 | 0.1356 | 436.4 | 0 |
| Repeat | axial | forward | 9 | 0.1730 | 0.1257 | 436.4 | 0 |
| Repeat | axial | unroll | 9 | 0.0735 | 0.0567 | 436.4 | 0 |
| Repeat | axial | production | 9 | 0.0719 | 0.0574 | 436.4 | 0 |
| Final | natural | original | 9 | 0.1896 | 0.1446 | 308.8 | 0 |
| Final | natural | production | 9 | 0.1286 | 0.1067 | 308.8 | 0 |
| Final | axial | original | 9 | 0.1420 | 0.1104 | 436.9 | 0 |
| Final | axial | production | 9 | 0.0753 | 0.0553 | 436.9 | 0 |

## Repeat

With Zig 0.13.0 on PATH, run in tools/FULL_WAVE. The first measurement used the solver at 6ee9a12 with the new benchmark files. On later revisions use the original mode to reproduce the earlier calculation.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m checks.projection_trial > results/projection_trial.jsonl
python -m checks.projection_trial --modes 0 5 --cycles 7 > results/projection_after.jsonl
python -m checks.projection_trial --modes 0 1 2 4 5 --cycles 9 > results/projection_repeat.jsonl
python -m checks.projection_trial --modes 0 5 --cycles 9 > results/projection_final.jsonl
python -m checks.projection_report
```
