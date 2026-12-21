# GHOST 2D · Paired operator recovery and native memory evidence

21 December 2026 · [Dashboard](https://github.com/14cole/20261028_GRIM/tree/ghost-2d/orchestration) · [Independent review](https://github.com/14cole/20261028_GRIM/blob/a25ee7b7715a25c84743cd1500034b540546d6f6/orchestration/evidence/records/claude/G2D-0029-v001-review.md) · [Memory study](ACCOUNTING.md) · [Reproduction](REPRODUCE.md) · [Offline checker](verify.py)

**Research disposition.** A rejected list can be replaced in both polarization operators at modest additional storage. This addresses a real counterexample to the earlier one-channel experiment. A missed defect still cannot trigger a rejection-based repair. Keep automatic selection, production code, thresholds, admission and forecast unchanged. The high-contrast row rule did not generalize.

## G2D-0034 · One shared list, two polarizations

On pristine [9031e3af](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix.py), airfoil in inches, 8 GHz, P1, 22,794 unknowns, VV and HH, 361 azimuths each. Automatic factorization, automatic RHS compression, width 256, 12 GiB. First independent draw fixed to the [native failure](https://github.com/14cole/20261028_GRIM/blob/c2187d4f98d984637398f47eedca12d18ac4fcfb/orchestration/evidence/records/windows/G2D-0019-v001-rejection.md), 1108550776434041670. TE corresponds to VV here, TM to HH.

| Operator | Trigger max scaled | Rows over 1e−11 before | After | Worst scaled error after on changed rows |
|---|---:|---:|---:|---:|
| VV | 4.94e−12 | 26 | 0 | 6.12e−13 |
| HH | 1.76e−11 | 48 | 0 | 6.23e−13 |

The [census](raw/paired-census.json) fetched all 22,794 columns of each of the **356 affected rows** in each polarization from the coefficient oracle. It verified unchanged block identities outside this list and unchanged normalization denominators. The separate [reviewer's all-row scan](https://github.com/14cole/20261028_GRIM/blob/992a0e69a0c728f2c24e5bd20248adb7c3b6718e/audits/claude-2026-12-20/ghost-2d-g2d-0029-review/results/census-summary.txt) covered the other rows on the earlier assemblies. This study did not repeat a full 22,794-row census.

The [hook](scripts/paired.py) waits for the existing release test to reject. It rechecks both channels and attributes all failing rows in both norms with [the pinned selector](https://github.com/14cole/20261028_GRIM/blob/b84776992e66db44383559885b93302bdfe8e9e3/scripts/multilist.py). A single matching low-rank list must account for at least 80% of error on every failing row and leave less than 90% of the permitted error unattributed. Here node 140 accounted for 97.69%. Both partner lists (ranks 18 and 16) had identical support, 356 × 1,069. No node ID or polarization was selected in advance.

The experiment allows **one attempt** on an in-memory pair. It requires a shared ledger, matching order, columns, ranges and validation draw, at most 524,288 entries per list, bounded extra sample work and zero oracle tails on the replacement. Charge both exact lists and indexes while old blocks remain alive. Rebuild norms and product indexes in drafts. Verify the original draw, the exact calibration rows, two additional draws, and the original draw again. Check integrity and original layout before returning either operator. The joint build must return before either solve can start. Separate assemblies, spooled partners and conflicting lists are outside this experiment. Corruption before a new worker checksum remains possible.

* Net payload increase 11,402,848 bytes. Ledger increase 12,215,120 bytes (11.65 MiB), including both complete replacements and indexes. No credit taken for released blocks.
* Added 9,133,460 paired coefficient positions (380,564 in the replacement plus three samples of 128 × 22,794), about 13.3% over the clean 68,727,127. Count each shared query once.
* [Four-thread run](raw/paired-4t.json) 134.36 s, 2,463 MiB peak RSS. Assembly 94.13 s, factorization 11.36 s, condition estimation 9.53 s. Repair including rechecks 12.16 s **within** assembly. Condition estimate 77,772. The two-thread audit and four-thread run returned identical field digests. The two-thread measurement includes extra work and competing workloads.
* [HH-only comparison](raw/single-4t.json) on this host, same seed and four threads, 126.67 s and 2,531 MiB peak RSS. The paired version took 7.69 s longer (+6.1%) and added 6,117,512 bytes of reserved storage compared with that repair. It also fixes the partner. With just one sequential pair, the lower observed process peak does not establish a memory saving.
* Relative to the earlier passing compressed control, maximum channel-peak differences were 2.16e−12 VV and 3.71e−12 HH. The maximum changes were 5.73e−9 dB and 4.15e−8 degrees. No direction below −80 dB. HH matched the earlier repair exactly. Claude independently compared that HH repair to full-size dense LU at 2.72e−12 of peak. No full-size dense VV reference was available here. These are primarily compressed comparisons.

## How often would this help?

[Frequency screen](scripts/screen.py) · [Incidence calculation](raw/incidence.json). Fresh solve request per frequency, fixed fit, one assembly and BLAS thread. At 1–3 GHz Automatic chose dense LU. At each higher frequency, after calibration, the harness drew 16 independent stratified holdouts on **the same assembled pair**, plus two diagnostic draws kept outside the denominator. The harness stopped before factorization. It never retried until a draw passed. These are measured probabilities of a rejection trigger, not an empirical count of completed tiled fallbacks or measured end-to-end sweep timings.

| GHz | Unknowns | Route | Independent rejected | Worst holdout error |
|---|---:|---|---:|---:|
| 1 / 2 / 3 | 2,996 / 5,788 / 8,666 | Dense, passed | n/a | n/a |
| 4 | 11,452 | Paired | 0/16 | 3.26e−12 |
| 5 | 14,346 | Paired | 0/16 | 8.68e−13 |
| 6 | 17,120 | Paired | 0/16 | 8.67e−13 |
| 7 | 20,008 | Paired | 0/16 | 2.10e−12 |
| 8 | 22,794 | Paired | 8/16 | 2.92e−11 |
| 9 | 25,672 | Paired | 0/16 | 1.52e−12 |
| 10 | 28,466 | Paired | 0/16 | 2.80e−12 |

At 8 GHz all 48 affected HH rows lie in a single 178-row leaf. The 26 VV rows are a subset. Both channels get the same stratified positions. For this defect the chance is therefore **48/178 = 26.97%**, not the sum of the two percentages. The observed 8 of 16 is a small-sample result. Under this model the probability of at least eight rejections in sixteen draws is about 4.2%. Replaying just the production row selector on 4,000 seeds yielded 26.85% HH and 14.68% VV. The model predicted all 18 actual 8 GHz outcomes, including the held-apart failure and control. The zero counts elsewhere cannot rule out other localized defects. None of the selection-only replays are solves.

For this observed matrix roughly 73% of initial draws miss the affected rows and would bypass the repair. Ten independent draws would be needed to exceed 95% detection for this one pattern. Blanket repeated validation is an expensive way to find a localized problem. Next, test independent low-cost list checks against blinded natural failures and measure false triggers on ordinary geometries.

## Asymmetric controls

[Challenge setup](scripts/fixtures.py) · [All-row calculations](scripts/census.py). Five offset, magnetic, lossy P2, rotated oval and lobed inclusion cases (1,088–1,280 unknowns) plus a reverse-channel control. A deliberate 2e−6 list bias before checksum avoids calibration in both channels and avoids the triggering sample in the partner. All six repairs cleared both operators' complete row censuses. Every one of **4,332** delivered solution columns passed the physical and equilibrated checks against same-mesh dense LU and the 1e−10 field comparison. Worst physical 5.44e−14, equilibrated 2.34e−13, field 4.84e−12. Reverse-channel and original repairs had identical fields. Six controlled denials covered two damaged lists, entry cap, storage cap, second-channel holdout failure, cancellation and draft checksum damage. Each retained original block layout and ledger count without releasing a candidate.

**Clean counterexample.** The unchallenged lobed inclusion passed the product gates and missed the field threshold at six VV angles (maximum 1.028e−10). The unmodified solver reproduced the same fields and six misses on three validation seeds (7, 777, 1277). A repair was never triggered. Keep the clean counterexample in the denominator. The controlled repair does not establish a remedy for quiet-row error.

## Other decisions

Re-tabulating Claude's [32 high-contrast records](https://github.com/14cole/20261028_GRIM/blob/992a0e69a0c728f2c24e5bd20248adb7c3b6718e/audits/claude-2026-12-20/ghost-2d-g2d-0029-review/results/row.jsonl) confirms that the row rule moved equilibrated misses from 1,183 to 1,169 while field misses rose from 2,857 to 2,943. Only four of sixteen requests per arm were clean. Among the fourteen passing the product gates per arm, field misses also rose from 2,292 to 2,377. Hold this rule. That comparison is an arithmetic check of the independent evidence.

[0035](ACCOUNTING.md) reconciles two different Windows shortfalls. Existing telemetry supports further study of ownership. It does not authorize new memory credit. No new desktop run was requested. Linux only, no GUI, hardware fault injection, GPU, energy or reciprocity validation in this round. No new defaults or accuracy settings.
