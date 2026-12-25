# UPD-075, 076 and 077: files with other channels, Align across a full turn, ISAR colors for each dataset

Commits `c59986e3`, `2f3db010` and `a9f287f6` of the Plotting session. They answer three points of my own reviews (plotting_three_points, UPD-066), and the owner chose all three.

**State: right.**

What a user notices when a SENTRi file is compared with a PO Solver result:

- **Channels.** SENTRi stores VV, HV, VH and HH, the PO Solver VV, HH and VH. Until now every operation between them was refused with "rcs shape ... != ...". Now it uses the channels that both have, and the status line says "Left out HV (not in 'PO')".
- **Align.** One file from 0 to 355 degrees and one from -180 to 175 have all directions in common. Until now half of them were lost without a word. Interpolate refused, and now also works between the last and the first look.
- **ISAR colors.** An image of a dataset that is 20 dB stronger was shown in one color, because the scale of the first dataset stayed. Now it gets its own, unless the limits were typed or set with the peak button.

## What was checked

| Check | Result |
|---|---|
| All three commits read, with every caller outside the Datasets tab | Sound. Assembly's Strict check still needs files with the same axes and channels |
| `channels.py`: 9 operations on 2 to 4 files with channels drawn by lot, 5 ways of storing, V up or down, holes; against plain arithmetic by channel name | 19,000 cases right, also after saving and loading; no input changed. On `main` before: 367 of 400 wrong or refused |
| `align.py`: Intersect and Interpolate with sweeps drawn by lot (a turn, closed, a sector, with a hole, longer than a turn; degrees and radians); against the definition of a direction | 73,000 cases right. On `main` before: 480 of 600 |
| `memory.py`: Interpolate that adds the look at the seam | Uses less than half of the memory that the window asks for first |
| `window_actions.py`: the buttons of the Datasets tab, with a SENTRi file and a PO result of a known field | The difference is right to the last digits, and so is what the status line says |
| `color_scale.py`, `several_panels.py` of UPD-066 | Every image has its own scale, and the panels of one figure share one |

| The full tests with all six Plotting updates (UPD-075 to 077 and 079 to 081) | Linux 79 of 79 files, Windows 65 of 65 test files and all 14 probes; 41 tests are new. Of 2,330 recorded results 2 change, both meant: the lower color limit of Azimuth vs. Downrange, and the limits of an ISAR composite by 0.013 of 60 dB |
| Random use on Windows | One crash of GRIM. The same fault is in `main` without these updates, and none of them touches it: see `../crash_in_background/README.md` |

## Small points, not needed for the merge

- History names an aligned dataset in the words of the program: "GRIM operation: align_to (mode=intersect, turned_azimuth=-180 for 180 deg)". The status line says it better.
