# Review of UPD-039, 040, 041 and 044 (Plotting)

They solve the [three older faults](../plotting_three_points/README.md) in Plotting, and one more of the same kind in the SENTRi import. The owner agreed to all four.

| | What | Result |
|---|---|---|
| UPD-039 | Datasets: files that store V in opposite directions | The usual cases are right now. After a Join, a Merge, a ratio or Range Cal the next step can give wrong VH/HV: to be corrected first |
| UPD-040 | Plot slider: no step is lost | Good |
| UPD-041 | ISAR and Composite show and state what the samples support | Good, two small points |
| UPD-044 | SENTRi import records the direction of V | Good. It needs UPD-039 |

All four stand on one branch, so they are merged together once UPD-039 is corrected.

## What holds

- The four checks of the older faults pass on Linux and Windows (`shown_extent.py`, `opposite_v.py`, `slider_click.py`).
- Coherent +, −, ÷, Merge and Join of a conic and a solver file give the right VH/HV, also with raw I/Q, with power and phase, with a missing phase, and with results kept on disk. The inputs stay as they are.
- The slider keeps its steps through repaints, a change of dataset or plot type, and Play.
- The shown ISAR area agrees with the stated limits for two to four azimuths or frequencies, uneven steps, gaps, sweeps across 0/360°, flips, all units, Composite, an entered scene, and two selected files.
- Of 2,329 recorded results of `main` only the stated ISAR limits and one slide picture's size changed, as announced.

## 1. UPD-039: results with a wrong label make the next step wrong

The update trusts the direction of V that a dataset declares. Some results of GRIM declare the wrong one. On `main` that did no harm in the next step, because nothing used it. Now the sign is changed where it must not be.

`cross_pol_chains.py` takes the same field as a conic file and as a solver file and subtracts a file that must equal the result. Right is 0, the field is about 4:

| First step | `main`: minus the conic file, minus the solver file | With the update | With the remedy |
|---|---|---|---|
| Join: conic VV/HH with the solver's VH/HV | 8.1, 0 | **8.1, 8.1** | 0, 0 |
| Merge: conic VV/HH with a solver file of all four | 8.1, 0 | **8.1, 8.1** | 0, 0 |
| Join or Merge: solver VV/HH with the conic VH/HV | 0, 8.1 | 0, 8.1 | 0, 0 |
| Coherent ÷ of two conic files, minus the same ratio of two solver files | 0 | **26** | 0 |
| Range Cal of conic files with a solver's exact plate | 7.1, 0 | **7.1, 7.1** | 0, 0 |

In the bold cases both answers are wrong, and the status line says "the sign of its VH/HV was changed".

**Causes**

- Join and Merge change nothing unless two inputs have cross-pol. That is right where samples are added. But they put the channels of all inputs side by side, and the result takes the first file's basis, so one input with cross-pol is enough.
- A ratio has no V direction, because it cancels out. It still declares one.
- Range Cal multiplies three files and never compares their directions.

**Tried remedy** (`tried_fixes.diff`, applies to `45c99c90`): Join and Merge match the directions even if only one input has cross-pol. Ratios, and data without phase, count as having no direction. Range Cal matches its three inputs. This also ends the sentence about a changed sign for files without phase. All 13 cases are right.

Not in the patch: the status line of Range Cal should say so when it changed a sign, like the other actions.

## 2. Smaller points, no reason to wait

- **Memory.** Coherent + of one solver file and six conic ones holds a changed copy of all six at once: 7 files of extra memory at the peak instead of 1. The estimate before the action counts only the result.
- **Sectors with different steps.** One file with azimuth sectors in 0.1° and 0.5° steps opens both ISAR panels at the limits of the finer one, ±3.58 m, although the second supports ±0.72 m, and the status line gives only the first. The recorded script is right for each panel.
- **Older masks.** A saved mask that lies outside the shown area loads without a hint, and Fit doesn't show it.

## Run the check

```
python orchestration/reviews/UPD-039_to_044/cross_pol_chains.py CHECKOUT
```
