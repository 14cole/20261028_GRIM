# Review of UPD-009 to UPD-012, Plotting

Four commits in a row on `claude/great-wozniak-0th2pz`. Two independent reviews of each, 2026-12-24. All tests and area
checks pass on Windows and Linux.

| Update | Commit | Result |
|---|---|---|
| UPD-009 Auto Plot, slider, vehicle frame, RF Compare | f17b069c | **Changes requested**, points 1 to 3 |
| UPD-010 Backprojection, seam, accuracy | 2f07c3aa | **Changes requested**, points 4 to 9. ISAR and range are right |
| UPD-011 Measure mean, zero power | 857c83a0 | Merge after UPD-010, whose helper it uses |
| UPD-012 Overlapping looks | c303cb32 | **Changes requested**, point 10. Levels, seam and flashes are right |

Run a script with `run.sh CHECKOUT SCRIPT`, for example `run.sh ../../.. long_sweep.py`. Set `PYTHON` to the Python that
has the packages. Each takes seconds and prints the right answer beside the shown one.

## First, as a separate small submission: a crash that is already on `main`

**On Windows the program can crash after Undo Delete.** Delete a dataset, undo it and delete it again: a later import, or
anything else that creates Qt objects, then ends with 0xC0000005. On Windows all 12 test processes that did this crashed
within 30 rounds, and all 4 that only deleted ran for more than 500. `undo_delete.py` (on Windows, or on Linux with Python
3.12) or `../../checks/probes/probe_imports.py`, which stays red on `main` until this is fixed.

- Cause: `_delete_selected_datasets`, `dataset_actions.py:3353`, keeps `item.clone()` of every table item. PySide6 doesn't
  notice when Qt deletes such a copy, and mixes it up with the next object at the same address.
- Tried: keep the row's own items instead, `items.append(self.table.takeItem(row, column))`. 90,000 rounds of the bare
  steps and 60 in the application ran without a fault. It is the only `clone()` in the code.
- Please submit it alone, from the current `main`, so that it can go in at once.

## UPD-009, fix before the merge

1. **With Auto Plot on, a click on empty space in the dataset table erases outlines, measurements and markers.** So does
   deleting the selected dataset. They don't come back, and `main` keeps them. `overlays_lost.py`.
   - `_do_autoplot`, `plotting/actions.py:395`, calls the full Clear for an empty selection. Keep the overlay paths and the
     markers there.
2. **Data moved with Phase Center loses its body frame in the next step.** After a crop, wrap, regrid, join or CSV round
   trip the image is mirrored again: a point at body (0.300, 0.120) is drawn at (−0.123, −0.301). `moved_frame.py`.
   - The frame depends on `phase_center_translation_json`, which derived datasets drop. Carry it along when all inputs
     agree, and give the CSV a column for it.
3. The README (lines 653 to 655) should say that the −90° rotation of an overlay holds for a nose at azimuth 0. Please also
   state that phase match changes for any constant offset: 60° gives 50 instead of 75, 90° gives 0 instead of 50.

## UPD-010, fix before the merge

4. **On an azimuth axis longer than one turn, every look after the first turn is dropped** from mean, median, percentile,
   min, max, Sector Stats, CDF and Measure, without a message. 0 to 370 degrees with +10 dBsm at 365 gives a maximum of −20.
   `main` and NumPy give +10. `long_sweep.py`.
   - `_pairs`, `periodic_azimuth.py:72`: count a direction once only when the axis spans no more than one turn.
5. **On such an axis, bounds through the seam select only half the sector.** −10 to 10 on −1 to 361 uses 12 of the 21
   directions. The mean becomes −10.34 instead of −3.34 dBsm, and RF Compare uses half of them or none. `long_sweep.py`.
   - `in_interval`, line 59: keep the rule for stored coordinates for the crop only.
6. **An older recipe or script with crop bounds 90 to −90 now keeps the opposite half, and nothing says so.** 181 looks
   with a mean of 10.00 dBsm become 182 looks with −9.55. `reversed_crop.py`. The new meaning is good. Please show the
   sector and the number of looks in the status line, the history and the recipe result, and warn in `crop_dataset`.
7. When 0 and 360 are both stored and differ, the later one is left out of max and min too: −20 and +3 give a maximum of
   −20. Keep both for max and min, and say when they differ.
8. Small: a closing look stored in rounded radians isn't recognised; the 1e-6 axis tolerance would do. dB ratios above
   385 dB become missing with single-precision data. Two statements are too strong: backprojection agrees to 3 parts in ten
   million (`README.md:718`), and coherent divide and subtract calculate in single precision (`complex_storage.md`).
9. **For Assembly's UPD-013:** body-of-revolution results will carry the tag `earth V/H`, and the image comparison then
   refuses an old result against a new one (`../UPD-013_014/old_and_new_bor_image.py`). In `isar/comparison.py:56`, please
   treat a missing polarization basis as unspecified, with a note instead of a refusal.

## UPD-012, fix before the merge

10. **A composite across azimuths stored without data draws every point as a streak through the whole image, at full
    level.** With a 30 degree gap a single point reads 0.0 to −1.9 dB everywhere along the streak instead of below −48 dB.
    `main` refuses most of these images. With Auto, some gap positions still stop with "zero weighted aperture coverage".
    `composite_gap.py`. In the tab this needs a gap that exists only in the chosen band, for example after a join.
    - Looks at the edge of the gap keep a few rows and are scaled by their own tiny weight (`isar_mode.py:2068`). Leave out
      azimuths without any sample in the chosen band before the looks are formed. By hand that gives −50.6 dB, as without
      a gap, and it cures the 8 degree gaps that `main` also draws wrongly.

## Please add to the submission text

- UPD-010: Mask Cut images saved by `main` read 25 to 30 dB too low and open without a note, so they need to be cut again.
  Accurate and Fast can swap for scenes with large azimuth steps. The plan report loses `fast_interpolation_phase_step_rad`
  and `fast_linear_midpoint_loss_db`. RF Compare reports the peak shift the shortest way round.
- UPD-012: the 1 dB figure for a 3 degree flash holds for Hanning. Kaiser reaches 1.4 dB, and 2.8 dB for 1.5 degrees.

## Confirmed by independent calculation

- UPD-009: body X/Y for Assembly, SENTRi and body-of-revolution files, slider labels and export, RF Compare. Images of data
  without a declared frame are bit for bit those of `main`.
- UPD-010: backprojection against a direct sum of every sample (1.8e-7 of the peak), Fast against the same sum, Mask Cut
  levels, sectors through the seam, statistics on axes up to one turn, Delta Map, single-precision storage.
- UPD-012: a point of known level reads it with every window and method, and the box's nose, tail and sides are right.

## Already on `main`, for a later update

- Accurate PFA shows more cross-range than the data support: a point reads −2 dB at 4 m, −10 at 4.5 m and −27 at 5 m.
- GHOST 2-D data has opposite range directions in Azimuth vs. Downrange and in ISAR (`az_vs_range_mode.py:387`).
- Delta Map right after Waterfall, Range/Frequency, Azimuth/Downrange or Compare fails with "Colorbar layout of new layout
  engine not compatible with old engine". Compare right after Azimuth/Downrange squashes the difference panel.
- A click on the slider is undone when a repaint comes within 40 ms.
- A coherent sum of data with opposite V directions gives no message.

## Not checked by anybody

Real measurement files and a real display.
