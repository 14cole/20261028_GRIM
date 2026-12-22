# G2D-0069 · Opus · Cost of condition estimation

**Recommendation: keep the merged scaling pass as a candidate for a later integration review. It passes every frozen criterion. Do not
promote the combined 0068 solver because of it.**

Most of the condition stage on the airfoil is not estimation. The solver rebuilds the whole stored matrix twice to compute scale factors,
and 0068's higher far ranks double the arithmetic of each rebuild. Doing both reductions in one rebuild cuts the stage by about 40% on both
engines and changes no result by a single bit. That is worth about 4% of an airfoil solve on main and 7% on the 0068 candidate.
On other geometry types tested the saving is negligible.

## Why the stage rose

Traced airfoil solves, both engines side by side, one thread each. Seconds are the two polarizations together.
Work per rebuild is the first polarization.

| GHz | Unknowns | Engine | Stage s | Scaling s | Share | Operator products s | Inverse applies s | Far entries, millions | Far Gflop per rebuild |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 11,452 | main | 5.23 | 3.87 | 74% | 0.73 | 0.56 | 122 | 27 |
| 4 | | 0068 | 7.51 | 5.80 | 77% | 1.02 | 0.63 | 121 | 56 |
| 6 | 17,120 | main | 11.54 | 9.07 | 79% | 1.34 | 1.03 | 282 | 52 |
| 6 | | 0068 | 17.22 | 14.51 | 84% | 1.62 | 0.99 | 281 | 123 |
| 8 | 22,794 | main | 19.76 | 16.48 | 83% | 1.79 | 1.35 | 501 | 93 |
| 8 | | 0068 | 31.13 | 26.88 | 86% | 2.59 | 1.53 | 497 | 220 |
| 10 | 28,466 | main | 33.45 | 29.11 | 87% | 2.36 | 1.82 | 797 | 189 |
| 10 | | 0068 | 50.19 | 44.52 | 89% | 3.38 | 2.10 | 795 | 346 |

- **Order and solve count are not the cause.** Unknowns, operator products, inverse applies and refinement steps are equal in every row pair.
- **Per-call cost is.** The scaling passes rebuild the same number of far entries, but from higher ranks. They account for 85 to 96% of the rise.
- Dense solves are not affected. In 0068's own table the whole rise sits on the seven hierarchical airfoil points, 4 to 10 GHz.
- The same rebuild also happens once during assembly (`hmatrix_norms`): 10.9 s on main and 17.3 s on 0068 at 8 GHz. That is outside
  this assignment and I did not change it.

## The change

`equilibrate` finds each column's largest scaled entry. `balanced_scaling` then rebuilds every block to form sums per row block. Those sums need
only the row scales while the blocks are being read. The column scale is one division afterwards. The prototype therefore forms both in
one rebuild. It also skips sums that `equilibrate` computes and throws away.

Mathematically nothing is approximated. In floating point, each reduction keeps the original products, chunk widths and
order, so the scale vectors are the same bits. The estimator, its probes, refinement, limits and all checks are untouched. There is no new option or constant.
The pass that finds row maxima cannot join, because the row scales must be complete before this one starts.

## Frozen decision rule

Fixed in [`FREEZE.md`](FREEZE.md) at commit `982fadba` before prototype timing.

| Requirement | Result | |
|---|---|---|
| Scaling, estimates and fields bit-identical in every run | 18 paired solves, 58 replayed cases, 50 separate digest checks, no difference | pass |
| Airfoil condition stage at least 20% faster | 39.8% on main, 41.1% on 0068 | pass |
| No shape's scaling more than 5% slower | None slower. Slowest ratio 0.96 | pass |
| Peak at most +1% by median, no case above +3% | Medians 0.0% and +0.2%, worst single pair +0.4% | pass |
| Airfoil whole solve not slower, 2% or more to matter | 5.6% faster on main, 8.0% on 0068 | pass |
| Edge checks and regression modules | All pass | pass |

## Whole airfoil solves

Automatic selection, 361 angles, VV and HH, one thread, three alternating fresh pairs, one pinned core per engine, both engines at once.
Medians. Changes are the median paired change, with the range over the three pairs.

| Engine | GHz | Condition stage s | Change | Whole solve s | Change | Stage saving as share of solve |
|---|---:|---|---|---|---|---:|
| main | 4 | 5.73 to 3.39 | -41% (-50 to -24) | 61.7 to 61.4 | -0.2% (-11.1 to +6.5) | 3.7% |
| main | 6 | 11.35 to 6.71 | -40% (-45 to -35) | 113.1 to 103.5 | -5.6% (-12.2 to -4.2) | 3.9% |
| main | 8 | 19.99 to 12.56 | -38% (-41 to -35) | 160.1 to 150.3 | -6.2% (-7.7 to -2.6) | 4.9% |
| 0068 | 4 | 7.60 to 4.85 | -36% (-40 to -25) | 51.5 to 50.4 | -0.5% (-6.2 to +2.2) | 5.3% |
| 0068 | 6 | 16.33 to 9.81 | -41% (-41 to -32) | 96.0 to 89.9 | -8.0% (-12.0 to -6.3) | 7.1% |
| 0068 | 8 | 30.14 to 17.40 | -42% (-47 to -42) | 142.6 to 125.3 | -12.3% (-13.0 to -12.1) | 8.9% |

