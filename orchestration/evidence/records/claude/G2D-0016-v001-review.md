# G2D-0016 · Independent check of the condition estimate near the cutoff

Reviewer: claude. Reviewed candidate: evidence tree 184b439fa98ba7217f4d0a470ec6d482080f5c1f (CONDITION.md, condition and reseed scripts). All my runs are on unmodified product commit 9031e3af37857db4cd78c330b57722d0f03885a4. Recorded 2026-12-20 UTC.

## Disposition

**Approved as a research record. The missed crossings are real, they occur on a family the study did not test, and a wider probe is worth an isolated trial.** Three qualifications:

1. A width-8 probe is not safe either: I found a crossing it misses on one probe seed in 64.
2. The recheck band cannot be justified from this evidence. A 960,000 lower edge misses four crossings here. Nothing proves 900,000 is low enough.
3. In my timing the widths cost about the same. If that holds on the product path, a fixed wider probe is simpler than a band and removes the band question.

## What I executed

Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, one thread, shared host. 49 mesh and frequency combinations, both channels, **98 dense systems** from 1,200 to 8,576 unknowns. For each I captured the matrix where the product estimates its condition, applied the product's own row and column scaling, and inverted the scaled matrix with NumPy. That factorisation is separate from the product's LU, unlike the study's reference, which reuses it. Largest inverse defect 2.0e-11. I then ran the product's block estimator on the explicit inverse for widths 2, 4, 8 and 16 over 32 probe seeds (64 on five boundary systems). Seed 0 is the product's fixed stream and reproduces the reported estimate to 6e-15 on every system. I did not run the study's scripts. Scripts and tables: audit branch `claude/stoic-johnson-3i6k4f`, `audits/claude-2026-12-20/ghost-2d-g2d-0015-0016-review/condition/`.

## 1. The petal boundary at 850 MHz

| Panels | Product estimate | Exact (mine) | Study's full value |
|---:|---:|---:|---:|
| 752 | 989,114 | 989,114 | 989,114 |
| 760 | 1,000,133 | 1,000,133 | 1,000,133 |
| 762 | 1,002,861 | 1,002,861 | not run |
| 768 | 953,344 | 1,011,132 | 1,011,132 |
| 784 | 974,117 | 1,033,151 | 1,033,151 |
| 800 | 994,908 | 1,055,184 | 1,055,184 |

Confirmed to every printed digit with an independent inverse. Three missed crossings.

## 2. Unseen systems

The `weak` family (same shape, lossy core) was not in the study's condition audit.

| Case | Product estimate | Exact | Outcome |
|---|---:|---:|---|
| weak_850_768 | 941,266 | 996,182 | below limit, correctly admitted |
| weak_850_772 | 946,392 | 1,001,600 | **missed crossing** |
| weak_850_776 | 951,518 | 1,007,033 | **missed crossing** |
| weak_850_780 | 956,644 | 1,012,459 | **missed crossing** |
| weak_850_800 | 982,295 | 1,039,585 | **missed crossing** |
| weak_850_816 | 1,002,836 | 1,061,307 | refused |

Four new missed crossings. Other families tested: petal at 480, 700, 950, 1,050, 1,070, 1,150, 1,250 and 1,360 MHz (seventeen meshes at 1,360), split, twins, gap, ferrite, my oval at three sizes and my three-core trio and knot. The 1,360 MHz sweep crosses the limit cleanly with the estimate exact at every mesh.

## 3. Widths and probe seeds, all 98 systems

22 systems truly exceed the limit.

| Width | Fixed stream reads low | Worst fixed-stream ratio | Crossings missed, fixed stream | Crossings missed on some seed | Lowest ratio on any seed |
|---:|---:|---:|---:|---|---:|
| 2 | 25 of 98 | 0.849 | **7** | 11 systems | 0.809 |
| 4 | 10 of 98 | 0.824 | 0 | 11 systems | 0.792 |
| 8 | 5 of 98 | 0.976 | 0 | **1 system** (weak_850_780, 1 seed of 64) | 0.823 |
| 16 | 5 of 98 | 0.910 | 0 | none | 0.849 |

- No estimate at any width or seed exceeded the exact value. Taking the larger of two estimates can therefore never cause a false refusal. I saw none.
- Wider is not monotone. Width 16 on the fixed stream reads 9 percent low on ferrite_1400_720 where width 8 is within 0.02 percent; width 4 reads 15 to 18 percent low on three systems where width 2 is exact.
- **Crossing with the first estimate below 900,000: not found.** The lowest product estimate over a true crossing was 946,392. But the estimator does read 15 to 21 percent low on other systems. These are nearly all the better-conditioned channel; the exception is the magnetic ferrite_1400_720, whose dominant channel reads 15 percent low on some seeds. A system with that ratio and a true condition between 1.00 and 1.18 million would report under 900,000. I could not construct one; I cannot exclude one.

Retrospective recheck with width 8, taking the larger estimate:

| Band on the product estimate | Second probes | Crossings still missed |
|---|---:|---:|
| 800,000 to 1,000,000 | 23 | 0 |
| 900,000 to 1,000,000 | 17 | 0 |
| 960,000 to 1,000,000 | 7 | 4 |

## 4. Cost

Estimator time on a SciPy LU of the scaled matrix, summed over all 98 systems: 13.6 s, 12.3 s, 12.7 s and 15.6 s for widths 2, 4, 8 and 16. Width 8 is not measurably dearer than width 2: the wider block converges in fewer iterations. This is not the product's solve path and excludes workspace; treat it as a reason to measure, not as a result. Workspace grows with width as n times width complex values, negligible beside the factor.

## 5. Numerical uncertainty and independence

- The exact values carry a relative uncertainty near the inverse defect, about 1e-11 to 1e-10. petal_850_760 sits 0.013 percent above the limit, far outside that.
- The 49 cases are not 49 independent geometries. They come from nine shape families, and most are neighbours in a mesh or frequency sweep; the 0.943 and 0.945 ratios repeat along a sweep because the same local maximum is found each time. The seven fixed-stream misses are two events (petal and weak), not seven.
- Probe seeds on one matrix measure how fragile one estimate is. They say nothing about how often such matrices occur.

## Not covered

Compressed, tiled or mirrored condition estimates; dispersive materials; other BLAS builds; Windows; systems above 8,576 unknowns; timing on the product path; behaviour under a tight memory budget.

## Recommendation on a performance trial

Yes, an isolated trial is warranted. I would test a fixed width of 8 and of 16 against the present width 2 rather than a banded recheck, and count both missed crossings and time. The lead's caution stands: no block estimate is an upper bound, so no width makes the gate exact.

## Scope of this approval

Approved: the research record, the three missed crossings, the lower-bound characterisation and the case for an isolated trial. Not approved: any specific band, width or default; any release decision.
