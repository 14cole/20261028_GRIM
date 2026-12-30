# R8 · Keep all six comparisons

**Two disjoint transfers in the unchanged window kept all six files. The second trip drew only the new group. Selecting the six rows in Plotting and clicking Azimuth (Rect) drew all 12 correct curves.**

From the review root on Linux with the GRIM dependencies run `python -B PO_REVIEW_3/R8/replay.py && python -B PO_REVIEW_3/R8/figures.py`. Codex built this external offscreen Qt replay at `c7edff98`. Three tests passed in 23.7 seconds with one solver worker and peak resident size 328.7 MiB.

## What survives the second trip

Start in PO Solver with VV and HH over azimuth. Click **Show in Plotting** for the first group. Return to PO Solver, uncheck the first group, check the second and send it the same way.

| Stock path | First trip | After the second trip | After selecting all six Plotting rows and clicking Azimuth (Rect) |
|---|---|---|---|
| 5 + 1 | 1–5, ten curves | Six loaded, only 6 selected, two curves | 12 curves |
| 3 + 3 | 1–3, six curves | Six loaded, only 4–6 selected, six curves | 12 curves |

All six source files remained byte-for-byte intact in both tests. The [handover](../../GRIM_Backend/po/to_plotting.py) selects just the files in each request. Previously loaded files remain available. This used fresh Plotting tables and compatible grids.

## Avoiding displacement in the test

The [R2 result](../R2/README.md) showed that checking file 6 in a full five-slot PO selection removes file 1. A [test-only adapter](replay.py) declined that addition before the application could evict anyone, restored the sixth checkbox and reported the rejected file, limit and retained names to the caller. Files 1–5 reached Plotting intact. Explicitly unchecking file 1 then checking file 6 sent 2–6 without a second rejection. The adapter keeps the five-slot limit and is absent from both stock tests.

[Checked, sent, loaded, selected and drawn identities](steps.json) · [Every plotted ordinate against the saved field](levels.csv)

Each [R2 box](../R2/regressions.py) has 12 triangles, a 190 × 140 mm footprint and height 60–115 mm by 11 mm. Bare metal, one bounce, 3 GHz, 13° elevation, 0° through 330° by 30°. The replay identifies actual plotted lines by matching their arrays independently of labels. File-to-plot change should be exactly zero. This checks data identity only. For box 1 at 300° VV, both values were −26.346851 dBsm, 16.384 dB below the saved VV peak. The signed change was −7.11 × 10⁻¹⁵ dB, the largest absolute difference. Over 3 dB counts by depth were 0/272 at 0–10 dB, 0/408 at 10–20 and 0/136 at 20–30 across all stages, including repeated values.

![Six-file redraw against saved levels for both polarizations](redraw.png)
