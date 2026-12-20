# GHOST 2D · Native assembly and parallel frequency sweeps

**20 December 2026 · Linux research results · [Baseline 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)**

[Native source patch](native-p1.patch) · [Methods](METHODS.md) · [Reproduction](REPLAY.md) · [Review checklist](REVIEW.md) · [Verification output](tables/checks.txt)

**Prioritize the integrated native routines for cross-platform review.** Keep the scheduling work separate. The largest gains were on sweeps where the scheduler could prevent dense allocation retries. The full airfoil run used the existing mixed dense/compressed scheduling policy throughout. These measurements support further validation, with no change to production branches, defaults, thresholds or forecasts.

## Time to finish

Every row covers integer frequencies from 1 through 10 GHz, 361 azimuths from 0° through 360°, and VV and HH. Four CPU cores, automatic frequency workers, one sweep at a time. The RAM figures are sampled aggregate peak RSS, rounded to MiB. The comparison uses **lower elapsed time** relative to main.

| Case and requested cap | Main | Integrated native + scheduling | Less time | Peak MiB, main → combined |
|---|---:|---:|---:|---:|
| Airfoil, 13.68 GiB, reverse pair | 572.24 s | 536.26 s | 6.3% | 6,982 → 6,816 |
| Unequal lossy bodies, 3.40 GiB | 20.47 s | 13.71 s | 33.0% | 796 → 800 |
| Magnetic body, 3.40 GiB | 23.32 s | 19.84 s | 14.9% | 745 → 773 |
| Eccentric coating, 3.40 GiB | 16.65 s | 15.04 s | 9.7% | 744 → 685 |
| Same magnetic body, 13.68 GiB | 19.05 s | 8.84 s | 53.6% | 996 → 1,070 |

The airfoil row is one paired comparison of the integrated implementation. Material rows use two runs per arm. Two observations give limited precision, especially on the coating where the savings ranged from 0.6% to 18.9%. There is no consistent RAM reduction across these cases. [Individual measurements](tables/sweeps.csv) · [Ordered comparisons](tables/contrasts.csv) · [Medians by implementation](tables/summary.csv)

## Airfoil

- **Initial pair.** Standalone C prototype plus scheduling 561.29 s, then main 583.89 s. Elapsed time was 3.9% lower. Peak RSS was 6,417 vs 7,014 MiB.
- **Reverse pair.** Main 572.24 s, then integrated C plus scheduling 536.26 s. The sum of the operator stage over workers fell from 395.4 to 322.5 s (18.4%). Hierarchical assembly fell from 784.3 to 704.5 worker-seconds. These times overlap. Unchanged factorization also ran 10.6% faster, so the wall-time difference has more than one contributor.
- **Integrated native only.** 563.68 s, peak 8,368 MiB. The 2 GHz worker retried with compression and the 3 GHz worker stayed dense. The other four runs retried at 3 GHz. All five requested and received the same initial backend plan. The integrated native-only run had at most three jobs active together despite a four-worker pool.
- Every combined field matched the paired main result bit for bit. Both main digests matched each other. The native-only differences were confined to 2 and 3 GHz and reached 2.72e−12 of channel peak. Results span 2,996 to 28,466 unknowns.

About 52–56% of available core-seconds had a frequency assigned. Long gaps coincide with the inability to reserve another pending frequency alongside the largest grants. These traces identify a scheduling opportunity. They do not establish how far reservations can safely fall. A future study should price a mixed plan with fewer workers and larger thread teams without reducing any admission check. Compare it to the existing mixed plan on large asymmetric material cases too.

![Full airfoil worker timelines](tables/airfoil.svg)

[Airfoil per-frequency measurements](tables/airfoil.csv) · [Capacity](tables/capacity.csv) · [Planning](tables/plans.csv) · [All frequency records](tables/frequencies.csv)

## Separating the two improvements

| Case | Main | Native only | Schedule only | Both |
|---|---:|---:|---:|---:|
| Unequal bodies, 3.40 GiB | 20.47 | 17.36 | 14.81 | 13.71 |
| Magnetic, 3.40 GiB | 23.32 | 18.59 | 23.35 | 19.84 |
| Coating, 3.40 GiB | 16.65 | 17.82 | 17.06 | 15.04 |
| Magnetic, 13.68 GiB | 19.05 | 19.69 | 9.44 | 8.84 |

Seconds. The scheduling-only arm at 3.40 GiB ran once per geometry. Every other material cell ran twice.

- **Unequal bodies.** The scheduler switched three workers to two, allowing larger thread teams and better funded LU copies. Main and native alone had three failed attempts in each sweep. Scheduling alone and both completed without retries.
- **Magnetic, 13.68 GiB.** Pool width stayed four. The scheduler funded up to 0.25 GiB extra per worker within the available budget. Main retried 19 frequencies in two sweeps, native alone 16, scheduling alone and both zero. Native plus scheduling finished 5.6% and 7.1% faster than scheduling alone when both stayed dense.
- **Magnetic and coating, 3.40 GiB.** Scheduling kept the original width. The timing and fallback counts depend on live worker memory and job order. The magnetic native-only median beat the combination. The coated native-only median was **7.0% slower than main**. These are counterexamples to a universal gain.

