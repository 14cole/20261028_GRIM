# PO Solver: the 14 findings, repeated

[Report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085932675) on `3a7772b8`. The numbers are those of the report. The whole tab is new since the orchestration began, so none of this was in `main` before. Scripts: [`po_findings.py`, `po_plotting.py`, `po_plotting2.py`, `po_exodus.py`, `po_sphere.py`, `po_sphere2.py`, `po_sphere3.py`, `po_batch.py`](../scripts).

## Wrong or lost results

**3. Show in Plotting can draw the wrong run. Confirmed, and wider than reported.**
Two runs at 3 and 4 GHz are checked and the plot is along azimuth. The tab draws the newest one. Plotting draws exactly the other one, in both orders. Its status line says "Skipped: …" and "frequency unavailable; using default".
Of eight pairs of runs, handed over in both orders, 14 of 16 cases look different in Plotting:

| Pair | In the tab | In Plotting |
|---|---|---|
| other frequencies, along azimuth | the newest run | the other run |
| coarse steps before fine ones | 12 and 36 looks | 12 and 34 |
| left half and right half of a turn | 7 and 6 looks | 7 and 1 |
| azimuths that lie between | 12 and 12 looks | 12 and 11 |
| two bands, along frequency | both | the second one is missing or cut |

Causes: `po/workspace.py:341` hands over every checked run (`runs.plotted()`), also those that the plot leaves out. And Plotting's lists hold only the samples of the active dataset.
Tried: handing over only the runs that `plot.curves()` really draws. This is right for other frequencies, for other elevations and for one common elevation. The other rows of the table stay as they are.
Expected: Plotting shows the runs that the tab shows. Where it can't show all looks of one, the tab should say so.

**8. A file that comes into being during a run is overwritten. Confirmed.**
The run asks only when it starts. A `box_po.grim` that another program saved in the meantime is replaced without a question.

**9. A "Yes" to replacing outlives Cancel. Confirmed.**
Start a run, answer "Yes", cancel it, start again with another frequency: no question, and the 5 GHz file is gone. `_may_replace` is cleared only when a run is added to the list. Expected: Cancel clears it.

**4. A result that was replaced from outside. Confirmed.**
The tab still draws 17.06 dBsm, but the file that it hands to Assembly and Plotting holds 23.09 dBsm. Assembly gets the new response with the old mesh. No message. Expected: before a run is drawn or handed over, the tab notices that its file has changed, and says so.

**5. A coating file that changes while the mesh is read. Confirmed.**
The run ends with "Done" and used the new coating, although the settings were entered with the old one. `Run.__init__` stamps the files after the mesh was read. Expected: "Failed", as the guide says for a file that changes after Solve was pressed.

**1. Triangle shells on the quad sides of an Exodus solid. Confirmed, rare.**
About half of all numberings of the nodes go wrong (62 of 124): the lid counts twice, 14 triangles and 7 m² instead of 12 and 6 m². The level at the lid is 37.0 instead of 31.0 dBsm, with a coating 34.2 instead of 26.3 dBsm. The tab does say "The mesh has holes". Quad shells are right, and those are what Cubit makes on hexes. Cause: `_side_numbers` knows a quad by its three lowest nodes. Expected: a triangle lies on a quad side when its three nodes are among the four.

**13. A mesh without area. Confirmed.**
All triangles on one line: "Done" and −∞ dBsm. Expected: the mesh is refused when it is read, as an Exodus file without area is already.

## Small

- **2. Two looks closer than 0.0003°.** Confirmed: the plot takes the first sample that is close instead of the nearest (`po/plot.py:35`). Expected: the nearest.
- **6. Show bounces.** Confirmed: a click at 450° or 370° shows 360°, and 75.04° becomes 75.0°. The entries end at 360° and have one decimal. Expected: the look that was clicked.
- **10. A list with more than 32,767 characters.** Confirmed: a run with 5,040 looks becomes 4,874 with "Use these settings", without a message. It is the default length of a Qt text field.
- **11. A range with a step below 0.0036°.** Confirmed: "Use these settings" ends in an exception and enters nothing. `show_samples` tries a full turn first, which is above 100,000 samples, before it tries the real end of the range.
- **14. A run with a single look.** Confirmed: nothing can be seen, because a marker is drawn only when all curves are short. Expected: a marker on every curve with one or two samples.
- **7. A sphere of 2,048 triangles, 1 dB off at the stated limit.** The numbers are confirmed (6.02 instead of 4.97 dBsm at 9 GHz), but this cut runs along an edge line of the mesh. Over all directions the same mesh is within 0.06 dB up to the limit, and turned at random within 0.28 dB. A globe made of rings can be off by 2.3 dB in the average of one cut near the limit, and by 0.7 dB at a tenth of it. So the limit is sound. If anything, one sentence in the guide's section about accuracy. Nothing in the tab.
- **12. A list keeps a closing 360°, a range drops it.** As described, but no fault: a list is solved as typed, and Plotting counts a double 0/360 once. Nothing to do.
