# UPD-214, Plotting and ISAR: exp(-iwt) is read like exp(-jwt), a held sector beside a stored 360 keeps its name

Commit eedc8b50225f8a888123b07036880681540c3b1b, on top of UPD-213. Findings 4 and 5 of the [fourth review](../../cross_review/results/fourth_round/plotting.md). Reviewed with UPD-215 on `main` 400f3d1b (tree e91ccdc2fd783f78b7b8c2dfbe24d29646050aaa).

| Check | before | with UPD-214 |
| --- | --- | --- |
| [Target at (+0.40, +0.70) m, five ways to declare a negative time sign](../../cross_review/results/fourth_round/scripts/convention.py) | `exp(-iwt)`, `exp(-i*omega*t)` and `-iwt` were read as if nothing were declared, and the target stood mirrored through the origin | all five at (+0.40, +0.70) m |
| [Held sectors beside a direction stored twice](../../cross_review/results/fourth_round/scripts/held.py) | "Az 0 to 360 deg" for 0 to 10 with the stored 360 | "Az 0 to 10 deg" and "Az -180 to -170 deg" |
| [A sector across the seam](../../cross_review/results/fourth_round/scripts/name1.py) | | "Az 350 to 10 deg", as before |

PTM and PIO export follow the same reading. Assembly accepts only `exp(+jwt)` and refuses every other text, so nothing changes there. Range Cal had a copy of its own and follows with UPD-219.

**Result:** right. Merged into `main` as `27f820306fa1ba7d870d09b47862723e2845151d` on 2026-12-29. Complete tests with UPD-215 on 2026-12-29: [Windows run 52523509075](https://github.com/14cole/20261028_GRIM/actions/runs/52523509075): 103 of 103 test files, 14 of 14 probes, 3,069 random actions (seed 6707) without an error. Linux: 117 of 117 test files and probes, 2,308 recorded results the same as in `main`, none changed.
