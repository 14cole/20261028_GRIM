# UPD-143: the Combine datasets window is gone from the Assembly tab

- **Version:** `e7048c1d`, from the Assembly session. The owner asked for it, and knows that GRIM can no longer open `.asy` files.

**State: right, and merged into `main` as `039d2043`.**

## What is new

- The button **Combine datasets…**, its window and its `.asy` files are gone, with the code that only they used.
- To add complete responses, use **Coherent +** and **Incoherent +** in the Plotting tab.
- Vehicles are built as before, and the 3-D view looks as before.

## Is anything lost?

I added the same files with the window and with the buttons of the Plotting tab ([same_sums.py](same_sums.py)). In 17 of 22 cases both do the same: fields, powers, fields and powers together, V stored in the other direction, and other samples after **Overlap**. The five others:

| | The window | The Plotting tab |
| --- | --- | --- |
| One file numbered 0 to 360, the other −180 to 180 (two cases) | Matched them | Press **Overlap** first, then the result is the same |
| One file with only HV, the other with only VH (two cases) | Took HV and VH as the same | Adds the channels that both files name |
| Powers on another azimuth step, the finer file first | Interpolated | **Align**, then **Incoherent +**: up to 0.4 percent of difference |

Both refuse files with opposite time conventions. One safeguard is gone: the window refused to add a vehicle to its own body, so that the body did not count twice. **Coherent +** adds them without a word, as it always did.

## Checked

In the real window on Linux, compared with `main` before ([without_window.py](without_window.py)):

| | Result |
| --- | --- |
| 69 pictures of the 3-D view: cameras, units, body views, opacity, parts hidden and shown | The same, dot for dot |
| The vehicle that is built | The same field |
| The texts of the tab | The same, apart from the button and one tooltip |
| An `.asy` file dropped on GRIM | GRIM says which files it can open |
| Closing GRIM | No question about the window's list any more |

## Tests

These figures are for UPD-143 to 147 together, on `main` 95c238c8:

- Linux: 94 of 94 files, 1,085 tests, 12 of them new. All 2,307 recorded results are the same as in `main` before. The 14 tests that are gone belong to the window.
- Windows: 80 of 80 test files and 14 of 14 probes. Random use: 7,895 actions without an error. My older scripts for the phase and polarization views: 1,764 points right, 0 wrong.
