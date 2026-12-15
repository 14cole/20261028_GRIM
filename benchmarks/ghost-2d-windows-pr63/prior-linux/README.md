# Earlier Linux evidence and excluded experiments

[Back to the Windows report](../README.md) · [PR #63](https://github.com/14cole/20261028_GRIM/pull/63) · [PR #64 benchmark history](https://github.com/14cole/20261028_GRIM/blob/e6f7486ea1655ed8e5a18b2d578985e2df2d19ea/docs/ghost-2d/BENCHMARKS.md)

These are **previously completed Linux studies** from the supplied GHOST handoff. They were read and checked as background for the Windows decision. The Windows block applied none of the experimental patches. Its means use only the four native Windows runs. Do not combine timings across hosts, probe types or historical revisions.

## Provenance and limits

The source was `GHOST-2D-workspace-cbc136f.zip`, SHA-256 `105df7cfafd5f6f1e1f95cb81b0acd9dff5510ece6ac28adc37e8213e72c9945`. [Assembly records](assembly/) come from the nested `GHOST-2D-airfoil-assembly-1e208f4.zip`. [Experiment records](experiments/) come from the outer archive. The compact CSV rows preserve the original measurements with normalized line endings. The archives, local patches, logs and exports are excluded. The unpublished variants have no repository commit here. Their precise replay requires the original research package.

| Input | SHA-256 from the research package |
|---|---|
| Assembly change | `70f17d08053eb557dde7acb32b43385f5c1a41dbc9c6e6aba819bd1f3f1d91a2` |
| 512 cutoff | `3f4d920aeb06a9ffffec4f740c9ec9bd5289838f47a98f2175957d3afc567f95` |
| Initial 32-column workspace | `b354f2e462302e3626f736c5ea021485ea535aab1c616c79a89dc66ce0ac979f` |
| Selected 64-column workspace | `e3d3f29a278cacc9917fc76fdeee72c5ebc7c7773725d53f53f95332d38e9ecd` |

The reference environment reported Linux x86-64, Intel Xeon Platinum 8573C, four CPU equivalents, affinity 0–3, a 16 GiB limit, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. The standalone experiments used four threads, fresh processes and matched validation seeds where supported. Their timers excluded imports. Concurrent trace and audit jobs are unsuitable for process timing or peak comparisons. This archive does not establish an independent Windows or macOS result for either experimental variant.

## Assembly change and memory investigation

[Baseline A](https://github.com/14cole/20261028_GRIM/commit/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5) and the equivalent four-file [candidate B](https://github.com/14cole/20261028_GRIM/commit/cbc136f06309194a1c2d9ae699460232b82f7b63) used the same full airfoil grid as the Windows study. Linux ran the candidate first in one fresh pair. The two reference controls came from a separate sequence.

| Source label | Build | Process s | Assembly s | Factorization s | Peak RSS MiB |
|---|---|---:|---:|---:|---:|
| old | [Historical 6a1e8a5](https://github.com/14cole/20261028_GRIM/commit/6a1e8a5af4982c1942a7472cff0f82a1ed533bf7) | 851.92 | 660.40 | 77.11 | 2,998.1 |
| now | Earlier A | 792.68 | 593.21 | 70.45 | 3,417.5 |
| trial | Fresh B | 771.75 | 579.41 | 71.97 | 3,164.1 |
| base | Fresh A | 809.66 | 616.85 | 73.17 | 3,164.7 |

The paired saving was 37.91 s (4.68%), including 37.44 s in assembly. Against earlier A it was 2.64%. Nine frequencies improved, but 1 GHz took 0.13 s longer. Both comparisons to A matched all 7,220 fields byte for byte. The historical build used a different operator representation. Its timing is context only. The `seconds` column in [stage totals](assembly/stages.csv) sums rounded frequency times and differs from process wall time. See [paired timings](assembly/timing.csv) and [per-run detail](assembly/detail.csv).

- [Retained storage](assembly/storage.csv) at 10 GHz was 1,385.7 MiB for A and B. The older build retained 1,414.2 MiB. Lower retained storage did not explain the higher measured process peaks. [Two standalone 10 GHz pairs](assembly/capacity.csv) improved timing but B peaks were 3,196 and 2,957 MiB versus A peaks of 3,026 and 3,083 MiB. The memory effect changed sign.
- [5 GHz component screens](assembly/variants.csv) separated geometry reuse from forward-product changes. Geometry reuse alone cut assembly from 52.41 to 50.42 s. The product-only trial took 68.54 versus 68.35 s overall. Fourteen incidence lookup checks returned the same element sets. A [product microbenchmark](assembly/workspace.csv) reduced traced allocation peaks from 217.05 to 159.73 MiB and median time from 0.387 to 0.372 s. Twelve products matched exactly. This isolated benefit did not provide a reliable process RAM saving.
- Trimming after assembly reduced immediate RSS in a geometry-only probe from 1,068 to 877 MiB but the eventual peak rose from 1,566 to 1,584 MiB. After another solve, garbage collection left 856 MiB resident and a Linux allocator trim lowered it to 192 MiB. No allocator change was promoted.
- Tighter admissibility (η = 1.0) cut coefficient work but increased assembly to 55.13 s and payload to 659.6 MiB from 594.5 MiB. Geometry reuse with cutoff 512 finished in 62.96 s and changed fields by up to 3.14e−12 of peak. Larger tests below reversed that apparent benefit.

The original comparison passed 142 A tests and 146 B tests, with B tested in both projection modes. [Eight dense audits](assembly/audits.csv) matched diagnostics between builds over 1,152 right-hand sides each. The largest dense peak-relative field error was 4.52e−11 on the rotated gap. Maximum physical backward error was 2.69e−13. **The coated control and candidate both exceeded the 1e−12 equilibrated target at 1.21e−12.** Five [additional comparisons](assembly/screens.csv) matched all 6,052 values across bistatic, two-card, contact/weighting, P3 and dense controls.

## Rejected cutoff change

The unmerged `limit` variant reduced relaxed-admission cluster size from 1,024 to 512 on B. Each case had one serial pair. The last column compares two compressed results. It is separate from the dense LU checks.

| Geometry | Time change | RSS change | Maximum difference / control peak |
|---|---:|---:|---:|
| Airfoil 5 GHz | −4.8% | −4.1% | 3.14e−12 |
| Airfoil 10 GHz | +6.1% | +2.1% | 2.81e−12 |
| Asymmetric PEC 12 GHz | +3.0% | −3.6% | 3.16e−13 |
| Four slabs 1 GHz | +6.9% | +3.8% | 1.66e−9 |
| Magnetic body 72 GHz | −2.1% | −3.3% | 9.33e−13 |
| Sheet bridge 1 GHz | +0.7% | +3.8% | 1.82e−10 |

At 10 GHz coefficient work grew from 100.63 to 109.39 million per channel. In the stacked slabs the worst field difference against same-mesh dense LU rose from **1.68e−10 to 1.75e−9** despite all-row errors below 2e−13. Both field errors exceed the Windows audit target of 1e−10. The prior study reported a condition estimate near 4.18e5. This illustrates why a small backward error alone is insufficient.

The control passed 146 tests. The variant passed 145 and failed the test asserting the 1,024 policy. Eighteen boundary checks passed per setting. Five of twelve dense-audited cases changed fields. Keep 1,024. [Timing and memory](experiments/timing-limit.csv) · [Dense comparisons](experiments/audits-limit.csv)

## Unresolved workspace prototype

The separate `slim` trial skipped empty-basis projection, reused the product result for the residual, sliced relative norm checks and split wide gathers into 64-column groups above a 12 MiB trigger. The trigger is a grouping decision. Larger allocations remain possible.

| Frequency | Mean s, B → slim | Mean peak MiB, B → slim | Time | Peak |
|---|---:|---:|---:|---:|
| 5 GHz | 63.95 → 63.84 | 1,565.75 → 1,490.16 | −0.16% | −4.83% |
| 10 GHz | 155.52 → 157.10 | 3,009.38 → 2,987.08 | +1.01% | −0.74% |

[Two reversed-order pairs per frequency](experiments/timing-slim.csv) matched all 2,888 complex samples. Both 10 GHz runs were slower. Initial [32-column screens](experiments/micro.csv) saved more workspace but incurred a larger time penalty. In the [group-width study](experiments/groups.csv), the selected 64/12 setting took 0.347 versus 0.346 s and reduced median traced peaks from 161.2 to 94.5 MiB. All 48 products agreed.

The [initial 3 GHz trace](experiments/profile.csv) and [10 GHz trace](experiments/fulltrace.csv) measure overlapping live allocations after the first inverse build. At 10 GHz the largest traced total fell from 1,152.2 to 1,025.7 MiB while factorization stayed near 441.5 MiB. Traced concurrent process RSS was higher with the prototype (3,115 versus 3,049 MiB). Neither tracing nor a single allocation predicts serial whole-process peak.

The variant passed 150 tests per projection mode and matched B on [12 dense-reference cases](experiments/audits-slim.csv), 1,728 right-hand sides per build. The coated equilibrated error and the stacked-slab field discrepancy persisted. The cubic sheet used the checked single-channel fallback. [Eight additional screens](experiments/screen.csv) matched 7,358 values. See also [field digests](experiments/field-checks.csv). A cross-host, multi-geometry follow-up is warranted before changing the workspace policy.
