# UPD-060: points and lines also on the other side with one checkbox

Commit `a69635b5` on the Assembly branch, on top of UPD-059. State: **right since `db054051`**. A build now asks when both sides lie in the file already but are not exact mirror images (`nearly_there.py`: 0 cases count twice without a word), and long lines near their own mirror image are fast. It waits for the points of the PO Solver tab (`../UPD-063`), because all ten Assembly updates are merged together.

All scripts take the checkout as their first argument.

| Script | What it checks | Result |
|---|---|---|
| `both_sides.py` | 100 vehicles by lot: three to six points and two to four lines on any face, responses without symmetry, settings by lot, with and without shadowing, some placements left out | The checkbox adds exactly the mirrored field, the vehicle looks the same from left and right, and the parts sum up to the saved vehicle (6e-14 of the peak) |
| `saved_by_main.py OLDER NEWER` | A vehicle saved by `main` (version 9), opened and built by this version | Same result to the last digit, all settings kept |
| `nearly_there.py` | The CSV holds both sides already, but the left side is not the exact mirror image | From 0.05 mm on, both sides count twice, 4.6 to 5.1 dB too high for these features, and **nothing is said** |
| `large_files.py` | Time to read large placement files | 20,000 points 0.4 s, 20,000 rows of short lines 0.6 s. A line that lies near its own mirror image takes long: 2,000 segments 2 s, 8,000 segments 20 s and more |

## What was open

**Both sides given, not exactly mirrored.** Two placements count as the same one within 1/10,000 of the largest coordinate, which is 0.03 mm for a vehicle of 0.6 m. Places that were measured or digitized side by side differ by more. The build asks about a mirror image where *another* part has a feature, but not where the *same* part has one close by. `tried_question.diff` adds that question for anything nearer than 10 mm. With it `nearly_there.py` and `both_sides.py` are right, also on the newer `fce2e157`.

**Long lines near their own mirror image** (smaller): every sample is compared with every segment. The tab reads files in the background, so the window stays usable.
