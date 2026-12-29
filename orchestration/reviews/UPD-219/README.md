# UPD-219, Range Cal reads the time convention as the other tools do

Commit 1320cf6f7e11ccc949f08db43aa167562c38bc60, taken by itself. It was submitted as a revision of UPD-214, which is in `main` without it. Finding 5 of the [fourth review](../../cross_review/results/fourth_round/plotting.md).

Range Cal had its own search for the time convention, which knew only j. A file with `exp(-iwt)` was calibrated without a word, and the target moved from 0.50 m to 0.10 m. Now it uses the same reading as ISAR and the exports.

| [Declared](../../cross_review/results/fourth_round/scripts/convention_range_cal.py) | before | now |
| --- | --- | --- |
| `exp(+jwt)`, `exp(+iwt)` | target at 0.50 m | target at 0.50 m |
| `exp(-jwt)` | refused | refused |
| `exp(-iwt)`, `-iwt` | calibrated, target at 0.10 m | refused, with the file and its sign named |

**Found after the merge by the [fifth review](../../cross_review/results/fifth_round/tabs.md):** a negative convention that GRIM doesn't recognize, such as `e^{-jwt}` or `exp(-j2*pi*f*t)`, is still calibrated as `exp(+jwt)` without a word, as before this update.

**Result:** right. Merged into `main` as `0f3d4736a2cef9204579b771f975a4b0b385be72` with UPD-217 on 2026-12-29. Complete tests of both together on 2026-12-29: [Windows run 52530509688](https://github.com/14cole/20261028_GRIM/actions/runs/52530509688): 103 of 103 test files, 14 of 14 probes, 4,535 random actions (seed 6709) without an error. Linux: 117 of 117 test files and probes, 2,308 recorded results the same as in `main`, none changed; 1,163 random actions on the Plotting tab (seed 6740) without an error.
