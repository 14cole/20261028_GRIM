# Integration of the regional row-membership change

GHOST now builds fewer duplicate sets of destination rows in a regional solve plan. **The plan uses less RAM. Peak memory for a complete solve depends on which phase and processes determine the peak.** The user keeps the same inputs, settings and solver limits. The change is available on main at `c11417f7d6b4afe548e8125b29828884b81ab5b1`. The merge tree matches the reviewed candidate exactly. The implementation touches only `operator_plan` in `tools/GHOST/ghost_backend/twod/formulations/regions.py`. [Merged PR #6](https://github.com/14cole/20261028_GRIM/pull/6)

## Numerical and planning checks

All 129 files in Claude’s review matched their pinned Git objects. I opened all 1,008 numeric arrays from the 56 archived solves and reconstructed the seven comparison groups. Each group has four baseline and four candidate runs. All 18 columns in every group were byte-identical across revisions and repeats, including fields, angles and stored residuals. All discrete quality gates passed. These runs cover 26,880 polarized samples over 240 actual monostatic directions at 6 GHz. The largest stored residual was 5.53 × 10⁻¹². The group-by-group field agreement is between revisions of the same backend.

A fresh run on each revision reproduced Claude’s 33-region, 24-body, 3,808-unknown Compressed case. Both revisions returned byte-identical arrays. Against Claude’s separate host, the maximum complex-field difference was below 4.82 × 10⁻¹⁵ of the reference channel peak. The per-polarization plan membership sizes reproduced exactly. An additional three-body control exercised Automatic Standard mesh certification (180 signed monostatic angles) and the public Dense bistatic solve (three incidences and 120 observations each). All 18 output columns and quality results matched between revisions in both modes. The control is in `modes/` in the new archive.

## How much RAM does the change save?

| Measurement | Baseline | Candidate | Interpretation |
|---|---:|---:|---|
| 33-region plan, TE / TM membership containers | 3.97 / 4.06 MiB | 0.46 / 0.51 MiB | Unique sets counted once per plan |
| 86-region plan, TE / TM membership containers | 25.42 / 25.16 MiB | 0.66 / 0.79 MiB | Parent-process peak ranges still overlapped |
| 33-region Compressed fresh pair, parent peak RSS | 549.18 MiB | 539.96 MiB | One run of each version on the second host |
| Original 32-region Compressed case, median parent peak RSS | 429.31 MiB | 408.48 MiB | 20.83 MiB saving on that fixture, with two runs per version |

I independently recomputed the RAM and time statistics from Claude’s 56 individual JSON records. Four runs per version gave disjoint parent-process peak RSS ranges in three comparisons. Median savings were 9.08 MiB (1.01%) for Dense with 24 bodies and six regions, 6.69 MiB (0.25%) for Dense with 64 bodies and six regions, and 6.43 MiB (1.13%) for Compressed with 24 bodies and 33 regions. The other four comparisons had overlapping ranges, including two with higher candidate medians. All seven elapsed-time ranges overlapped. Range overlap here is descriptive. Four samples per arm do not establish a population confidence interval.

The previously published 65,536-unknown measurement of 215.04 to 25.44 MiB used peak traced allocations during layout and planning. This investigation draws no whole-job capacity figure from it. One fixture detail also matters when reproducing Claude’s result. The 33 region IDs map to four wavenumber groups of sizes 1, 13, 13 and 6. The value 29 in the fixture metadata counts additional IDs beyond the first in each group. It is not a count of 29 regions with the same wavenumber.

## Worker memory

Claude’s statement that the largest child stayed at 72–73 MiB in every run needs correction. It holds for 48 of the 56 original solves. In the eight 86-region Compressed solves, the largest completed child’s RSS ranged from 1,106.62 to 1,135.18 MiB on the baseline and from 1,043.28 to 1,107.20 MiB on the candidate. The parent peaks in the reported table were correct. The parent and largest-child high-water marks can occur at different times and can include the same shared pages.

I replayed this exact 86-region case once on each revision, sampling the solver and its live descendants about every 0.5 s. Each sample sums proportional set size (PSS), which counts shared resident pages proportionally. Three descendants were present at each measured tree peak. The observations cover 433 baseline and 417 candidate samples. A scan took at most 0.18 s, so short-lived peaks between scans can be missed.

| Fresh 86-region run | Baseline | Candidate |
|---|---:|---:|
| Parent peak RSS | 1,684.27 MiB | 1,770.26 MiB |
| Largest completed child peak RSS from the kernel | 1,095.36 MiB | 1,053.46 MiB |
| Largest sampled parent-plus-descendants PSS | 2,288.81 MiB | 2,144.05 MiB |

The parent RSS rose in this pair while the sampled process-tree peak fell. This confirms that the parent alone can miss substantial memory used by the job. A single pair does not establish a repeatable process-tree saving. All 18 arrays matched between the fresh revisions on the 7,112-unknown mesh, and the largest cross-host field difference was below 4.76 × 10⁻¹³ of channel peak.

## Reproduction

- Repository `14cole/20261028_GRIM`
- Baseline `38ce928f01784518ab2a569e850af3cd58613956`
- Candidate `e65851369080952987c35f501e90a85dbb955b0d`
- Claude’s review and original records `claude/stoic-johnson-3i6k4f` at `9cc04d3cd79f8fc154d4eef6a1b21eba482f636b`, `audits/claude-2026-11-28/regional-ram-review/`. [Original report](https://github.com/14cole/20261028_GRIM/blob/9cc04d3cd79f8fc154d4eef6a1b21eba482f636b/audits/claude-2026-11-28/regional-ram-review/REVIEW.md)
- Fresh runs, input geometry, numerical arrays, process-tree measurements and verification scripts in the adjacent [REGIONAL_REVIEW_CHECKS.zip](REGIONAL_REVIEW_CHECKS.zip). The original November 28 study archive remains available beside it.

The assembly prototypes remain closed. The restricted Local sizing idea remains experimental. Native Dense qualification on a 32 GB Windows desktop is still open.

Verification of a fresh extraction reproduced all five sets of comparisons. The replay bundle contains 53 files plus its integrity manifest. Its SHA-256 is `012d2f7da50c2388941445a8330cc95f6c9a2db5f8fe9347ab06a808203ec49c`.
