# UPD-161 to 163: the PO Solver's list of runs

- **Versions:** `a2ce3599` (UPD-161), `de7ae70c` (UPD-162), `97b406c4` with the corrections of `edeb1afb` (UPD-163), from the PO Solver session. The owner approved the three improvements, the session says.

**State: right, and merged into `main` as `87e3ffc5`, `b6f89a44` and `fd400018`.**

## What is new

- **The list stands beside the shape**, above the plot, and is hidden while there are no runs. A window of 1366 x 700 shows six runs and all entries. Before, it showed one run and cut off the name of the result. **Open result…** stands below the entries.
- **The list tells the runs apart.** **Material** names the blocks that have a coating, such as `nose: magnetic_100mil`, or the coating alone if it covers the whole body. The new column **Looks** has the frequencies and elevations, and the azimuths unless they are a full turn. The name proposed for a result has the block in it as well.
- **A click on a finished run plots it alone**, and so do the arrow keys. The checkboxes add others. **Use as the body in Assembly** is offered only while the plot shows the marked run. Before, one run could be in the plot and another one marked, and Assembly got the one that wasn't seen.

No result changes, and no calculation is touched.

## Checked

The code and its tests read in full, and three scripts in GRIM's window: [runs_apart.py](../UPD-162/runs_apart.py), [clicks.py](../UPD-163/clicks.py) and [rocket_runs.py](../UPD-162/rocket_runs.py) with the example rocket.

| | Result |
| --- | --- |
| 84 random choices of coatings on a mesh with six blocks: the text of the list, the proposed name and the files that the solver took, while the run waits, when it is done, and when its file is opened again | as said |
| 100 random looks, compared with what the result file holds | the same |
| The widths of the columns at 34 sizes of the list, and 14 runs in it | whole or cut with "…", no scroll bar |
| Clicks, keys, drags over the list, boxes, runs that wait or go on, 650 random steps | what is marked, checked, drawn and offered to Assembly fits each time |
| The tab at six window sizes and at the smallest one, at 100, 125 and 150 percent ([tab_window.py](../UPD-073/tab_window.py)) | nothing cut or covered, and no wider than before |
| Times: the pointer over five curves of 3,600 looks, a mesh of 131,072 triangles, three runs at once, closing GRIM in a run | no pause longer than half a second, all runs stopped 0.1 s after closing |

## Corrected on the way

- With **Show bounces** open and a run in the list, the tab needed a window of at least 1345 pixels, 211 more than before. The entries for the rays stand below the shape and the list now.
- Two different coatings with the same file name were shown as one once the run was done.
- With long names of coatings, the proposed name could be too long for a file. Above 100 letters it counts the coatings now, such as `box_po_2_coatings`.
- Two tests depended on the fonts of the system and failed on a Windows without a screen.
- Two sentences in the guides still said that Assembly takes +y as the nose.

## Tests

The complete runs on Linux and Windows are on the page of [UPD-160](../UPD-160/README.md), which went into `main` together with these.
