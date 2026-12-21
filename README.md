# G2D-0039 · Native P1 assembly across eight families

**Advance to independent testing at scale.** The existing native assembly experiment reduced solver time by **11.40%** on this small Linux dense panel. Excluding airfoil gave the same result to two decimals. This research overlay has not been merged.

[Case results and spreads](cases.csv) · [Scores](scores.json) · [Timing](time.gz) · [Audits](audit.gz) · [Reproduction](https://github.com/14cole/20261028_GRIM/tree/c0cee53da8b379a958a57bd0451ef3f9142f2ddd/orchestration/tools/portfolio/README.md) · [Checksums](SHA256SUMS)

## Breadth

| Family | Members | Solver time | Assembly time |
|---|---|---:|---:|
| PEC | notch, fin | −10.60% | −22.09% |
| IBC | shield, lip | −8.20% | −17.65% |
| Sheets | ramp, strips | −13.04% | −33.27% |
| Dielectric | prism, magnet | −14.80% | −29.75% |
| Coated conductor | foil, backed | −11.78% | −21.70% |
| Nested media | offset, insert | −11.46% | −25.49% |
| Multiple bodies | gap, islands | −11.35% | −25.34% |
| Sheet and dielectric | bridge, loose | −10.41% | −18.45% |

Each cell is the family median of case medians of paired percent changes. All 16 case medians improved, ranging from 6.72% on the loose sheet to 18.12% on the prism. The native arm won 46/48 pairs, with a worst individual slowdown of 17.23% on the fin. Three paired trials per case leave uncertainty about tails. Second members alone gave 11.19% less solver time. Excluding each family in turn gave reductions of 11.35–11.46%. These cases were visible to the investigator. Independent shapes remain necessary.

Median assembly time fell 23.72% across families. Summed over 48 solves per arm, wall time fell from 92.50 to 82.87 s and assembly from 43.23 to 33.95 s. Factorization totals were 2.65 and 2.68 s. The total and family-median statistics use different weighting. Process peak RSS was essentially unchanged, +0.04% by family median, with the largest case median increase +2.55% on the bridge.

## Accuracy

All 96 timed field digests matched per case, including the two automatic audit arms. All 64 captured solution batches and their right-hand sides matched bit for bit between those arms. Actual mesh and geometry fingerprints agreed. Each arm covered 11,552 complex samples and solution columns, including both 0° and 360°. The candidate used the new native functions in every audit.

Separate from the timings, 48 audit solves included a fresh base dense assembly with direct right-hand sides per case. Every equation was evaluated for both arms. The maximum physical backward error was 1.414e−14, equilibrated 3.201e−14, and complex difference normalized to direct-reference channel peak 2.446e−13, rounded up. No comparison or quality gate failed. Maximum estimated condition was below 22,414. Magnitude and phase differences were below 2.25e−12 dB and 7.71e−12 degrees. There were no samples below −80 dB. Keep all current limits.

## Scope

Single-frequency, one-thread global P1 solves, 609–1,368 unknowns, 361 angles per channel. Solver time includes field production and excludes imports and geometry input. This is an implementation equivalence check on identical meshes. It cannot certify physical mesh convergence, deep nulls, analytical agreement or energy conservation. Large compressed systems, recovery, Windows and full application sweeps remain separate tests. The [prior review](https://github.com/14cole/20261028_GRIM/blob/7f152a4dbd39f4bd2b88011da3046dd7953bcc43/orchestration/evidence/records/claude/G2D-0021-v001-review.md) still applies, including argument checks and native manifests before product work.

## Provenance

- [Base 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST). Trial used only [native-p1.patch](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/native-p1.patch) with SHA-256 `f99bd39ff1f7e612202c07bb5fd705630ea3c93eba9ccfbe142977d6cefdfa85`. No scheduler patch. Clean scratch exports.
- Near-library SHA-256 base `38445ddcea6ad61bf5650aab851021f2048347e38ddef05eef54f2f03917b2ba`, trial `04b8c1ab85a8538f61677c0ea704a8d3f15137888c3d3dbfc500b34b8c796990`. No binary publication.
- [Source](https://github.com/14cole/20261028_GRIM/tree/c0cee53da8b379a958a57bd0451ef3f9142f2ddd/orchestration/tools/portfolio). The offline verifier was corrected to compare every observed mesh fingerprint when automatic planning visits identical meshes more frequently than a direct reference. The measurement files had final blank lines removed. Seventeen harness tests passed.
- 2026-12-21 05:19:53–05:26:25 UTC. Linux x86-64, Xeon Platinum 8573C, four CPU quota, 16 GiB cgroup, RAM-backed scratch, 5 GiB solver allowance. Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, GCC 14.2.0. One active solve at a time.