## Direct assembly measurements

For [496 paired calls](bench/paired.csv) on actual block inputs, integrated native code cut elapsed time for the two changed routines from **6.39 to 3.12 s**. All **887,176 returned entries** matched numerically. Summed time fell 56.2% on ordinary touching batches and 42.1% on fixed near boxes. Measuring the native routine first or second gave the same direction of improvement, 47.9% and 54.0% respectively. These are warm in-process component measurements across all three material geometries at 5 GHz and the airfoil at 1 GHz. They exclude most solver work.

The separate [end-to-end smoke test](bench/smoke.jsonl) recorded 142 touching and 95 fixed native calls. Each of six dense and forced-compressed solves was bit-identical to its corresponding original. Maximum deviation from dense at 5 GHz was 2.06e−11 or less. The [compiled](bench/compiled.json), [old library](bench/older.json), [missing library](bench/missing.json) and [disabled](bench/disabled.json) comparisons each covered 46,656 entries with zero numerical differences. Only the compiled case used the new functions.

## Numerical validation

- [34 timed sweeps](tables/sweeps.csv) returned **245,480 complex samples** across 340 frequency solves. Every solver quality gate passed. No timed comparison exceeded the 1e−10 field target against its paired main sweep. The largest cross-run difference, 6.83e−11 on the unequal pair, arose when the backend changed. Against dense LU the worst pair error improved from 6.84e−11 on main to 2.29e−12 or less in the combined runs.
- [Airfoil 1](tables/air-lu-1.json), [2](tables/air-lu-2.json), [3](tables/air-lu-3.json) and [4 GHz](tables/air-lu-4.json) agreed with uncompressed, direct dense references within 1.24e−11. For 5–10 GHz the checks were against the original solver, without a separate dense reference.
- In the combined [coating](tables/coat-accuracy.json), [pair](tables/pair-accuracy.json), [magnetic](tables/magnet-accuracy.json) and [higher-budget magnetic](tables/generous-accuracy.json) replays, all **28,880 columns** passed external all-row residual checks. The worst physical and equilibrated backward errors were 2.85e−13 and 4.40e−13. These are replays. The two magnetic budgets use the same physical inputs, and some retry decisions varied.
- **Exception against dense LU.** All seven timed coated-body runs and the extra replay exceeded 1e−10 at the same seven VV angles at 10 GHz. The peak was 1.19445e−10. The verifier reports 56 comparisons over target because it counts all eight observations. [Single-frequency controls](tables/coat10.json) locate the misses at **343°–349°**. Turning angular reconstruction off left the same seven misses on the compressed path. Dense LU with automatic reconstruction passed. Changing reconstruction alone cannot fix this case. The largest magnitude and phase differences over timed and replay comparisons to dense LU were 3.89e−8 dB and 1.38e−7 degrees. No sample in this comparison was below −80 dB. The proposed 0.00001 dB and 0.00001° tests remain exploratory.
- [Cylinder series and convergence](tables/series.json) gave orders 2.00 and 2.00 for PEC, 2.03 and 2.01 for the lossy magnetic material. At 384 edges, the worst relative errors against the continuous solutions were 2.46e−4 and 4.03e−3. The much larger physical discretization error matters. There is no claim of 1e−10 physical accuracy on arbitrary geometries.
- [188 existing tests](bench/suite.txt), [seven scheduler tests](bench/width.txt) and [3,000 randomized grant scenarios plus a direct regression](bench/floor.txt) passed.

### High-contrast controls outside the timed sweeps

An additional [1 GHz check](tables/high-contrast.json) and a [1.13 GHz reproduction](tables/high-contrast-113.json) tested asymmetric nested dielectrics with relative core permittivity 100 and 400. On the latter material at 1.13 GHz, forced compression passed the solver gate while **496 of 722 fields** and **657 of 722 equilibrated residuals** missed the external limits. Peak field error was 1.55e−8. Automatic chose dense LU and passed in each case. Main and the combined build had identical fields and solution digests in each matched mode. The dense matrices matched as well. This pre-existing issue deserves a separate fix before using compression more aggressively to fit additional frequencies.

## Recommendation

1. Review and benchmark the integrated native patch on Windows in isolation. Require positive native call counts and old-library compatibility. Keep the fallback and unchanged accuracy limits.
2. Validate LU copy grants separately, especially with abundant RAM, where unnecessary retries dominated the two magnetic controls. Repeat the two-worker choice on larger unequal material cases.
3. Address weak-row compression error and field sensitivity on the supplied controls. Keep the mixed airfoil plan conservative until a faster policy demonstrates safe peak memory and equivalent physical accuracy.

No production changes were merged. The package includes research source, the small material inputs, verification utilities and compact results. It excludes binaries, generated solutions and local scratch files.