**Use the last column, not the whole-solve change.** Stages the prototype does not touch also moved between runs, so the whole-solve
figures include noise. One pair in nine was slower on each engine, both at 4 GHz. The stage saving is 4.3% of the solve on main and 7.1%
on 0068 by median.

With the change, 0068's condition stage takes less time than unmodified main's (11 to 15% less by median). It is still 1.4 times main's
when both carry the change, because its ranks are higher.

Ranks, geometry coefficients, retained bytes, sampled errors, right-hand-side widths and warnings are equal within all 18 pairs.
Retained operator data is 501, 771 and 1,124 MiB on main and 628, 958 and 1,451 MiB on 0068, before and after.

## Scaling alone

Original and merged scaling alternated five times on the live operator of a normal solve. 29 cases on both engines, both polarizations.

| Set | Time ratio, merged over original |
|---|---|
| Airfoil 4, 6, 8, 10 GHz | 0.47 to 0.57 |
| Small airfoil (`foil`, 1,368 unknowns) | 0.54 to 0.55 |
| Airfoil 4 GHz with 4 threads | 0.51 to 0.54 |
| 24 other cases: strips, multilayers, contrast 400, near conductor, thin coating, 0068's two new shapes, panel | 0.81 to 0.96, median 0.90 |

**The large gain needs the balanced estimate.** The solver uses it only when a body's exterior boundary is split into interfaces that
meet at junctions, as on a partly coated body. In this set only the airfoil qualifies. The other shapes
have a single scaling pass, which takes 0.01 to 1.3 s. Removing its unused sums saves about 10% of that.
10 GHz has replays and a trace but no whole-solve pairs.

## Accuracy

Fields are bit-identical to each engine without the change, so its accuracy is inherited, misses included. My unmodified engines also
reproduce 0068's published field digests on all 36 panel runs that can be compared, and on seven of eight airfoil runs. The exception is main at 8 GHz: 0068's run used
306 right-hand-side columns and mine 190, because the batch width follows free memory. The condition estimate is still identical.

**Condition estimate against dense LU, same mesh, 22 shapes per engine.** Largest relative difference 2.8e-9 on main (`pecnear`) and
2.0e-9 on 0068 (`skew400`). These would matter only for an estimate that close to the limit.

**Fields against dense LU, 722 columns per case.** Every miss of the 1e-10 limit, all already present without the change:

| Case | Main misses | Main worst | 0068 misses | 0068 worst |
|---|---:|---:|---:|---:|
| `extreme` | 604 | 7.4e-10 | 0 | 6.2e-13 |
| `mantle` at 5 GHz | 9 | 1.6e-10 | 0 | 1.7e-11 |
| `skew400` | 361 | 4.3e-9 | 0 | 4.6e-13 |
| `pecnear` | 361 | 3.5e-9 | 184 | 2.4e-10 |

The `extreme` count and size match 0068's audit exactly, and the `skew400` and `pecnear` counts match its stress table. The `mantle` miss on
main is new to the record: 0068 published dense controls at other frequencies only.

**Backward errors.** The worst combined physical and dimensionless value is 2.0e-13 on main and 5.4e-13 on 0068. These cover all rows of the *stored*
operator plus 64 exact sampled rows. They are not a full-row check against the original equations, and the four cases above pass them while missing
the field limit. I ran no new full-row audit, reciprocity or series test: 0068's results apply where its fields are reproduced. There is no dense
reference for the airfoil at 4 GHz and above.

## Gate, cancellation and repeatability

`foil`, `strips` and `ecc`, both engines.

- A limit one float above the estimate accepts, an equal limit accepts and one float below rejects, as in the unmodified engines.
- Cancelling inside the merged pass propagates. The next solve in the same process gives identical results.
- Changing one stored coefficient during the pass raises `OperatorIntegrityError`.
- Repeats are identical. With 4 threads, `foil` on 0068 moves by 6e-15 in the estimate and 6e-16 in the field. The unmodified candidate does exactly the same.
- All 21 existing 2D modules pass on both engines, 188 tests each.

## Limits

- One Linux host, one BLAS and compiler build. Bit identity should be rechecked on Windows.
- Three pairs per point. Timing pairs ran two at a time. I did not measure throughput with more workers.
- Near-limit gate behaviour was tested by moving the limit to the estimate, not with a shape whose estimate is naturally near 1e6.
- G2D-0060's constraints stand. Its `strips` slowdown comes from building far bases twice and its circle needs a return to stock sampling. This change affects neither.
- Two smoke runs preceded the freeze and are not counted. An error in my checking script stopped 8 of the 88 dense-comparison runs after
  their solves. All were rerun and passed. They are listed in `results/harness-failures.txt`.

## Next

1. Cloud review of this revision.
2. If accepted, port the two edited functions to main as a small standalone change. It does not depend on 0068.
3. Separately consider the assembly norm pass, which repeats the same rebuild. On 0068 at 8 GHz it now costs as much (17.1 s) as the whole reduced condition stage (17.4 s).

## Files

`prototype/build69.py` edits pinned main (`9031e3af`) or the built 0068 candidate (`9ea0919b`) and refuses unexpected source. Hashes are in
`prototype/HASHES`. The 0068 sources match its published inventory; only the locally compiled libraries differ.
Results: `breakdown.txt`, `pairs.jsonl`, `replay.txt`, `replay-4-threads.txt`, `against-dense.csv`, `identity.csv`, `edges.jsonl`, `regression.txt`.
