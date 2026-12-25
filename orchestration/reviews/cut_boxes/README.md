# PO Solver tab: the boxes above the plot are cut

Found on the owner's Windows PC at 100, 125 and 150 percent (comment 8076038364 on issue 81): start GRIM, **Open result…** without a solve before, and the box above the plot shows "VV and H" in place of "VV and HH".

`look.py` measures every box against its text. On `main` 0647eefb, 1550 x 900:

| Box | Text | Needs | Has |
|---|---|---|---|
| Polarization | VV and HH | 62 px | 51 px |
| Frequency | 0.10125 GHz | 69 px | 51 px |
| Frequency | 0.20625 GHz | 75 px | 51 px |

So long frequencies are cut too, not only the polarization. Cause: Qt sets the width of such a box when it is first shown, and until a run is there the boxes are empty.

**Remedy, tried** (`tried.diff`, three lines in `GRIM_Backend/po/plot.py`): all five boxes follow their contents, and keep that width in a small window. Without the second line they are whole in a normal window, but still cut in the smallest one. With both lines every text is whole at every width from the least one to 1550 px. The least width of the window grows from 971 to 996 px, or 1023 px with long frequencies.

The same patch raises the limit of `until` in `tools/GHOST/tests/test_po_solver.py` from 30 to 120 seconds. On a busy computer three tests of that file run past 30 seconds although nothing is wrong: `test_a_number_of_bounces_can_be_chosen`, `test_shows_the_rays_from_bounce_to_bounce` and `test_counts_azimuth_in_the_axes_of_the_mesh`. Beside five busy programs all of them pass with 120 seconds. A test that is right ends as early as before.

    ../UPD-024_to_028/run.sh CHECKOUT ../cut_boxes/look.py
