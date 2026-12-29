# UPD-219, Range Cal reads the time convention as the other tools do

Commit 1320cf6f7e11ccc949f08db43aa167562c38bc60, taken by itself. It was submitted as a revision of UPD-214, which is in `main` without it. Finding 5 of the [fourth review](../../cross_review/results/fourth_round/plotting.md).

Range Cal had its own search for the time convention, which knew only j. A file with `exp(-iwt)` was calibrated without a word, and the target moved from 0.50 m to 0.10 m. Now it uses the same reading as ISAR and the exports.

| [Declared](../../cross_review/results/fourth_round/scripts/convention_range_cal.py) | before | now |
| --- | --- | --- |
| `exp(+jwt)`, `exp(+iwt)` | target at 0.50 m | target at 0.50 m |
| `exp(-jwt)` | refused | refused |
| `exp(-iwt)`, `-iwt` | calibrated, target at 0.10 m | refused, with the file and its sign named |

**Result:** right. Waits for the next complete tests.
