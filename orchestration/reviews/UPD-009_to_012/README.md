# Review of UPD-009 to UPD-012, Plotting

Commits f17b069c, 2f07c3aa, 857c83a0, c303cb32 and the corrections 54bb04ed, 29f28413 and 676da118 on
`claude/great-wozniak-0th2pz`. Two independent reviews of each at first, then four of the corrections, 2026-12-24.

**Result of the third check (676da118): merged.** Points 1 to 7 of the second check and the small ones are right. Point 8 is a
fault of its own on `main` and comes separately, if the owner agrees.

Run a script with `run.sh CHECKOUT SCRIPT`, for example `run.sh ../../.. long_sweep.py`. Set `PYTHON` to the Python that
has the packages. Each takes seconds and prints the right answer beside the shown one.

## Third check

- Every script in this folder prints the right values on 676da118. All tests and area checks pass on Windows and Linux, alone
  and with everything else. No test was weakened.
- Sector statistics agree with a plain loop in 10,022 random cases, except 28 on sweeps longer than one turn, where the chosen
  looks span exactly 360 degrees. There the closing look counts once, as the update says.
- 90 random composites with gaps and 120 chains of dataset operations show no new deviation. `separate_sectors.py`: a sector
  with little data forms an image of its own and doesn't touch the others.
- 3,500 random crops are right, except for the rare cases below.
- `delete_open.py`: deleting the dataset while a Mask Cut boundary or the ruler is open works as on `main`.
- Random use of all tabs in four windows, about 4,600 actions (`../../checks/random_use.py`): no error.

For a later update, small:

- A crop with a step on a sweep that is longer than one turn (`crop_in_pieces.py`). Stored in pieces and not in rising order,
  170 to 190 also returns looks at 530 to 540. Tried and right: in `_azimuth_range_indices`, `axes.py`, add only repeats that
  `in_interval` selects. With two passes through 0, the second pass can keep the odd degrees where the first keeps the even.
- With Mask Cut open, deleting the dataset hides the line "Undo Delete can restore this batch" behind the new line about the
  image that stays.
- A look stored at 0 and at 360: the PPT tab keeps the one at 360, Plotting the first. It matters only when the two differ.

## Second check: what was still to fix (done in 676da118, except point 8)

`tried_fixes_2.diff` cures all of them, together with the small points marked "in the patch". It applies to 3ad8354a. With
it, all test files and area checks of the Plotting tab pass on Linux, and the numbers below come out right. `test_undo_delete`
was left out, see the hints at the end. Use what you like of it.

Worse than on `main`:

1. **RF Compare through 0 degrees uses the closing look instead of the first one.** With 0 and 360 both stored, a sector
   from 350 to 10 takes 360. The README says the first counts, and `main` takes 0. `closing_look.py`.
   - `interval_order`, `periodic_azimuth.py:174`: the rounding of the offsets decides which copy sorts first.
2. **A sector such as −10 to 10 or 0 to 10 hides the closing look completely.** With −20 dBsm at 0 and 3.01 at 360 the maximum
   reads −20, while 350 to 10 gives 3.01. When the look at 0 is missing, the one at 360 doesn't fill in for
   it, and there is no message about two different levels. `main` gives 3.01. `closing_look.py`.
   - `in_interval`, lines 71 to 74: only a crop should leave the closing repeat out.
   - `test_periodic_azimuth.test_intervals` expects the present selection. It holds for the crop, so the patch adds
     `by_position=True` there.
3. **A short stretch between two small gaps puts a streak through the whole composite.** Without data at 100, 100.5, 102.5
   and 103 degrees, a single 0 dB point reads −0.0 dB far away from it (−20.0 on `main`, −48 without a gap). `small_gaps.py`.
   - `_azimuths_with_phase` leaves out single looks only. A short stretch gives such a coarse image that it covers the
     others. Tried: leave out stretches below 5 degrees and below half of the longest one in the same sector.
4. **With Auto Plot on, one click on empty space loses the markers on Compare, Phase Analysis and Polarization.** Deleting
   and undoing does the same. `annotations_lost.py`.
   - `_restore_plot_markers` drops every marker while the plot has no curves yet, for example while Compare waits for its
     second dataset.
5. **The same click throws away a Mask Cut boundary and the two points of the ruler.** `annotations_lost.py`.
   - `_do_autoplot`: tried to keep the image while Mask Cut or Measure is open, with a line in the status bar.

Corrected, but not in every case:

6. **After joining two bands that share their edge frequency, a gap in one of them still gives a streak at 0 dB, or the
   image is refused.** At the gap only the shared frequency holds a sample, and that counts as data. `small_gaps.py`.
   - Tried: count an azimuth as empty when it holds less than half the samples of the fullest one.
