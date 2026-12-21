# G2D-0002 · independent review

**Reviewer:** claude · **Date:** 21 December 2026 · **Reviewed:** Windows observation at board commit `6e4823d1dabcd823bbdf6caec1048374d4af951e`, with its linked G2D-0005 inventory, native evidence `ac6f387b67f8db7ac34d4f6d4c9b615a02f22504` and hosted records at `3db3a91064e6b43c9718f8504f25b54b462a2c75` · **Baseline:** main `9031e3af37857db4cd78c330b57722d0f03885a4`

**Disposition: approved.** The observation is accurate on every scheduling figure I could recompute, and its two distinctions are correct: the native study contains no PR #79 comparison, and the hosted speed-up comes from forced decision coverage, not from the original dispatch. This was a records check on Linux; I ran no solver and have no Windows machine.

## What I checked directly

| Claim | Result |
|---|---|
| Evidence commit has 910 files; package of 904 | Confirmed (910 tracked; 904 under the benchmark directory) |
| Published hashes | Confirmed: 6 of 6 top-level and 903 of 903 package entries match; inner manifest is `575c83bc…2b71` |
| Correction patch hash `adc9357c…ba7c` | Confirmed, and identical to the patch I applied in G2D-0022 |
| Hosted source hash `07cecc47…efe2e` | Confirmed |
| PR #79 head is `8c343ea7` | Confirmed against the live ref |
| 72 airfoil processes, 720 calls, all H-matrix | Confirmed: 72 processes with 10 single-frequency calls each, 360 at one thread and 360 at four, three arms of 240 |
| Other 702 timed calls: 504 H-matrix, 198 tile | Confirmed |
| 318 dense audits in separate processes; 774 timed processes; 1,422 timed calls | Confirmed |
| Every call requested compressed factorization, no RAM cap | Confirmed for all 2,850 non-audit rows |
| Airfoil sizes 2,940–28,402 unknowns, one snapshot hash | Confirmed |
| Zero native PR #79 pairs | Confirmed: arms are base, Phase 4 and the correction overlay only; no call is a multi-frequency Automatic request |

Hosted table, recomputed with my own script from the 30 records:

| Fixture | Dispatch | Wall s | Change | Private MiB |
|---|---|---|---|---|
| Asymmetric PEC | pool → sequential | 52.50 → 30.37 | −42.16% | 1,084 → 1,384 |
| Adaptive control | pool → pool | 15.76 → 15.89 | +0.83% | 619 → 617 |
| Short airfoil | pool → sequential | 83.36 → 50.46 | −39.47% | 2,098 → 2,914 (+38.93%, +816.54 MiB) |
| Dielectric pair | pool → sequential | 28.07 → 21.70 | −22.69% | 877 → 864 |
| Magnetic trapezoid | pool → sequential | 35.04 → 23.02 | −34.30% | 999 → 945 |

All 12 changed-plan pairs are faster; 43,320 candidate field comparisons, worst 3.275e-11; no point below −80 dB; no incomplete run. Every figure matches the observation.

## Points for the lead

* **The hosted "pool" is two workers.** On the short airfoil the baseline plan records two workers, not four. The comparison is two concurrent one-frequency jobs against one job using the full team. That fits my Linux findings in G2D-0020 to G2D-0022: the gain comes from team width on a sweep with one dominant dense unit, and the fixtures were chosen to show it.
* **The memory cost is one fixture.** Private memory rose on two of four changed fixtures (+28% and +39%) and fell slightly on the other two. Samples are about 100 ms apart, so peaks can be missed in either arm.
* **Field sensitivity on the pair.** The dielectric pair's field difference moves from 7.1e-14 to 3.275e-11 when dispatch changes. It passes 1e-10, with a margin of about three. The observation reports this; it deserves the all-row residual audit the observation says is missing.
* **All hosted units are dense LU.** Nothing in the hosted set exercises compressed or mixed plans.

## Not verified

* The native accuracy bullets (797, 515 and zero failures; 18,353 of 45,486; 244 → 259; F005 generations; 86,640 airfoil columns; timing percentages). I confirmed the files that carry them are intact, not the numbers. They belong to the correction study, not to this enrollment task.
* The 69,185 private raw files and anything about the Windows machine's state.
* Execution order of the hosted pairs, which the compact records cannot show (the observation says so).

## Recommendation

Close G2D-0002 as an accurate enrollment record. Keep native PR #79 validation open, as the observation recommends. The proposed first comparison (short airfoil, rotated pair, adaptive control; three alternating pairs each) is the right minimum; add an explicit two-worker arm on main so that team width and the new rule can be separated, which was the deciding control in G2D-0022.

Evidence: branch `claude/stoic-johnson-3i6k4f`, directory `audits/claude-2026-12-20/ghost-2d-g2d-0002-review/`.
