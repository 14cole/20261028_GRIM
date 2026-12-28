# UPD-164, 165 and 166: GHOST's Geometry and Solver pages

- **Versions:** `dd832b1d`, `8ea9055f` and `aa6debdb` with the corrections of `2e60bc22`, from the GHOST session. The owner approved the 14 changes, the session says.

**State: right, and merged into `main` as `7e66314b`, `4ac2a352` and `cda1a54a`.**

## What is new

**Clear (UPD-164)**

- **The result plot has one color for each frequency, solid lines for VV and dashed ones for HH**, and always a legend. With more than twelve frequencies, a color bar takes its place.
- **The size of the body stands beside the units** on both pages, so a wrong unit is seen at once.
- **Bistatic starts with one incident azimuth**, and the page says how many files a run writes.
- **A half outline solved in 2D says to choose BoR.**

**Less clutter (UPD-165)**

- The Geometry page has two menus, **View** and **Measure**, in place of five rows of controls. Its table shows the values of the materials.
- On the Solver page each sweep has one line, and the progress bar is there only during a run.
- Loading, saving and exporting no longer open a message.
- Six internal settings for round bodies are gone from **Advanced**. They keep their usual values.

**Quicker (UPD-166)**

- **Show in Plotting** plots a result in the Plotting tab. A file is never loaded twice.
- **The entries of the Solver page are there again at the next start.**
- **Both pages have one geometry.** Drop a `.geo` file on either page, or choose it with **Browse…**. When another program has written the file since, the next run takes the new one.
- The accuracy report, the boundary densities and **Open interrupted run…** stand in the menu **More** above the result.

No solver is touched, and no result changes.

## Checked

The code and its tests read in full, and two scripts in GRIM's window: [pages.py](pages.py) and [mixed_drop.py](mixed_drop.py).

| | Result |
| --- | --- |
| Colors, line styles and legend for 1 to 14 frequencies and 1 to 14 incidences, in every theme and in small windows | each curve can be told from the others, and nothing covers the title |
| A curve during the run and after it | keeps its color |
| The number of files that the page tells for a bistatic run | is the number that is written |
| Outlines of 13 kinds: closed, open, strips, half outlines | only half outlines get the hint to choose BoR |
| The entries at the next start, also after the stored ones were damaged in 18 ways | the page opens and solves each time |
| **Show in Plotting** for each kind of result, saved or not | the same curves as in GHOST, and one dataset for each file |
| A geometry file that another program changed, damaged or deleted | the new one is solved, or GHOST says what is wrong |
| Files dropped on each part of both pages, also with **Shift** and during a run | taken once, and they stay in their folder |
| Random steps on both pages | no error |

## Corrected on the way

- With a color bar, the legend stood over the title of a bistatic plot.
- With more than six colors, the curves at one end of the scale could hardly be seen: dark ones on the dark themes, light ones on Windows Classic.
- Of a `.geo` and a `.grim` file dropped together on the GHOST tab, only the geometry was taken.

## For later

None of these gives a wrong result:

- At 1,024 pixels of width, the title and the legend of a bistatic plot still overlap.
- In a narrow window, some tools of the plot on the Geometry page are hidden behind an arrow at the end of the row. [UPD-177](../UPD-177/README.md) has corrected this: the owner decided to remove **Subplots** and **Customize** there.
- In the Plotting tab, the legend of a GHOST result repeats the long file name on each line.

## Tests

UPD-164 to 170 were tested together, as they are in `main` now.

| | Result |
| --- | --- |
| Complete run on Linux | 101 of 101 files, 1,198 tests. Of 2,309 recorded results, 2,308 are the same as before. One has four azimuths in place of two, because the Solver page now keeps the azimuths of monostatic and bistatic runs apart |
| Complete run on Windows | 87 of 87 test files, 14 of 14 probes, 461 tests of GHOST's folder alone |
| Random use of the whole window on Windows | 8,978 actions without an error |
| The scripts of these pages on Windows 10 and 11 ([on_windows.py](on_windows.py), [on_windows_typed.py](../UPD-169/on_windows_typed.py) and [on_windows.py](../UPD-170/on_windows.py) of UPD-170) | right on both. With a folder that may no longer be entered, two messages of Python stand on the console, as before |

The complete runs were made with the last correction of UPD-170 already in place. The one test that came with it was run by itself on both systems afterward.
