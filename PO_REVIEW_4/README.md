# PO Solver cross review 4 · Codex

**Use the fixed contact search and the separate visibility correction to make the frequency list repeatable. Keep the conducting-root solver experimental. It matched the nominal 3D reference within 0.5 dB on 3,397 of 3,398 screened samples across four small targets.**

All work is external to GRIM. The reviewed version is [c7edff98](https://github.com/14cole/20261028_GRIM/tree/c7edff98ee165cc1e925faa015015b7656e497e1). The review branch is `codex/po-review-4-c7edff98`, based on [Round 3](../PO_REVIEW_3). The separate [4392375c replay](R1_new) checks compatibility with the newer outline submission. No application or GHOST source, release branch or earlier study was altered.

## Published evidence

| Report | What it determines | Issue 81 | Rebuild from the review root |
|---|---|---|---|
| [R1](R1) · [new submission](R1_new) | Every possible cutoff was probed. The [first diff](R1/cutoff.patch) recovered all 99 changes over 3 dB in 3,456 comparisons. | [Cutoff](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207235178) | `bash PO_REVIEW_4/R1/run.sh` · `bash PO_REVIEW_4/R1_new/repeat.sh` |
| [R2](R2) · [whole 3D baseline](R2/REFERENCE.md) | Current transfer at the touching sheet recovered 518 blocked-root misses over 3 dB, with none lost. | [Reference](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207264407) · [Coupling](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207379812) | `bash PO_REVIEW_4/R2/run.sh --all` |
| [R3](R3) | A true 1 μm step still moved PO by 12.016 dB. A taper restored continuity on two prisms but left the one-bounce absolute miss count unchanged. | [Step](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207160368) | `bash PO_REVIEW_4/R3/run.sh` |
| [R4](R4) | The annular control required deleting buried currents and replacing both root supports. Direct GHOST was faster for the connected round profile. | [Control](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207187059) | `bash PO_REVIEW_4/R4/run.sh` |
| [R5](R5) | The [second diff](R5/split.patch) kept edge visibility independent of longer wavelengths. It removed 310 smaller shifts on 2,160 comparisons. | [Visibility](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207317272) | `bash PO_REVIEW_4/R5/run.sh` |
| [R6](R6) | The 40 mm short-body correction spoiled 183 good looks and left 432 misses on 60 mm cylinders. | [Subtraction](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207396534) | `bash PO_REVIEW_4/R6/run.sh` |
| [R7](R7) | A larger radius and three unevenly spaced fins exposed a 0.605 dB discrepancy on a screened look and an unresolved weak null. | [Held-out body](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207462039) | `bash PO_REVIEW_4/R7/run.sh` |

## What the numbers support

**Code.** The two proposed joint diffs operate on scratch copies during tests. The first handles changes to the search bracket itself. The second handles a different problem, subdivision of partially shadowed edges. Neither guarantees finding contact that lies between every probe. The second can change single-frequency results when only one interpolation rung reaches the contact. Seven unrelated strict failures remain on c7edff98. The newer outline submission fixes one of those.

**Method.** Frequency-list invariance has an exact reference of zero change. The physical-height test requires a separate full-wave reference. A single-solid exterior also showed the discontinuity, so changing only two-solid joints would leave it unresolved.

**Coupling.** The R2 and R7 comparisons use an external Codex solver that combines GHOST modal body operators, additional azimuthal current functions and triangular sheets. Their independent body reference solves the entire triangulated conductor. Both share the fin kernel. The deliberately blocked root keeps field coupling but prevents current from passing through the joint. It is an experimental control. These counts do not estimate an improvement over the PO tab.

Of 3,456 sampled levels on the four sheet configurations, 3,398 span at most 0.5 dB across two 3D meshes and both diagonal choices. The coupled result stayed within 0.5 dB of every one of the four comparison solves at 3,375 of those 3,398. There were zero differences over 3 dB on screened levels and one on the remaining 58. Retain both the individual current and far-field checks. Very different currents can give similar levels. The next useful test is a finite-thickness longitudinal fin where the body surface under the joint must be removed, with independent mesh and equation checks before extrapolating run cost.

## Verification and scope

Run `python -B PO_REVIEW_4/verify.py` for offline checks with Git, NumPy and pandas. This verifies the application baseline, patch applicability, local links, archive integrity, saved scores and signed field differences. Reproduction scripts use the project Python environment on Linux with NumPy, SciPy, Matplotlib 3.7+, pandas, Git and g++. They write review outputs. External kernels are pinned by commit and may need fetching on the first run. R6 uses the archived R2 fields. Timings come from a shared four-core 16 GiB host.

Azimuth starts at +x and increases toward +y. Elevation counts upward from the waterline. A miss exceeds 3 dB in absolute value. Reports retain weak levels and specify the reference, sign convention and depth for every sweep. Full-wave spreads indicate numerical sensitivity. No new measurement, certified physical error, full-size performance claim, or 10 GHz validation of the coupling is implied.
