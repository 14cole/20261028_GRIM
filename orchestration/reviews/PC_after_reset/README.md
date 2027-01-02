# The present `main` on the owner's Windows PC

**Not run yet.** The owner agreed on 2026-12-29 to one check on their PC once the corrections of that day are in `main`, so that a single run covers all of them. The PC's last check was [cc7573ce](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8170247010) (186 updates), without PowerPoint.

## What is asked

Version: `fd2fc961b4c70cbf3449f1b1b818e4fd41cfa8ec`, 283 updates. The complete tests, the probes and random use of every update have run on GitHub's Windows machines, so none of that is needed. Only what a real PC adds:

1. **The update over the old test folder.** Copy the new version over the test folder of the last check, with its `.venv`, and delete nothing. Then start `Launch_GRIM.bat`, `tools\FREDDY\Launch_FREDDY_GUI.bat` and `tools\GHOST\Launch_GHOST_GUI.bat` as with a double-click. Expected: each window opens, all seven tabs of GRIM open, no error in the console.
2. **The real PowerPoint.** Decks from the PPT tab with and without a template:
   - two files side by side, one with azimuths from -180 to 180 and one from 0 to 360: azimuth sweeps over the whole turn, a sector across the seam (350 to 10 degrees), a frequency sweep and Statistics. Expected: the slides show what the preview shows, both files in every plot;
   - figures taken over from Plotting: an ISAR image of a sector of 60 degrees or more (its blank corners stay blank), Phase Analysis with several datasets, and a held plot with a percentile band;
   - titles: a template whose title box has **Wrap text in shape** turned off (Shape Format > Size & Properties > Text Box), and a title of about 150 letters. Expected: a warning that names the layout, or the slide whose title leaves its box. Also a title that wraps to two lines and fits its box, in the normal template. Expected: no warning;
   - the **Image Imprinter**, with a script that works in a presentation of its own without a window, about a minute:

         TEST_FOLDER\.venv\Scripts\python.exe orchestration\reviews\PC_after_reset\imprinter_check.py TEST_FOLDER

     Expected last line: `ALL IN: 15 right, 0 wrong`. The two lines about a group are new: GRIM now reads each size back, and PowerPoint could round more in a group. Its four lines about "a crop of 60 percent" ask what PowerPoint does with crops that together take away more than the picture. If one of them says WRONG, that is a finding for the PPT session, so please post those lines. Then once by hand: select a picture, **Capture**, select two others, **Imprint**. And once with a filled and an empty title placeholder selected beside the picture: **Capture** takes the picture, or names what it can't read. Please note which;
   - closing GRIM with two slides in the deck that aren't exported: GRIM asks, and **Export deck** writes the file with PowerPoint and then closes GRIM. Expected: a small message with **Keep GRIM open** while PowerPoint works, the file holds both slides, and no PowerPoint window stays behind. Once more with **Cancel**: GRIM stays open with the deck.
   - replacing a report: one that is closed (GRIM asks first), one that is open in PowerPoint, and one that PowerPoint saved again after GRIM had asked. Expected: GRIM never writes over the last two, says so, and leaves the open presentation and its window alone.
3. **[pc_check.py](pc_check.py)**, about seven minutes, with the PC otherwise idle. Fetch this branch just before.

       TEST_FOLDER\.venv\Scripts\python.exe orchestration\reviews\PC_after_reset\pc_check.py TEST_FOLDER

   New in it is the **Full Wave** tab: its lines tell how long the example rocket takes and how much memory, against what the tab says before. It opens GRIM's windows by itself with files and settings of its own, doesn't use the mouse pointer or PowerPoint, and removes its temporary folder. Expected last line: `ALL IN … s: … right, 0 wrong`. Then look at the sheets `results\sheet *.jpg`: is anything cut off, overlapping, unreadable or in an odd color?
4. **The real mouse**, a few minutes:
   - Assembly, with the example vehicle: drag a part into a folder and out again, click the eyes, rest the mouse on a cell. Expected: the part goes where it is dropped, and no cell turns bright blue. The same for the tables of FREDDY's Material Explorer;
   - Plotting: Mask Cut on an ISAR image, drawn corner by corner. Expected: the cut appears as a new dataset, in a few seconds;
   - PO Solver, with the example rocket, in inches: behind its size stands "good to 7.3 GHz". Change a material, solve, zoom into the plot during the run and double-click to zoom out. Expected: a dot for each look, the zoom stays while new looks come in. Then open the **Full Wave** tab and click **Mimic PO tab setup**. Expected: the same rocket, units, materials and looks, and the tab tells the time and the memory of a run;
   - Plotting, Time Gate on the Dark theme: the preview is dark from the start;
   - Plotting, **Azimuth (Polar)** with the example rocket: note the level of a peak, turn the mouse wheel over the plot, and type another smallest level. Expected: the peak stays at its level on the rings.
5. **Excel, if it is installed:** open the CSV files in `results\tables` that the script leaves. Expected: every value in its own column, numbers as numbers, and °, ε, ± and the minus sign shown right. FREDDY's tolerance report was wrong in the check before the last one.
6. **GHOST, the new outline for fasteners**, two minutes: open [rivet.geo](rivet.geo) on the Geometry page, choose **BoR (axisymmetric, dBsm)**, **Fastener in a flat skin**, inches, 10 GHz and elevations 0, 30, 60, 90 on the Solver page, and run it. Expected: no text on the page is cut off, "Quality checks passed, mesh converged", and

   | Elevation | VV | HH |
   | --- | --- | --- |
   | 90 | -59.0 dBsm | -59.0 dBsm |
   | 60 | -59.2 dBsm | -61.9 dBsm |
   | 30 | -59.6 dBsm | -72.4 dBsm |

   Please note how long it took.

Not needed: files dragged out of an Explorer window, the light mode of Windows, and any other scale of the display.

Please leave the owner's own installation, GRIM's saved settings, open PowerPoint and Excel windows, and the settings of the display as they are, and don't change GRIM's files. If something is wrong, don't fix it: the report goes to the session that owns that part. Post the result on issue 81 in one comment.
