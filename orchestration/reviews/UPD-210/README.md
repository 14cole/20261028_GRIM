# UPD-210, ISAR: rounded sweeps with an offset or in other units keep their full area

Commit 4c3d57d537b1091ad6da47c4187e3ccc52db7438, on top of UPD-208. Reviewed together with UPD-206 to 211 on `main` 7f17623d (tree b91b629a84be987420153b6d22c269b588b7897c). It closes the two gaps that [the review of UPD-206](../UPD-206/README.md) left open.

**The rule now:** the unit of the rounding is the difference of the two step sizes. The steps must be n and n + 1 of it, and an even sweep must stay within half a unit of every position. It needs no list of units and no zero.

[Random sweeps](../../cross_review/results/third_round/scripts/isar_rounded_random.py), wrong ones:

| Even sweeps, rounded | `main` f52955c4 (seed 4) | UPD-206 (seed 4) | UPD-210 (seed 7) |
| --- | --- | --- | --- |
| to a power of ten | 2,772 of 3,808 | 30 of 3,219 | 0 of 3,237 |
| to 2, 2.5 or 5 times one | 2,859 of 3,918 | 32 of 3,336 | 0 of 3,340 |
| to 1/64 | 668 of 941 | 576 of 808 | 0 of 880 |
| and then shifted by an offset | 6,299 of 8,667 | 5,341 of 7,363 | 0 of 7,457 |
| with two samples missing | 5,507 of 7,588 | 600 of 6,457 | 0 of 6,552 |
| Sweeps of two and three passes | 0 | 0 | 0 of 6,243 |

Some steps can be read as two passes or as a rounded even sweep, such as 0, 0.2, 0.5, 0.7. GRIM now takes most of them as even.

- [Eight examples in the image and in Mask Cut](../../cross_review/results/third_round/scripts/isar_rounded.py): all have the area of the exact sweep, targets within 0.32 dB, Include within 0.8 dB.
- [Random uneven and mixed sweeps](../../cross_review/results/second_round/scripts/isar_steps_random.py), seeds 7 and 8: as before.
- [Joined passes in the window](../../cross_review/results/second_round/scripts/isar_pairs.py), ISAR and Composite: one image, the target at its place and level.

**Result:** right. Complete tests: 117 of 117 files on Linux; [Windows run 52508500561](https://github.com/14cole/20261028_GRIM/actions/runs/52508500561): 103 of 103 test files, 14 of 14 probes, 4,339 random actions (seed 6704) without an error. Merged into `main` as `94328261` on 2026-12-29.
