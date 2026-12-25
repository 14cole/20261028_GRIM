# UPD-078: PO Solver tab, colors that stay and can be picked, blocks that can be hidden

Commits `659879e6`, `3b6b6227` and `f3144b00` of the Assembly session. The owner asked for the first three points on 2026-12-25.

**State: right.** The last two commits are the revision after my review.

## What changes for a user

- A material keeps its color when other lines change, and all blocks with that material have it. A click on the colored square picks another color, which is still there at the next start.
- The eye at the end of a line hides the block in the view, also with **Show bounces**. It is solved as before.
- The buttons no longer lie under the scroll bar, and a long name no longer runs out of the plot (two small points from my review of UPD-073).
- A click in the moment after a new mesh was read no longer raises `KeyError: ''`. My random use had found that on Windows, the session on its own. The lines of the materials now follow the mesh before anything is drawn, which goes further than the remedy that I had tried.

## The revision

| My point | Now |
|---|---|
| The test `test_compares_runs_in_the_plot` failed on a Windows machine without fonts, where every letter is 12 pixels wide. It would have turned "GHOST 2D Windows" red | Passes with fonts and without, on Linux and Windows |
| A forgotten coating: coat the nose of mesh A, load mesh B, change its material, load A again, start GRIM again. The list then showed metal, without a word | The coating is still there, and **Solve** says "The mesh has other blocks than before. Check the materials, then press Solve again." |
| 350 and -10 degrees are the same direction, but the fields differed in the last digits, for a ray at an edge by 7e-5 of the peak. Join in the Datasets tab then stored directions twice | Both numberings give the same bits. All solver files now join to 72 azimuths. From 0 to 360 degrees nothing changes |

Each has a test of its own.

## What was checked

| Check | Result |
|---|---|
| All three commits read, with their tests | Sound. Nothing outside the tab changes but the one line that turns 350 and -10 degrees into one look |
| `colors_and_eyes.py lot`: materials, colors, eyes, rays, units, themes, other meshes and new starts of GRIM, drawn by lot, against a small model of what a person expects. Every triangle in the view is compared | Right: 1,088 steps on Linux, 2,388 on Windows. One earlier walk on Windows said "wrong" for a click in the moment when a new line appears. That was a mistake in my model, and the corrected walk with the same seed is right |
| `solve`: three of six blocks hidden, one color picked | The file is what the solver gives without the tab |
| `broken`: colors that nobody can read, kept for the next start | The entries come back. Only a folder chosen for the results is forgotten |
| `names`: long names over the plot, in 30 widths and three themes | None runs out |
| A click on an eye with 131,072 triangles | 0.1 to 0.2 s |
| `forgotten.py`, `real_color_window.py` (the real color window, answered with OK and with Cancel) and `tab_runs.py moment` of UPD-073 | Right on Linux and Windows |
| `../UPD-079_to_081/solver_files.py`: results of the PO Solver and of GHOST 2-D, computed from 0 to 355 and from -180 to 175 degrees, joined | Right on Linux and Windows |
| All tests, together with UPD-075 to 084 | Linux 80 of 80 files, with 6 new tests. None of 2,330 recorded results changes. Windows 65 of 66 files. The last one, `test_twod_fmm`, ran out of my limit of 15 minutes beside the others, and passes alone in 6 minutes. All 14 probes and 16,300 random actions on Windows without an error |

## Offered

Three tests wait at most 30 seconds for the tab's look at a small corner: `test_a_number_of_bounces_can_be_chosen`, `test_shows_the_rays_from_bounce_to_bounce` and `test_counts_azimuth_in_the_axes_of_the_mesh`. On crowded Windows machines that was too short three times. Nothing is wrong with the tab: rays bounce between the two parts of the corner, so the looks that it tries take longer. `slow_look.py`: 7 s alone and 30 to 32 s beside 4 busy programs, where a box takes 0.4 and 4 s.

A limit of 120 seconds in `until` (one line) helps. Beside 5 busy programs all three tests fail with 30 seconds, and all three pass with 120.
