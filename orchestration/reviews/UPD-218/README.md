# UPD-218, ISAR: positions rounded in the file are read as the even sweep they came from

Commit 815cf67f15b1bb5036d138e72569254b7173ef27, on top of UPD-214. Findings 1, 2 and 3 of the [fourth review](../../cross_review/results/fourth_round/plotting.md). Reviewed on `main` 400f3d1b with UPD-214, 215, 217 and 219 (tree 7f1d729ddcc6767833eef87561834e3cc689ed09).

Image and Mask Cut now use the even sweep that fits the rounded positions, as the shown area did before. Files written by Mask Cut keep the stored azimuths.

**What is right**

| Check | before | with UPD-218 |
| --- | --- | --- |
| 25 MHz in GHz with 2 decimals, strongest false target ([trial.py](../../cross_review/results/fourth_round/scripts/trial.py)) | -11.4 dB | -62.3 dB, as with exact frequencies |
| 0.15 degrees with 1 decimal | -12.1 dB | -43.7 dB (exact azimuths -41.9) |
| 1/3 degree with 1 decimal | -15.7 dB | -58.8 dB |
| One look missing in a rounded sweep ([one_missing.py](../../cross_review/results/fourth_round/scripts/one_missing.py)) | two images in 58 of 234 and up to 85 of 394 | never |
| Two rounded runs joined ([passfix.py](../../cross_review/results/fourth_round/scripts/passfix.py)): shown area wrong | 1,375 of 1,375 | 0 of 1,375 |
| Random sweeps with pictures and Mask Cut ([isar_steps_random.py](../../cross_review/results/second_round/scripts/isar_steps_random.py), seed 10) | 77 sweeps: 3 Include, 1 Exclude, 1 image off, 9 with a false target above -12 dB | 73 sweeps: 3, 1, 1, 8 |
| [Random sweeps with known positions](positions_random.py) (seed 1): 6,638 exact ones, 6,638 truly uneven ones stored finely | | all left as they are |

Two targets, azimuths in steps of 0.15 degrees with one decimal, frequencies in steps of 25 MHz with two decimals of GHz:

- [Every way of forming the image](rounded_ways.py): Recommended, Fast PFA, Accurate PFA, Backprojection, Interp Az, Composite and another window, for a sector, a sector across 360 degrees and a full circle in steps of 1/3 degree. Levels within 0.05 dB of those from exact positions, and no false target: -48 dB or less with the Hanning window, as from exact positions. `main` shows false targets of -13 to -23 dB.
- [In the window](cut_in_window.py): Include and Exclude from ISAR and Composite are as clean as from exact positions, the new datasets hold the stored azimuths and frequencies to the last bit, and the recorded script forms the same image.

**What had to change first (corrected, see below): short exact sweeps with two or three looks missing.** GRIM took some of them for two or three rounded runs whose looks alternate. The shown area then shrank to a third, and the looks moved by up to half a step. `main` got all of them right.

[Exact sweeps with single looks missing](exact_with_missing.py), 300 random ones each (seed 1), positions changed / shown area less than 0.7 of the right one:

| Looks | 2 missing | 3 missing | 4 missing |
| --- | --- | --- | --- |
| 16 | 0 / 0% | 5.7 / 4.7% | |
| 20 | 7.3 / 6.0% | 3.0 / 3.0% | 40.0 / 5.3% |
| 24 | 10.3 / 6.3% | 13.7 / 7.7% | 33.3 / 4.7% |
| 30 | 2.7 / 2.7% | 2.3 / 2.0% | 11.7 / 3.3% |
| 41 and 61 | 0 / 0% | 0 / 0% | 0.3 / 0.3% at most |

[An example](short_missing.py): 24 looks in steps of 0.5 degrees, looks 4 and 11 missing.

| | `main` | with UPD-218 |
| --- | --- | --- |
| Shown area | ±0.75 m | ±0.25 m |
| Target at 0.57 m | in the picture | outside of the picture |
| Exclude around a target at 0.25 m leaves | -19.6 dB | -8.1 dB |

Cause: `_passes_without_rounding` reads each second look by itself. There the steps are two units, and three where a look is missing, which looks like rounding. The guard `_LARGER_STEPS` only covers sweeps of one and two units.

[Trial](few_looks_missing_trial.diff), five lines at the start of `_passes_without_rounding`: a sweep whose steps are whole multiples of the smallest one, with fewer than four larger ones or a mean step under 1.15 of the smallest, only lacks looks and stays as it is. With it 0% for two and three missing looks at every length, and everything in the first table stays as good. With four and more looks missing out of 30 or fewer it is as submitted.

## Correction, commit 0db751c75b4cd574340ee854f375c67c349ed32e

It holds the five lines of the trial and a test with 16, 20, 24 and 30 looks. The test fails without them. Checked on `main` 0f3d4736 with both commits (tree 9d12e4a852e907a6ecde3e5e838031cc08c20970):

- Exact sweeps with one, two or three looks missing (seed 3, 300 of each): 0% moved, 0% with a wrong area, at every length. With four missing out of 20, 24 or 30 it still happens: 8 to 38% moved, 2 to 6% with too small an area.
- The example with 24 looks: ±0.75 m shown, and Exclude leaves -19.6 dB, both as in `main`.
- Two rounded runs joined: 0 of 1,375 wrong, and 0 of 4,000 even sweeps touched.
- Every way of forming the image, Include, Exclude and the recorded script: as in the list above. Random sweeps with pictures and Mask Cut (seed 11): 61 sweeps, 1 Include, 1 Exclude, no image off, 6 with a false target above -12 dB, all of them sweeps with mixed steps.

**Found after the merge by the [fifth review](../../cross_review/results/fifth_round/tabs.md):** even sweeps whose step is up to about 0.1 unit above a whole number of units of the last decimal still aren't recognized, as before this update. Steps of 0.105 to 0.11 degrees with one decimal show a false return 15 dB below the target.

**Result:** right. Merged into `main` as `9afda8b1bb3a09215d04406dd8304bc168cc9504` on 2026-12-29. Complete tests: [Windows run 52536624644](https://github.com/14cole/20261028_GRIM/actions/runs/52536624644): 14 of 14 probes, 5,133 random actions (seed 6710) without an error, 101 of 103 test files right at once and the other two when run alone. Neither has to do with this update: `test_declared_conventions` compares two PTM files byte by byte, and their time stamps fell into two different seconds; `test_po_solver` dropped a file on a line of the material list that Windows had not laid out yet. Linux: 117 of 117 test files and probes, 1,489 tests (7 new), 2,308 recorded results the same as in `main`, none changed; 680 random actions on the Plotting tab (seed 6741) without an error.
