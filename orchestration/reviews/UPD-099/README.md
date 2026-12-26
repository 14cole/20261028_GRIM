# UPD-099: a dot for each radar look, percent in State, and a finished run replaces the plot

Commit `12f1c5d6` of the Assembly session, on top of UPD-093 and 095 to 098. Corrected in `f204751b`, which came with UPD-100.

**State: right, with the correction in `f204751b`.** As first submitted, the dots of uneven lists were too small or missing. Now `looks.py` is right for all 14 sets of angles, on Linux and on Windows at 100, 125 and 150 percent, and `view.py` and `runs.py` are right as well. The update is what the owner asked for on 2026-12-26: a dot where the radar shoots from, no advice on the azimuth step beside the entries, percent instead of seconds, and a finished run that takes the place of the plot.

## The fault: dots of uneven lists

The size of all dots follows the smallest step in the list, and where dots would run into each other every second, third or later value is drawn. Both are right for a range. In a list with two looks close together, all dots shrink to 2 pixels, which can't be seen on the ring, and looks that stand alone lose their dot (`looks.py`, window of 1400 x 860):

| Azimuths | As submitted | With `tried.diff` |
|---|---|---|
| 0, 0.5, 90, 180, 270 | 3 dots, 2 pixels wide; none at 180 | 4 dots, 10 pixels wide; 0 and 0.5 share one |
| 0, 0.2, 0.4, 0.6, 0.8, 1, 45, 90, 135, 180 | 4 dots, 2 pixels wide; none at 90 and 135 | 5 dots, 10 pixels wide; 0 to 1 share one |
| 0 to 360 in steps of 30, elevations 0, 0.5, 1, 45 | 36 dots, 2 pixels wide | 24 dots, 10 pixels wide; 0, 0.5 and 1 share one |

**Tried:** the size follows the average step, and only dots that would touch the last one drawn are left out. Ranges look exactly as before.

## What was checked, with a finned rocket as the body

| Check | Result |
|---|---|
| `looks.py`: the place of every dot against my own formula, for 13 sets of azimuths and elevations, up to 651,600 looks | Every dot stands on a look that is entered, and on the right side of the body |
| `view.py`: the dots in four themes, with Show bounces, with entries that can't be read | They can be seen in every theme and are gone while the bounces are shown. Entries that can't be read have none |
| Turning the view | 77 ms for a picture with 36 dots, 106 ms with 13,320, 149 ms with 93,396 |
| `runs.py`: five runs at other elevations, frequencies and along another axis; three in a row while an older one is checked; a run that is canceled; one whose mesh is gone; results that are opened | After each run the plot shows that run alone, at a cut that it was solved at. The lines agree with the saved file. A run that is canceled or fails leaves the plot as it was |
| State | Only a percentage while a run goes on, and it never goes back |
| The older checks of the list of runs (`../UPD-073/tab_runs.py`, all 14 parts), with 60 random changes of check marks and cuts | Right: 99 of 99, and 99 curves agree with their files |
| The guide's table of averages for coarse azimuth steps: `steps.py` with a rocket 119 in long at 3 GHz | The same spread: steps of 1° give the average to 0.2 dB, 2° to 2 dB, 5° to 5 dB, 10° to 7 dB. UPD-100 replaces the table by a short paragraph |
| Windows, 1920 x 1080, at 100, 125 and 150 percent, with `tried.diff`: `looks.py`, `view.py`, `runs.py` | Right: 14 of 14, 7 of 7 and 26 of 26 checks; a picture with 36 dots takes 84 to 94 ms while the view turns |
| All tests and probes on Linux, UPD-091 to 099 with `../UPD-097/tried.diff` | 86 of 86 files. All 2,330 recorded results are identical to `main` |
| The 41 tests of the tab, with both patches | Right |
