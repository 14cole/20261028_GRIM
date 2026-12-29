# UPD-224 and UPD-231: FREDDY's notice for old results, and three variants of Assembly's fixes

In `main` since 2026-12-29 (`ec615341`). Tested together: 120 of 120 test files on Linux (1,570 tests, 5 of them new) and 106 of 106 on Windows, with all 14 probes.
All 2,308 recorded results are the same to the last digit. Random use: 4,449 actions on Windows, 5,595 in Assembly and 3,325 in FREDDY on Linux, without an error.

## UPD-224, FREDDY: Inverse Design and Material Mix say when their results are out of date

A line at the results, `Setup changed since this run.`, appears when the setup or a material file differs from the one the search used, and only then. It is one of the [four additions the owner approved](../four_additions/README.md).

| Check | Result |
|---|---|
| [`freddy_changed.py`](../four_additions/freddy_changed.py): every setting and layer changed and taken back, files replaced on disk, projects saved and opened, changes made while GRIM was in the background | 115 right, 0 wrong (Inverse Design 67, Material Mix 43, projects 5) |
| [`coarse_clock.py`](../UPD-224/coarse_clock.py): the same tests with file times that move in steps of 15.6 ms, as on Windows | 17 tests, 0 failures. The first version missed a file rewritten within one such step; it now compares the contents |

What stays: a file that changes on disk while FREDDY stays in front is noticed when the page is drawn again. Every check reads the material files, which takes longer on a slow network drive.

## UPD-231, Assembly: three of the eight fixes cover every variant

Codex's second look found variants that UPD-229 did not cover: shallow grooves with ramps, a 3-D part whose two fields for 0 and 360 degrees differ only at its weak frequency, and a file that another program writes while a vehicle is copied.
All three are refused or kept now. The [results](../../cross_review/results/assembly_codex/README.md#after-the-fixes) stand with Codex's review: 0 of 13 variants are wrong, before 6.

Of 1,493 random pairs of body shapes with and without a groove, a real groove is now missed in 2; before, in 201 of 2,263. Folder, copy, failure and large-file checks of earlier updates: 0 wrong.
