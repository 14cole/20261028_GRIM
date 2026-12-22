# Cloud review of G2D-0062 v002

**Approve the diagnostic submission. Hold integration of 0061.** No Windows timing conclusion. This is a read-only reconstruction of the submitted evidence, separate from 0063 validation.

- [Windows source tables and qualification log](https://github.com/14cole/20261028_GRIM/tree/c7ab5d28772b40f2caa03c9a063d56078063494b)
- [Linux baseline tables](https://github.com/14cole/20261028_GRIM/tree/5aa32d4d181a01993391be775c2f17a8edee072b/research/g2d-0061/results)
- [Independent checks](windows.py) and [computed totals](windows.json). Run Python with assertions enabled. Give windows.py the extracted Windows evidence root and the Linux results directory in that order. Count vectors are physical, equilibrated, field and union. The JSON key "pass counts different" counts rows with different miss counts.

## Finding

The one-thread matrix covers 8 cases, 361 angles and two channels per arm. Four threads repeat the six diagnostic cases. Each budget gives the following column counts.

| Arm | Physical above 1e-12 | Equilibrated above 1e-12 | Field above 1e-10 of peak | Distinct failures |
|---|---:|---:|---:|---:|
| Stock or near alone, each | 0 | 2,068 | 634 | 2,071 |
| Far alone or combined, each | 0 | 961 | 182 | 961 |

Combined fails on cyl768 VV (361) and extreme VV and HH (361 and 239). All 182 field misses coincide with residual failures. The field-only pebbles misses in stock and near show why both metrics matter. No new failing angle versus matched Windows stock. In the one-thread combined result 1,110 fewer columns fail any test. None of these counts is a prevalence estimate for customer data.

Across both thread budgets including repeat arms, 12,104 of 12,116 equilibrated misses had operator error over limit. The separate far-action totals also give 12,104. The per-angle operator entries are available but only aggregates for the far contribution. Near action did not independently exceed the limit on any miss. The retained-system term also exceeded it on 2,888 observations. Twelve crossed only in combination, all cyl384 VV at 276, 322 and 359 degrees. Keep both solve-side and far-fit diagnostics. A better inverse alone cannot repair inaccurate matrix entries.

## Verification boundary

The 36 manifest entries matched SHA-256. Checked 70 process records, 280 RHS block hashes for within-case consistency, 112 channel and 224 batch summaries, 12,128 unique method/thread/channel/angle exceptions and the published Linux counts. All four-thread masks match the corresponding one-thread masks. A cost decision recorded 16 fallback batches with zero fallback columns. Eight extreme VV factors upgraded during condition estimation. These were expected across the four arms and two thread budgets. Neither event represents a failed backend. The observer changed after sequences 11 and 31. The original rows remain in the reviewed set.

Five of eight mesh digests and all 280 compared RHS hashes differed from Linux. Combined failure counts agree, but 18 of 56 method rows have differing counts in stock or near. Cross-platform bit identity is unsupported. The dense cylinder series errors fall by 4.002x VV and 3.976x HH from 384 to 768 sides, consistent with second-order convergence. This ratio uses the published numerical maxima.

I did not run Windows, rebuild its libraries or reconstruct unavailable per-angle vectors. The audit can test internal consistency and compare platforms. It cannot independently validate every clean row or establish physical accuracy on other shapes. Keep all thresholds and forecasts unchanged. The next candidate must recheck both channels at high contrast and include asymmetric controls.

The solver kit is pinned at [2285e103](https://github.com/14cole/20261028_GRIM/tree/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061). The populated Linux audit and batch tables are at 5aa32d4d. Both CSV digests matched the local inputs. This corrects the original results link without changing any comparison.
