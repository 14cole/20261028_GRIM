# G2D-0032 · Bounded repair of several interaction lists

[Prior single-list experiment](https://github.com/14cole/20261028_GRIM/blob/bf8455f9c3c1191b3c95b93077433de415e40120/REFINEMENT.md) · [Research code](scripts/multilist.py) · [Two lists](raw/medium-two.json) · [Tiled fallback](raw/medium-reject.json) · [Three lists](raw/grain-three.json)

**Recommendation.** Keep a bounded repair as a candidate for selective recovery. Hold automatic selection. In the matched failure experiment it saved time but used more peak RAM. A clean assembly was faster. All failures here were induced. These data establish feasibility and give no estimate of how often real models will benefit.

## Comparison at 2,000 unknowns

Asymmetric offset inclusion, relative permittivity 12, surrounding dielectric 3.4−0.08i, 1 GHz, P1, 361 angles per polarization, automatic RHS compression. Three fresh processes per arm in rotated order, without dense audit hooks. All timed fields matched the corresponding separately audited run bit for bit. The comparison uses the corrected research overlay and weighted fitting throughout. “Untouched” means no new challenge or repair hooks on that overlay.

| Path | Wall s, median [range] | Assembly s | Factor s | Peak RSS MiB, median [range] | Reported retained MiB | Max inverse rank |
|---|---:|---:|---:|---:|---:|---:|
| Clean, untouched | 7.48 [7.37–7.75] | 4.45 | 0.60 | 277 [277–279] | 97.4 | 87 |
| Clean, harness installed | 7.71 [7.68–8.06] | 4.72 | 0.62 | 277 [277–278] | 97.4 | 87 |
| Challenge, ordinary tiled fallback | 15.53 [14.98–17.57] | 11.47 | 1.03 | 245 [243–246] | 123.8 | 96 |
| Same challenge, bounded repair | 11.75 [10.91–11.76] | 8.44 | 0.63 | 287 [285–288] | 108.9 | 87 |

Recovery was 24.3% faster, peak RSS 17.0% higher. The fallback spooled tiles, which helps explain why its peak was lower despite more retained bytes. The clean harness difference of roughly 3% includes the injection instrumentation. Assembly timings are inclusive and overlap other profile entries. Do not sum them. The recorded coefficient counts sum the two channel reports, which can both include shared queries. They were 7.18M clean, 19.43M fallback and 10.21M repaired. Exact replacements and extra checks added 759,000 coefficient evaluations per polarization at this size. Sample capture and dense reference work were excluded from timing.

The measured complex field differences from identical-mesh dense LU were 2.48e-12 clean, 3.57e-14 tiled and 2.46e-12 repaired. Tiled fallback was numerically closer on this problem. A successful unchallenged solver should never perform this repair.

## Trigger and bounds

1. Leave calibration rows intact and deliberately bias two or three fitted lists on the remaining rows by 2e-6 before their worker checksums. An additional [stress run](raw/trim-test.json) removed roughly the last quarter of factor directions on the non-calibration rows. These simulate approximation errors. A checksum failure must remain fatal.
2. Only enter after the normal independent operator sample rejects. For **every** failing row, compare physical and scaled errors, including oracle tails. Use the union of lists covering at least 80% in each failing metric while leaving less than 90% of the corresponding limit unattributed.
3. Allow at most three lists and 524,288 exact replacement entries per channel. At most 2,097,152 extras for the three complete sample queries. Preserve the full old allocation while charging replacement, indexing and workspace. Require unchanged layout and zero new oracle tails. Keep the shared retained-storage ledger.
4. Validate a private draft against the triggering rows, original calibration rows and two held-out draws (1751, 8147). Restore the original draw and test again. Verify both checksums and placement before publishing internally. No repeated attempts. A second channel failure prevents the pair returning. No spooled partner support.

The seven [negative controls](raw) on the 1,200-unknown grain rejected a one-list allowance, four affected lists, a smaller entry cap, insufficient storage, interruption in the second fetch, draft checksum damage and a failed second holdout. Each preserved the original layout, sample data, retained count and integrity. Those controls stop inside a test harness. Production exception routing after denial remains untested.

## Numerical evidence

For each repair, dense LU came from unmodified main. Each batch had its RHS compared exactly and all residual rows recomputed with the dense matrix for every returned solution. No failures of the physical, equilibrated, field or condition criteria. 11 repaired requests × 722 columns = **7,942 checks**. These include repeated geometry controls, not 11 independent shapes.

| Problem | Unknowns | Worst field difference |
|---|---:|---:|
| Asymmetric grain, two lists | 1,200 | 3.66e-13 |
| Grain, three lists | 1,200 | 1.61e-13 |
| Grain, directional truncation | 1,200 | 3.66e-13 |
| Larger grain | 2,000 | 2.46e-12 |
| Rotated oval | 1,216 | 4.36e-13 |
| Lobed inclusion | 1,088 | 3.31e-13 |
| Magnetic dual | 1,152 | 1.03e-13 |
| Lossy, magnetic P2 inclusion | 1,280 | 7.29e-12 |
| Concentric dielectric, three refinements | 1,088–2,176 | 4.98e-12 |

Worst physical backward error 6.32e-14, equilibrated 1.12e-13, condition estimate 60,633. Maximum magnitude and phase differences from dense were 1.51e-10 dB and 6.74e-10 degrees rounded up. No field below −80 dB was sampled. The independent cylinder series in the pinned kit shows maximum VV/HH discrepancies of 5.92e-4/6.67e-4, 2.97e-4/3.36e-4 and 1.48e-4/1.68e-4 at 272/384/544 sides per interface. Doubling resolution reduced both about fourfold. Dense and repaired series errors agreed within 5e-12. Geometry discretization dominated.

Scope limits include no natural multi-list failure, no broad defect seeded on unsampled rows alone, no concurrent worker fault campaign, one host, one timing geometry and no mesh above 2,176 unknowns. No new reciprocity, energy or deep-null qualification. Capture a naturally failing large case before investing in paired exact-query reuse or default recovery.