7. **Moved data loses its body frame when it is combined with a CSV copy of moved data, or with a body that declares the
   vehicle frame itself.** The point is mirrored again, (−0.12, −0.30) instead of (0.30, 0.12). `frame_of_combined.py`.
   - `_shared_phase_center_translation` treats a missing time convention as a contradiction, and a declared vehicle frame
     as none.

One more, found in Assembly's code and then here, also on `main`:

8. **A dataset job can lose its result.** Between the end of a job's thread and the call that clears it away, a new job can
   start. That call then drops the new job, whose result never arrives, and GRIM counts itself as idle. The replay of recorded
   actions checks by timer and can meet that moment, a person hardly ever. `../window_freeze/job_gap.py`.
   - `_background_job_active`, `dataset_actions.py:575`: count a job until `_on_background_thread_finished` has run. This
     also ends the "Internal C++ object (QThread) already deleted" messages of the action recorder on Windows.
   - The window then refuses to close for the few milliseconds in between, which is right.

Small, in the patch:

- After Swap Elevation/Azimuth, moved data keeps its frame, and the image calls the height "Body Y".
- The recorded total offset, which the new CSV column exports, is wrong after Flip Phase and after an angle change followed
  by a second move.
- Saved files lose texts of the image record, because `compact_metadata` skips arrays without dimensions.
- Delta Map with one or three datasets selected deletes the outlines, also on `main`.

Small, not in the patch, all for you to decide:

- dB ratios below −370 dB become inexact or −inf (`arithmetic.py:690`), and Offset dB on a ratio of 380 dB gives NaN
  (`transforms.py:463`). `main` is right in both.
- On a sweep longer than one turn: a sector of exactly one turn, such as 0 to 370 with a box from 10 to 20, leaves out a look,
  RF Compare counts each direction once, and a crop with a step through 0 degrees leaves out the second pass.
- The message about two different levels is missing when they are more than 40 dB below the strongest channel.
- Looks closer than 1.15e-4 degrees count as one.
- Saved composites don't record which azimuths were left out.
- The status text after a crop joins its messages with a comma, which reads as one sentence. " | " would do.
- Markers on the second of two datasets are lost when the two are selected again one after the other, also on `main`.
- Coherent divide drops the body frame, also on `main`.

Two hints from the merge of your small fixes (`../UPD-015_to_017/README.md`): please skip `test_undo_delete` on Linux with
Python 3.11, where PySide6 itself fails after many rounds, and connect `_on_background_thread_finished` before
`thread.deleteLater`. The second one is in the patch.

## Confirmed in the second check

- Statistics over whole axes and sectors against a separate calculation: 180 random axes, about 10,000 comparisons, largest
  deviation 1.6e-15, apart from the cases above. 3,500 random crops, right apart from steps on long sweeps.
- 1,050 random chains of up to eight operations on moved data: the frame was never lost and the point stayed in its place.
- CSV files of data that wasn't moved are byte for byte those of `main`, and `main` reads the new ones.
- dB ratios above 385 dB are exact in 102 samples.
- In 229 random cases with gaps, the composite equals that of the same data without the empty rows, to 0.009 dB at the point.
  Without a gap it is bit for bit that of the first version. One with 1440 looks takes 5.1 s and 131 MB, `main` 2.9 s and 89 MB.
- With Auto Plot off, the plots, outlines and markers behave as on `main`. 31 deletions and 23 undos left nothing behind.

# First check

| Update | Commit | Result |
|---|---|---|
| UPD-009 Auto Plot, slider, vehicle frame, RF Compare | f17b069c | **Changes requested**, points 1 to 3 |
| UPD-010 Backprojection, seam, accuracy | 2f07c3aa | **Changes requested**, points 4 to 9. ISAR and range are right |
| UPD-011 Measure mean, zero power | 857c83a0 | Merge after UPD-010, whose helper it uses |
| UPD-012 Overlapping looks | c303cb32 | **Changes requested**, point 10. Levels, seam and flashes are right |

## First, as a separate small submission: a crash that was already on `main` (fixed with UPD-015)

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
- **Azimuth vs. Downrange draws GHOST 2-D data mirrored.** A point 0.6 m nearer to the radar than the origin is drawn at +23.7 in
  for a GHOST 2-D file, and at -23.7 in for the same field from Assembly, SENTRi or an undeclared file. ISAR draws all three on the
  same side. The Time Gate has all three at -23.7 in: keeping 0.4 to 0.8 m around the place where the plot shows the GHOST point
  removes it (`range_direction.py`; `az_vs_range_mode.py`, the line with `native_ghost`). The owner agreed to turn it (2026-12-24).
- Solved by UPD-033 and 034: Delta Map right after Waterfall failed, and Compare right after Azimuth/Downrange squashed its
  difference panel.
- A click on the slider is undone when a repaint comes within 40 ms.
- A coherent sum of data with opposite V directions gives no message.

## Not checked by anybody

Real measurement files and a real display.
