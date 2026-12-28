# UPD-179: ISAR and Composite show every target with its right level by default

- **Version:** `3e7def06`, from the Plotting session. Both points come from its own review of the ISAR math, and the owner asked for them.

**State: right, and merged into `main` as `009e1a0e`,** together with [UPD-180](../UPD-180/README.md), which builds on it.

## What is new

- **Recommended is the default method.** It sums the measured samples at their own angles (backprojection), also for the looks of a Composite. The older default, **Fast PFA**, smears targets away from the center and shows them too low: a target 3 m from the center in a 20° sweep by 7.9 dB. Only with **Interp Az** on, a sector below 90° uses **Accurate PFA**.
- **Fast PFA says from which distance on it reads more than 1 dB low.**
- **The corners of a wide sector stay blank** where the samples can't tell places apart. Before, targets there appeared too low, and a second time elsewhere. An entered scene is still shown whole. Only the display is blank, the image data are complete.

ISAR and Composite images change for this reason, and have other pixels. No other plot changes.

## Checked

| | Result |
| --- | --- |
| [levels.py](levels.py): 520 random images of one exact target (3° to a full circle, gaps, uneven angles, Composite, elevation 0° and 20°) | level right to 0.2 dB, on a full circle to 0.5 dB between two pixels, place right, equal to the plain sum of all samples to 2e-7, and the shown area right at 7,954 places. In 40 of these images, `main` read up to 1.7 dB low, and showed false spots up to −9 dB |
| [large.py](large.py): up to 2001 × 1601 samples | 10.8 s and 2.5 GB instead of 3.3 s and 0.8 GB. The memory it asks for is always enough, and too large an image is refused with a clear message |
| [in_window.py](../UPD-180/in_window.py): a body of 26 points in the real window, all methods | the nose, 1.1 m from the center, reads −0.02 dB. Before, −7.05 dB with the default |
| Measure, comparison, markers, Composite, the moving aperture and scripts | right, also beside blank corners |

## Tests

| | Linux | Windows |
| --- | --- | --- |
| Test files | 106 of 106, with 1,243 tests | 92 of 92 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against `main` | only images of ISAR and Composite change, as intended. The place of a part in such an image moves by at most 0.004 m | |
| The scripts above | all right | all right on Windows Server 2022 and 2025 |
| Random use of GRIM | 1,978 actions on the Plotting tab, no error | 7,516 actions in all tabs and 4,294 on the Plotting tab, no error |

## Good to know

An image takes longer than before: 401 × 401 samples 0.7 s instead of 0.2 s, 1001 × 801 samples 2.7 s instead of 0.8 s. **Fast PFA** is still in the list of methods (**Plot Settings**).
