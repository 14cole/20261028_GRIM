# G2D-0063 · High contrast, working memory and recovery

**Cloud research only · 22 December 2026.** Carry the weak-row fit and correction forward for independent review. Keep the memory edits separable. The fallback row check protects difficult cases but can consume as much storage as a dense matrix. No production selection or threshold change follows from these results.

[Changes](changes/review.md) · [All 34 accuracy comparisons](results/accuracy.csv) · [Paired measurements](results/case-percent.csv) · [Recovery](results/recovery.csv) · [Reproduce](REPRODUCE.md)

## What improved

Every comparison in this table uses all rows of the original system, same-mesh dense LU, 361 monostatic angles and both polarizations. Each arm has 24,548 angle and polarization combinations. A column can fail multiple criteria.

| Implementation | Physical misses | Equilibrated misses | Complex field misses | Worst field |
|---|---:|---:|---:|---:|
| Pinned main | 0 | 4,490 | 1,391 | 4.25e−9 |
| Frozen G2D-0061 | 0 | 1,683 | 727 | 5.01e−10 |
| G2D-0063 | 0 | 0 | 0 | 7.07e−11 |

The limits are 1e−12 physical, 1e−12 equilibrated and 1e−10 complex field normalized by the dense peak in each channel. Candidate maxima for the first two were 6.88e−14 and 6.60e−13. The closest field result to the limit was the eccentric core. The sampled product checks alone would not establish these numbers.

**Coverage.** The 16-case compression panel spans PEC, impedance, sheets, dielectric and magnetic materials, coatings, nested interfaces, multiple bodies, and sheets with solids. Twelve further controls include P2, P3, new shapes and transmission cylinders. Six [additional material cases](extra.py) cover offset, magnetic, weak contrast, strongly lossy, three layers and P2. These are fixed tests, with related meshes and material substitutions. They cannot establish a guarantee for arbitrary input.

