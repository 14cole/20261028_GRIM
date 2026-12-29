# UPD-206, ISAR: an even sweep stored with rounded positions has its full area again

Commit b6c715a86db8e8daa3b8d2b097e0989ba027a37e, reviewed together with UPD-204 and 205 on `main` f52955c4 (tree 0478813cb17d309c286ef10f400ea2f1b95f6919). [The finding](../../cross_review/results/third_round/plotting.md).

Random sweeps, 30 to 45 s, [isar_rounded_random.py](../../cross_review/results/third_round/scripts/isar_rounded_random.py), seed 4. Wrong means that the step, and with it the area, is off by more than a fifth.

| Sweeps | `main` | with UPD-206 | trial of the orchestrator |
| --- | --- | --- | --- |
| Even, rounded to decimals | 2,772 of 3,808 wrong | 30 of 3,219 wrong | 0 of 5,207 |
| Even, rounded to 2, 2.5 or 5 times a power of ten | 2,859 of 3,918 | 32 of 3,336 | 0 of 5,333 |
| Even, rounded to 1/64 | 668 of 941 | 576 of 808 | 0 of 1,285 |
| Even, rounded, and then shifted by an offset | 6,299 of 8,667 | 5,341 of 7,363 | 0 of 11,825 |
| Two and three passes that alternate | 0 of 7,370 | 0 of 6,262 | 0 of 10,062 |

- The eight examples of the finding ([isar_rounded.py](../../cross_review/results/third_round/scripts/isar_rounded.py)) have the area of the exact sweep again, and the strong target at 1.2 m is there.
- Uneven and mixed sweeps ([isar_steps_random.py](../../cross_review/results/second_round/scripts/isar_steps_random.py), seed 6) read the same as on `main`.

**Result:** right for the usual files, and worth having in `main` now. Sweeps that got an offset after the rounding, and units such as 1/64, were still open here. UPD-210 closes both. Complete tests: 117 of 117 files on Linux; [Windows run 52508500561](https://github.com/14cole/20261028_GRIM/actions/runs/52508500561): 103 of 103 test files, 14 of 14 probes, 4,339 random actions (seed 6704) without an error. Merged into `main` as `4a1c5b36` on 2026-12-29.
