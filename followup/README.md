# G2D-0034 · Paired recovery, repeat timings and detection

[Primary results and operator census](../README.md) · [Measurement procedure](METHOD.md) · [Records](records/) · [Checker](check.py) · [Native accounting](../ACCOUNTING.md) · [Dashboard](https://github.com/14cole/20261028_GRIM/tree/ghost-2d/orchestration)

**Decision.** Keep the repair in research. The benefit to test next is avoiding costly fallback. Do not promise a speedup for clean requests. Preserve all validation, memory and physical accuracy limits. The method does not fix the separate high-contrast field misses.

## End-to-end measurements

Fresh Linux processes on the same host, four threads, 12 GiB budget, airfoil 8 GHz, 22,794 unknowns, 361 angles × two polarizations. All six solves used the captured rejection draw on the same main revision and passed the existing quality gate. The initial pair ran both then HH. The next two pairs alternated order. Each entry gives the median and full range across three solves. The last column is the median of three within-pair percentage changes.

| Measurement | HH repair only | Both polarizations | Paired change |
|---|---:|---:|---:|
| End-to-end s | 126.67 (125.94–128.55) | 134.36 (130.65–134.54) | +4.67% |
| Peak RSS MiB | 2,431 (2,401–2,531) | 2,463 (2,422–2,510) | +0.88% |
| Repair and checks within assembly, s | 6.46 (6.39–6.97) | 11.99 (11.64–12.16) | +82.07% |

The paired version took 4.71–7.69 s longer. Its median assembly, factorization and condition estimation took 94.13, 11.48 and 9.44 s. The peak memory difference changed sign across repetitions. The retained storage increase is real. The ledger includes 6,117,512 additional bytes compared with the one-channel repair. Production fallback was not timed in these pairs.

* Replacing HH alone leaves 26 VV rows over the 1e−11 operator limit. Replacing both lists cleared **26 VV and 48 HH** violations across the 356 affected rows. This was a separate full-width audit of the affected support.
* Fields, ranks and coefficient counts matched across repeats of each arm. Maximum differences against an earlier passing **compressed** control were 2.16e−12 VV and 3.71e−12 HH relative to their channel peaks. HH was identical across arms. The independent full-size dense reference covers HH only. See the [independent review](https://github.com/14cole/20261028_GRIM/blob/a25ee7b7715a25c84743cd1500034b540546d6f6/orchestration/evidence/records/claude/G2D-0029-v001-review.md).
* In the 1–10 GHz screen only 8 GHz triggered rejection. Eight of sixteen independent samples rejected there, with zero of 96 at the other hierarchical frequencies. Automatic chose dense at 1–3 GHz. These were repeated validations of fixed operators, not 112 full sweeps. The independent row census places the true sampling probability for this defect at **48/178 or 26.97%**. The remaining draws would never start a rejection-based repair. This experiment does not measure a real-world fallback rate.

## Can a small number of additional rows help?

The [diagnostic](probe.py) takes the worst calibration row under either existing operator metric in either channel. From its leaf, it checks eight fresh, evenly stratified positions after a passing independent draw. The airfoil frequency and defect were already known. The algorithm used no prior row locations. This is a retrospective test and stops before factorization.

**It caught this defect.** The maximum calibration error was 4.37e−12 at position 12,376 in the permuted ordering. The [probe](records/probe-air.json) found one VV and three HH violations in the selected leaf. The maximum reached 2.01e−11. All eight classifications in both channels agreed with the separate census. The extra oracle work was 182,352 paired positions, 0.27% of the control count. Recomputing scores and integrity checks took 0.52 s and checking the rows took 0.20 s on one diagnostic run. This excludes original holdout work. It does not measure end-to-end overhead.

**Conditional on this passing control**, 48 HH violations occupy part of the risk-selected leaf. The calculated chance of hitting at least one using the eight bins is 99.06%. Eight fresh rows drawn uniformly across the entire matrix would have a 1.69% chance. These are exact sampling calculations on one known pattern. The calculation says nothing about how often the ranking selects the right leaf. A fault outside that leaf could escape every extra check.

None of the offset, magnetic, lossy P2, rotated oval or lobed controls triggered. These five observations do not bound false rejections. In particular, the ordinary lobed control still has six VV field differences above 1e−10 in separate dense audits. A check on operator rows cannot certify field accuracy. The [original asymmetric tests](../README.md) cover 4,332 solution columns after induced repairs. No check here replaced their dense audits.

## Next decision

Keep the probe separate from the repair until a reviewer can test the pinned rule on unseen examples. Include a second natural failure, defects away from the top leaf, high contrast, paired conflicts, material controls, validation costs and the total cost including fallback. A fixed number of extra rows is promising only if it can reduce costly failures while preserving the original gates. A representative native comparison and an explicit release decision would still be required. No production branch was changed.