The first 28 stock and frozen rows come from [the archived G2D-0061 measurements](https://github.com/14cole/20261028_GRIM/blob/5aa32d4d181a01993391be775c2f17a8edee072b/research/g2d-0061/results/audits.csv), checked for matching mesh hashes. The cloud run rebuilt all candidate and dense comparisons, the last six full triplets and all timing arms. [Controls](results/controls.csv) include two more seeds on three cases, five four-thread comparisons and four ablations. Both extra seeds and the four-thread comparisons passed. Four memory-only comparisons preserved the old field hashes. Combining the memory and accuracy changes reproduced the accuracy-only hashes on the same four cases. All 188 tests passed for each of the two final builds. [Suite and initial regression](results/tests.txt)

## Why the high-contrast solver missed

For the 400-permittivity core, the largest equilibrated residual was 4.48e−11. Splitting b − Ax into b − Hx and (H − A)x gives two different sources of error. Here A is the dense operator and H is the retained compressed approximation. The term maxima were 9.4e−12 and 4.27e−11. They can occur at different angles. Correcting the retained solve alone left 4.27e−11. [Mechanism study](results/diagnosis.csv)

* During a proxy fit with multiple transmitting interfaces, estimate each scaled row's peak from the exact near interactions. Increase its importance inversely to that peak, capped at 512, without changing column weights or the physical system. Unobserved rows keep unit weight. Preserve the explicit experimental weighting path.
* Cache the retained operator's equilibration under the existing storage ledger. Check retained equilibrated errors for the reconstructed columns. For direct solves, take at most one correction when needed and recheck the physical, scaled, exact sampled and retained equilibrated errors. A failed correction raises a numerical rejection. A pre-admitted recovery can run. No additional unpriced backend is created.
* The resulting extreme case reached 7.16e−14 equilibrated and 5.63e−13 field error. Retained operator storage went from 143.2 to 146.5 MiB on the diagnostic seed. Additional column weighting raised ranks and storage. The cap is an empirical bound, with no claim of optimality. A retained residual cannot detect every approximation error.

## Physical checks

The [permittivity-100 cylinder](results/series.csv) and [permittivity-400 cylinder](results/contrast400.json) converge against a two-interface cylindrical-wave expansion. For the latter the larger channel discrepancy was about 1.33e−3, 3.32e−4, 8.29e−5 and 4.66e−5 on 192, 384, 768 and 1,024 sides per interface. This is consistent with second-order convergence and illustrates the difference between field agreement on a given mesh and physical discretization accuracy.

Eight [bistatic controls](results/physics.csv) retained the dense reciprocity and scattering-to-extinction behavior. The largest field difference was 5.58e−13. Residual reciprocity defects up to 6.8e−5 and a lossless ratio reaching 1.00000038 are present on the discretized problem. [Four deep-null probes](results/nulls.csv) include 603 values below −80 dB of the corresponding peak. The largest complex difference below the floor was 6.43e−14 of peak. Above it the worst differences were 4.80e−9 dB and 2.96e−8 degrees. Phase at zero is undefined. These engineering metrics remain diagnostic.

## Cost and memory

Linux x86-64, four CPU equivalents, one thread per timed process, three position-balanced repeats on 16 geometries. The table reports the median of the 16 case medians of paired percentage changes. Negative means lower. The 24 further stress timings alternate order. All [168 timed fields](results/time.csv) reproduced their respective audit hashes.

| Candidate compared with | Wall | H-matrix assembly | Factorization | Peak process RSS | Retained operator |
|---|---:|---:|---:|---:|---:|
| Main | −19.21% | −34.19% | +1.32% | +1.79% | +10.26% |
| G2D-0061 | −0.28% | +0.76% | +0.29% | −0.90% | 0.00% |

The assembly speedup comes chiefly from prior work. The candidate beat main on 48 of 48 wall comparisons but beat 0061 on only 23 of 48. Against 0061, four high-contrast case medians ranged from −0.2% to +5.5% in wall time, with retained storage up 0.6–2.3%. The host was shared. Single-run times and small differences need a quiet Windows replication. The panel deliberately forces compressed execution. These figures do not predict the desktop Automatic speedup.

The memory edits release unused basis data and coupling intermediates earlier, reuse an owned operator product during refinement, and accumulate the forward product in physical order. Peak RSS was lower on 42 of 48 pairs against 0061. [Three traced products](results/workspace.csv) show why that should not be generalized. A full reordered batch disappears but gathers and scatter temporaries can dominate. One isolated peak fell from 25.2 to 22.0 MB while another rose from 15.8 to 16.7 MB. Tracing does not capture all native allocations.

## Recovery

The proxy code cannot produce the optional cross-fit projection evidence. A requested projection now selects canonical sampling before proxy allocation. An operator integrity exception bypasses ordinary fit rejection. Explicit compression stops on corruption. Automatic owns the fresh replay, prefers an already admitted dense retry, and preserves the cause on a second failure. These experiments leave the other team's numerical far-fit retry work untouched.

[Fourteen scenarios](results/recovery.csv) exercise pressure before allocation, retained storage exhaustion, cancellation, projection, bad and nonfinite corrections, actual damage to retained factors, forced refusal, dense recovery, tile replay and a second failure. Automatic scheduling order was prescribed in the injection harness. It tests the routing with specified admissions. The table includes warnings and stopped attempts. A first version of the harness incorrectly expected the dense backend identifier to contain “dense”. It reports “cpu”. Both affected cases were rerun.

[Full-row fallback audits](results/extra-audits.csv) found 361 misses on the extreme cylinder despite passing field and quality checks. A retained solve check by itself left the same 361 misses. In the [additional tile study](tiles.py), compare each reconstructed tile row with the corresponding exact row, using the existing tile tolerance. Keep the original exact tile if any row misses. Apply the same retained-system correction rule. On four forced-rejection cases this gave zero audited misses. The [14 scenario rerun](results/recovery-tile-check.csv) with the tile change also passed. The extreme maximum fell from 1.995e−12 to 5.85e−13. Retained storage for both polarizations rose from 262.3 to 288.8 MiB, essentially two dense matrices. Existing storage admission still applies. Benchmark this trade-off under actual memory pressure before considering deployment.

## Two scale checks and the reference decision

[Automatic, one thread](results/scale.csv) selected hierarchical compression. On 13,120 unknowns, fields were identical to 0061 and peak RSS moved from 1,107 to 1,104 MiB. On 12,654 unknowns with nested materials, peak RSS rose from 1,379 to 1,411 MiB. Retained storage went from 751 to 786 MiB. These are single pairs under changing load. They do not support a speed claim or a lower forecast.

The second case differed from the frozen candidate by 1.89e−11. Comparison with an earlier compressed answer alone cannot settle accuracy. A fresh [full-row audit](results/extra-audits.csv) found the following results against original dense LU.

| 12,654 unknowns | Peak equilibrated error | Misses / 722 | Field discrepancy | Misses / 722 |
|---|---:|---:|---:|---:|
| Main | 8.06e−12 | 722 | 1.65e−10 | 69 |
| G2D-0063 | 3.83e−15 | 0 | 1.02e−11 | 0 |

The 5 GiB budget refused a 5.64 GiB forecast. A separate 6 GiB offline dense request admitted the first channel but had 4.61 GiB of safe capacity for the second and stopped. We retained both refusals. Running [single-polarization dense solves](single.py) in fresh processes with at least 7 GiB free before each request released the first matrix before building the second. Both passed using the public 6 GiB reference budget. Peak RSS was 5,325 and 5,312 MiB. Geometry, mesh, RHS and candidate solution hashes were checked. All production headroom controls stayed in force.

## Recommendation

Retain G2D-0063 as a research candidate. Independent review should challenge the weight cap, changing active rows, high-order and dispersive materials, and the cost of forcing exact tiles. Preserve explicit refusals when an accurate fallback cannot be admitted. The remaining priorities are the live Windows resource comparison and compatibility with the independently developed far-fit recovery before proposing any integration.

No native Windows, macOS, GPU, true host exhaustion, full spool or broad production frequency sweep was tested here. The test set is finite, the large audit covers one geometry, and real numerical rejection can cost more than an injected early refusal. The 0061 fine-circle rejection remains a separate investigation. No external session, product tree, memory forecast, acceptance threshold or default was changed for this study.
