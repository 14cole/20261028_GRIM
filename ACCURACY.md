# G2D-0045 · Where did the numerical misses come from?

[Assignment](https://github.com/14cole/20261028_GRIM/blob/7d27d89f497668007a9513abaaad9aaff39474e6/orchestration/assignments/G2D-0045-v001.json) · [Reproduce](REPRODUCE.md) · [All cases](fits.csv) · [Separate residual contributions](split.csv) · [Far kernel](README.md)

**Keep production unchanged.** Reducing the final singular-value truncation allowance cleared the two inherited misses in [0041](https://github.com/14cole/20261028_GRIM/blob/bce895a53b194a1de9f9cabfd733fa3157fd2eb2/audits.csv). The same change failed on higher-contrast inserts. The weighted fit gave the best coverage on this small challenge set. Earlier [broader studies](https://github.com/14cole/20261028_GRIM/blob/2644209bf0e2dbc37618da7d3196801affd714a3/README.md) already contain counterexamples to universal weighting.

## Tests

Export of [main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST). Stock native libraries throughout. [Fits](fits.py) applies research overrides within one process. No combination with 0041 or 0044. CPU hierarchical compression, same geometry and mesh, frequencies as specified per case in [cases.py](https://github.com/14cole/20261028_GRIM/blob/bce895a53b194a1de9f9cabfd733fa3157fd2eb2/cases.py), P1, 361 monostatic azimuths, VV and HH, automatic angular compression with 256 and 105 columns. Each comparison uses a dense LU reference with direct right-hand sides. Exact RHS and mesh hashes matched. The eight original controls use one fixed member per material family. Three stress variants reuse those outlines.

Three paired draws per mode. Fit seeds 20261017 through 20261019, validation stream 4100500 + 100 × repeat + draw index. The first standard result reproduced the earlier field digest for all eight. The remaining seeds are a sensitivity check. The five labels describe internal diagnostics. They are not user choices.

| Mode in files | Change |
|---|---|
| standard | Main, list tolerance 1e−12 and final SVD fraction 0.5 on these cases |
| tail | Same list tolerance with final SVD fraction 0.05 |
| fit | Tighter 1e−13 list tolerance, stock fraction |
| weighted | Existing weighted experiment, fraction 0.05 on nested inserts and 0.5 on backed |
| both | Weighted plus 1e−13 list tolerance in this study only. The solver experiment named both was never selected. |

The tail change affects the retained representation and can change subsequent sampling and ranks. It does not isolate one deletion in a frozen matrix. Each original case had standard and tail runs. Backed and insert also had weighted and fit. Shift moves the inner backed loop 5 mm in x and uses 3.67 GHz. The contrast variants use the nested insert at 1.23 GHz, changing the inner permittivity to 40−0.13i or 100−0.13i. The enclosing region remains magnetic. All five modes ran there.

**96 compressed solves, 69,312 columns, 13 dense control runs.** Each of the two extra groups used a second reference, checked against the first including solution hashes. All physical all-row backward errors passed 1e−12, maximum 5.33e−13. All solver quality checks passed with maximum reported condition estimate 5.44e5. Independent all-row equilibrated and peak-normalized field comparisons found the following exceptions.

## Original panel

Each method covers 17,328 columns across eight families and three seeds. Standard missed the 1e−12 equilibrated limit on all 361 VV insert columns on all three draws. It missed the 1e−10 field comparison on 53 VV backed columns on the first draw. Tail cleared all 17,328 columns on both checks.

| Case | Worst standard equilibrated | Worst tail equilibrated | Worst standard field | Worst tail field |
|---|---:|---:|---:|---:|
| IBC-backed coating | 6.23e−13 | 9.74e−14 | 2.14e−10 | 3.19e−11 |
| Nested insert | 1.83e−12 | 6.97e−13 | 6.92e−11 | 5.15e−11 |
| Shifted coating, extra | 3.86e−13 | 1.84e−13 | 9.67e−11 | 9.90e−11 |

On lip, prism, islands and loose the worst field difference increased within limits. The shifted case barely passed. The large improvement in a few cases does not guarantee improved fields everywhere.

Relative to standard, tail cost +1.07% solver time, +0.51% peak RSS, +2.51% retained operator storage and +0.33% coefficient evaluations at the median across eight paired case medians. Tightening the entire fit cost +16.9% on backed and +12.9% on insert. Timings include diagnostic capture, vary with shared host load and are useful for comparing cost scale. They do not establish a 1% timing effect. In fits.csv time, storage and coefficient columns are medians of three runs. Rank, condition and errors are maxima. Counts sum across the three seeds. Supplemental runs are outside the primary timing block and have no paired time or RSS percentage against standard.

## Transfer challenge

Entries are counts above the equilibrated / field limits per 2,166 columns. The two categories overlap. Counts should not be added.

| Relative permittivity, real part | Standard | Tail | Fit | Weighted | Weighted + fit |
|---|---:|---:|---:|---:|---:|
| 40 | 2,166 / 929 | 1,083 / 0 | 1,083 / 0 | 0 / 0 | 0 / 0 |
| 100 | 2,166 / 1,852 | 1,172 / 1,434 | 1,083 / 924 | 0 / 0 | 489 / 445 |

Weighted alone passed all 8,664 columns for the four cases where it was measured. Its worst field difference was 9.16e−11 and worst equilibrated error 4.91e−13. At 100, tightening the weighted fit raised the largest rank from 71 to 243, dense far lists from three to nine per channel, median storage from 184 to 277 MiB and median peak RSS from 406 to 520 MiB. Median solver time rose from 15.8 to 26.2 seconds. This cost comparison uses the same supplemental block. Inspect [extra-contrast.gz](extra-contrast.gz) for the individual failures.

All observed magnitudes and phases relative to same-mesh dense LU were within 2.14e−7 dB and 1.05e−6 degrees respectively. No point fell below −80 dB of its channel peak. This study cannot validate a deep-null rule, discretization accuracy, passivity or reciprocity. Keep all existing limits.


## Attribution and a targeted correction experiment

[Residual split](split.csv) · [Direct and corrected](challenge.csv) · [Replay](decompose.py) · [Angular control](direct.py) · [Correction](correction.py)

At fit seed 20261017, all 18 original configurations over backed, insert and the two contrast cases reproduced the original field and solution digests. For returned densities x, write the dense residual as b − Ax = (b − Hx) + (H − A)x, with H the retained operator. Measure both contributions with the same dense reference scaling. Component maxima can come from different angles and do not add.

- Backed using standard fitting measured 6.23e−13 total equilibrated error versus 6.40e−17 on H. Insert measured 1.38e−12 versus 6.67e−17. The matrix difference dominated in both. For insert, tail reduced total error to 4.77e−13. The field test remains separate from this residual comparison.
- At 100, standard fitting measured 3.39e−10 total, with 3.74e−13 on H. Weighting reduced the matrix contribution to 2.68e−13, with 4.53e−13 total.
- Tightening the weighted fit further reduced the matrix term to 1.75e−14. Yet the retained-system term grew to 3.22e−12. This run recorded GMRES work absent from the weighted run. This distinguishes solve and reconstruction error from fitting error. It does not establish the cause of the change in solver behavior.

The follow-up used just the 100 case and one seed. All 722 returned columns were compared to dense LU. The primary sweep above excludes these diagnostics. Automatic angular compression solved 80 initial columns. Direct RHS solved all 722 against the same compressed system. A third variant kept the 80-column solve, then formed b − Hx and applied the existing inverse once more to every output column. Before correction, all four solution-block hashes matched the primary run.

| Weighted + tighter fit | Equilibrated misses | Worst equilibrated | Field misses | Worst field |
|---|---:|---:|---:|---:|
| Automatic angular compression | 163 | 3.22e−12 | 149 | 1.56e−10 |
| Direct RHS | 5 | 1.09e−12 | 0 | 9.71e−11 |
| Automatic plus one correction | 0 | 1.75e−14 | 0 | 8.40e−13 |

The extra pass cost 14.10 s inside this diagnostic. For weighted alone the extra pass cost 4.48 s and cleared no additional failures. These are single observations covering the residual product, inverse and update. A first diagnostic assertion incorrectly expected the same initial solved-column count in direct and compressed modes. It stopped before writing a result. The corrected check requires identical requested RHS batches, mesh, fit, operator work and reference while allowing 80 versus 722 initial solves. During offline verification the two dense reference records for the supplemental modes were joined only after checking the stored hashes.

**Decision.** A blanket correction is expensive and would leave matrix-dominated errors untouched. Investigate selective correction on the retained residual alongside independent checks against exact operator rows. Measure missed columns, extra products, GMRES work and peak memory on previously unseen cases. Check low-signal angles separately. No evidence here supports a universal tighter fit or new user-facing option.
