# Does giving a spare CPU to the higher frequency help?

Shipping two one-core workers finished the 9 and 10 GHz airfoil sweep in 106.8 seconds on average, against 191.3 seconds serially with three cores (44.2% shorter). Giving 10 GHz a second CPU produced 108.0 seconds on average. It lost 4.2 seconds to the equal grants in the first triplet and saved 1.9 seconds in the reversed triplet. Keep the shipping schedule for this case.

## Complete GUI jobs

The columns show seconds from Run to verified final export, first saved frequency, 200 ms sampled summed process-tree resident memory, and mean CPU equivalents calculated from process user plus system CPU time. Each row started a fresh process.

| Run | CPU allocation (9 + 10 GHz) | Final export (s) | First frequency (s) | Peak RSS (GiB) | Mean CPU equivalents |
|---|---|---:|---:|---:|---:|
| A1 | 3 | 186.73 | 93.54 (9 GHz) | 1.422 | 1.54 |
| B1 | 1 + 1 | 108.16 | 96.34 (9 GHz) | 2.132 | 1.91 |
| C1 | 1 + 2 | 112.38 | 98.82 (10 GHz) | 2.234 | 2.19 |
| C2 | 1 + 2 | 103.59 | 98.19 (9 GHz) | 2.093 | 2.34 |
| B2 | 1 + 1 | 105.46 | 98.61 (9 GHz) | 2.034 | 1.95 |
| A2 | 3 | 195.89 | 98.99 (9 GHz) | 1.785 | 1.53 |

The input is the repository's airfoil.geo in inches, both channels and 181 monostatic angles from −90° to +90° inclusive. GHOST's Automatic solver certified the fine P3 mesh and the published CPU H-matrix backend on both frequencies in every run. The 9 GHz mesh had 2,272 panels and a 10,396-unknown fine system. At 10 GHz it had 2,502 panels and 11,434 fine unknowns. Every exported complex amplitude in the six arrays (724 per run) was bit-identical to A1.

The scalar records verify assembly thread and actual loaded BLAS pool counts of 3/3 in serial, 1/1 with equal grants, and 1/2 with split grants at 9/10 GHz. The normal forecast at two one-core workers required 2.661 and 3.032 GiB of solver RAM respectively, and no Dense residual disk. Repricing the entire 10 GHz solve under its extra CPU yielded 3.032 GiB again; the allocated cost score fell from 674.50 to 337.30. Both pooled configurations passed all grants before dispatch. None retried in the parent. Holding a larger CPU grant increased actual CPU consumption without a repeatable improvement in final wall time in these two pairs.

## Interpretation

The cold cost model predicts serial (407.31 units) ahead of split (547.03), then equal (674.50), under a three-slot allocation. The measurements reverse its prediction for serial versus either pool. Symbolic inverse thread scaling misses the benefit of overlapping independent hierarchical Compressed jobs on this geometry. The converse was previously measured on the 10,000-unknown Dense pentagon. A general switch to serial or to unequal grants from these scores would be premature. The first-result and peak-resident-memory costs are separately reported above.

## Reproduction and scope

Product source is main cd7b51d06ac2b4a2c888775193b5b0bcf4453b53. The runner scripts and predeclared plan were committed at acdf764. The standard GitHub x64 Linux runner had four logical CPUs on two physical cores and therefore could not test stock three-thread BLAS. It stopped at CPU preflight without numerical work (Actions run 46959445445). The measurements were made on a separate Linux x86-64 container pinned to four distinct physical CPU IDs, with a four-CPU cgroup quota, a 16 GiB cgroup memory limit and a 12 GiB solver ceiling. Other local numerical experiments stayed off this allocation. The GUI reserved one slot. This was one virtualized host with two observations per schedule. No Windows or physical 32 GiB machine ran the comparison. RSS sums can count shared pages more than once. Stages can nest and their totals can overlap.

Run job.py once per schedule and label in the order in PLAN.md, then score.py and stages.py as documented. The results directory contains timing, allocation and numerical-error scalars and the native-library identities. All six complex arrays were compared on the test machine. None was uploaded. The production tools tree and the distributed airfoil file match the pinned main revision.
