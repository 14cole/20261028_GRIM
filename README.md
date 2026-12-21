# G2D-0050 · Selective repair of inaccurate matrix blocks

**Recommendation · keep the current solver.** A local interpolation repair recovered a real rejected operator and used 9.9% less retained storage than globally tightening truncation on that case. Running the screen on every solve cost about 2% on the cleaner six-case timing repeat. The largest material errors survived. No automatic rollout, production patch, accuracy option or change in tolerances is proposed.

[Reproduce](REPRODUCE.md) · [Dense audits](results/accuracy.csv) · [Paired timings](results/timing.csv) · [8 GHz control](results/wing.json) · [Block errors](results/rows.csv) · [Analytic reference](results/annulus.csv) · [Smooth reference](results/physical.json) · [Tests](results/tests.txt)

Linux research on [main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4). Extends the [G2D-0049 diagnosis](https://github.com/14cole/20261028_GRIM/blob/37c28d75f5dae719b6170c4acdd670266a87a8b7/README.md). Numerical hooks and test fixtures pinned at [35d808b5](https://github.com/14cole/20261028_GRIM/tree/35d808b53201f73648dc9e64188da0f727fc4b5f). The final evidence revision adds a weighting timer and completes the reductions. No Windows activity or changes to product branches.

## What was actually repaired

An interaction list is a group of far matrix blocks represented together. Each trial examines calibration rows already computed during construction. The trial can change the candidate before the original integrity checks, independent validation draw and factorization. Near blocks are untouched. The research wrapper keeps the old rank for subsequent planning.

- **Local retention** measures each list's contribution to error relative to the unscaled exact row norm. Above 2e-12 it tries a tenfold smaller SVD cutoff on the same factors or short exact list. It keeps an improvement subject to a scaled error guard. This saved directions that truncation discarded, without any extra coefficient queries on the 16-case panel.
- **Interpolation repair** measures the scaled row error relative to the compression norm. The basic guard uses the row sum of absolute errors above 2e-12. The enhanced screen, called energy in the data, also checks the row 2-norm times the square root of the list width against 1.5e-12 in the same units. It uses the larger error across the two channels at each position. One refit can add up to eight initial positions, one per source interval. A refit is restricted to lists of at most 2²¹ entries. Both channels must satisfy the guards, and the worst sampled scaled contribution must fall by more than half. These are research triggers only.
- **Selective weighting** uses the existing weighted plan and activates weighted fitting where the extra row or column multiplier varies by at least a factor of two within a list. This is a separate prefit experiment. It compares with the existing weighted option. It does not combine the other repairs.

## Generalization

Each case has 361 monostatic headings including both endpoints and two channels, 722 columns. All same-mesh dense checks cover every row. The 16-case panel spans PEC, impedance boundaries, sheets, dielectric and magnetic media, coatings, nested bodies, separated or nearby bodies and sheets next to bodies. It has two members per family. The nine additional stresses include high contrast, offsets, larger discretizations and P2/P3 bases. The six weighting cases are a targeted subset of the nine. Do not pool these sets.

| Population | Treatment | Physical misses | Equilibrated misses | Field misses | Worst complex error |
|---|---|---:|---:|---:|---:|
| 16 cases, 11,552 columns per arm | Stock | 0 | 0 | 0 | 2.01e-11 |
| Same | Local retention | 0 | 0 | 0 | 2.07e-11 |
| Same | Enhanced interpolation | 0 | 0 | 0 | 2.01e-11 |
| 9 stresses, 6,498 per arm | Stock | 0 | 1,805 | 976 | 7.18e-9 |
| Same | Local retention | 0 | 1,444 | 685 | 1.18e-9 |
| Same | Enhanced interpolation | 0 | 1,805 | 977 | 7.18e-9 |
| 6 targeted, 4,332 per arm | Weighted | 0 | 0 | 0 | 9.16e-11 |
| Same | Selective weighting | 0 | 0 | 0 | 9.14e-11 |

The two residual limits are 1e-12. The tracked field comparison uses absolute complex difference divided by the peak of that polarization, with target 1e-10. Violations can overlap. The full-row equilibrated audit is external. The built-in sampled checks and condition gate passed even where that audit failed. The worst panel magnitude and phase differences against dense were below 2.7e-9 dB and 1.1e-8 degrees. No dense comparator sampled a null below −80 dB. Neither the research dB/phase thresholds nor a dynamic range policy were activated.

Local retention removed all 361 misses on insert35. The two contrast cases still missed all 722 each. The enhanced screen made 11 panel refit attempts and kept two. It left 14 of 16 field arrays bit-identical. On contrast40, the field count rose from 310 to 311. Selective weighting gave exactly the full weighted answer in four of six cases because it selected every list. The other two selected 44/56 and 46/56, without any retained storage saving. At contrast100 both weighted methods raised maximum rank from 50 to 69 and requests from 7.01 to 8.00 million. This rule does not isolate a cheap subset.

## Physical cross-checks

- A two-interface circular transmission problem at 1 GHz has a 0.1 m outer radius, 0.045 m core, shell permittivity 3.4 − 0.08i and core permittivity 100. The cylindrical expansion matches trace and scaled derivative for each mode. Orders 22 and 30 agree to within 1e-13. Doubling the polygon sides from 384 to 768 reduced the largest relative field error against the smooth series from 3.36e-4 to 8.45e-5. All methods preserved this convergence. On the finer mesh stock and local retention still missed 722 and 679 equilibrated checks respectively. Weighting cleared them and reduced the largest same-mesh field error from 1.21e-10 to 1.28e-11.
- The independent equivalent-source solution of the 3 GHz asymmetric two-interface body comes from the pinned 0049 study. Two source grids agree to 7.3e-15. Dense peak errors against the smooth field fall from 2.53e-4 to 6.48e-5 to 1.64e-5 at 3k, 6k and 12k unknowns. At 12k a fresh dense solve and the local repair agree to 9.02e-11 in the field. The repair still misses 594/722 equilibrated checks, worst 1.72e-12, after restoring 79 channel fits. The two- and four-thread dense references differ by 9.28e-13 of peak. The [prior controls](https://github.com/14cole/20261028_GRIM/blob/37c28d75f5dae719b6170c4acdd670266a87a8b7/tables/solution.csv) show 722 stock misses and zero weighted misses on that seed.

These two checks support the physical convergence observed on their meshes. Same-mesh algebraic agreement alone cannot establish physical accuracy across all materials.

## A repair that did work

The 8 GHz airfoil at 22,794 unknowns had a known failing list, node 140, with 356 rows and 1,069 columns. We checked all 22,794 columns of each of those rows for both polarizations. Stock had 26 TE and 48 TM rows above the scaled 1e-11 operator limit. Both local refits reduced the count to zero. Maximum scaled row error fell from 4.10e-11 to 7.16e-13.

| End-to-end solve | Lists refitted | Coefficient requests | Max rank | Retained MiB | Peak MiB | Solver s |
|---|---:|---:|---:|---:|---:|---:|
| Globally tighter SVD | 0 | 72,731,280 | 95 | 1,247.5 | 2,381 | 203.9 |
| Basic guard | 1 | 68,796,781 | 69 | 1,123.9 | 2,256 | 245.2 |
| Enhanced screen | 2 | 68,868,083 | 69 | 1,123.9 | 2,256 | 167.3 |

The enhanced screen refit nodes 140 and 243 out of 246 shared lists. Only node 140 received the exhaustive row audit. The field differed by 3.57e-12 of peak from the globally tighter control. No dense LU at this size. Each time is a single observation under differing load. The two local runs bracket the global time, so no speed claim is supported. The memory and coefficient reductions refer to the globally tighter successful control, never to a completed stock solve.

In [offline replay](results/sweep_rms.csv), six design seeds times 97 initial rank guesses produced nine failing fits. The [basic guard](results/sweep.csv) left six. The enhanced screen left zero. On 12 new seeds, five of 1,164 fits failed initially. The enhanced screen attempted ten refits, including five on passing fits, and all met the list target afterward. Queries rose 0.68%. This is one list with varying random draws and starting guesses. It cannot estimate a general detection rate. The explicit off-sample test in checks.py demonstrates the blind spot.

## Computational cost

Linux x86-64, Xeon Platinum 8573C, four-core CPU quota, 16 GiB cgroup, one solver thread per timing process. The benchmark forces hierarchical compression, uses identical input and validation draws and compares each fresh-process result with its audited field and operator statistics. The dense observer and the focused row diagnostic are excluded from these timings. All percentages are median paired relative changes. Peak is process RSS, retained is the sum of both operators, and shared geometry requests count once.

| Change and control | Pairs | Parent wall | Solver | H-matrix assembly | Factor | Peak | Retained |
|---|---:|---:|---:|---:|---:|---:|---:|
| Local vs stock, full panel | 48 | −0.41% | −0.67% | −1.29% | +0.28% | +0.24% | +0.20% |
| Enhanced vs stock, shared load | 12 | +0.60% | +0.93% | +1.33% | −2.98% | −0.07% | 0% |
| Enhanced vs stock, cleaner repeat | 12 | +1.98% | +2.03% | +2.14% | +0.89% | +0.25% | 0% |
| Selective vs full weighting | 12 | −0.19% | −0.03% | +0.90% | −1.24% | −0.02% | 0% |

The first series varied between −19% and +21% in solver time. It balances order across cases. The enhanced and weighting comparisons use both run orders per case. The first enhanced run on backed overlapped heavy diagnostics and took 38.5 s vs 12.5 s for its stock pair. All observations remain in the table. A later repeat on two distinct CPU affinities with no competing research jobs ranged from −5.5% to +7.0%. Neither local method established a general speedup. Timing resolution and operating system differences preclude a desktop speed forecast.

## Decision and limits

Keep local repair as a possible recovery path for a failed interpolation check. A future experiment could retain the failing row and isolate the responsible list during validation, rebuild once, then validate with new rows and original limits. Test previously unseen geometries and injected sparse faults. Keep a separate investigation for material imbalance. A larger retained rank cannot recover a direction that interpolation never sampled.

The [audit metadata](results/audit.json) preserve each solve and the reference linkage. Fourteen enhanced runs reuse the original dense comparison after exact identity checks. Eleven received new dense evaluations. The standalone solver suite passes in baseline and both corrected harnesses, including the fault tests. No evidence here supports loosening accuracy requirements, selecting a new default or guaranteeing detection of damage on an unsampled row. Larger bodies, desktop timing, pressure tests of the extra workspace, near-field accuracy, extremely deep nulls, reciprocity and energy balance still need independent coverage.
