# UPD-213, ISAR: a sweep whose step changes beside 0/360 or 180/-180 degrees stays one aperture

Commit 4ac55618088b1e4b43b754396e2b5da36ae85dc1, on top of UPD-210. Reviewed with UPD-212 on `main` 2291f6ef (tree 63c376d58ede2d757a172c9413df02602bae335e). An older fault, found by the Plotting session and repeated here on 2026-12-29.

GRIM looked for gaps on the stored azimuths and joined the sectors at the seam afterwards, so a step beside the seam was not compared with those on its other side. Now a turn starts at its widest gap, wherever the seam lies.

| Check | before | with UPD-213 |
| --- | --- | --- |
| [Random sweeps across the seam against the same ones turned away from it](../../cross_review/results/third_round/scripts/isar_step_change_at_seam.py) | 947 of 28,597 got other sectors (seed 1) | 0 of 50,345 (seed 2) |
| [Sectors, centers and Composite looks of 3,000 random sweeps](same_sectors.py): sectors, circles, circles with both ends stored, with a finer part, with a second pass, sweeps longer than a turn, single looks at the seam (seed 2) | | the same but for circles: with a second pass the looks of Composite now run on through the seam, and with a finer part beside the seam they have no center any more, as every other circle |
| [Random sweeps with pictures and Mask Cut](../../cross_review/results/second_round/scripts/isar_steps_random.py), seed 9, 76 sweeps | | the same as before |

**Result:** right. Merged into `main` as `400f3d1bfa650dab7382a7a3c7ed4b5500707e8a` on 2026-12-29. Complete tests on the same day together with UPD-212, which is held back: [Windows run 52513376954](https://github.com/14cole/20261028_GRIM/actions/runs/52513376954): 103 of 103 test files, 14 of 14 probes, 2,561 random actions (seed 6706) without an error. On Linux the 9 test files and 3 probes about ISAR, Mask Cut and recorded scripts, 1,099 recorded numbers the same as in `main`. The same 12 files once more with this update alone on `main` (tree 8fed913cccc5fe50f4be809031a8f9917e3e6c60): passed, the same 1,099 numbers. An independent reviewer found nothing against it ([fourth review](../../cross_review/results/fourth_round/plotting.md)).
