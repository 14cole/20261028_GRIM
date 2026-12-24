# Review of UPD-013 and UPD-014, Assembly

Commits 3297a45c and 4aa958a7 on `claude/youthful-gates-63eksi`. Two independent reviews of each, 2026-12-24.

**Result of the third check (fb9a7798): merged, together with Plotting.** The averages are right, and Assembly's own solution is
better than the patch in this folder. Everything passes on Windows and Linux.

## Third check

- The patch `tried_fixes_2.diff` was wrong for a vehicle built at one look, or at the nose and tail only: a compared file
  counted with its full turn, up to 18 dB off. fb9a7798 is right there. Please don't use the patch any more.
- `compared_files.py` compares 1,200 random vehicles and files with the integral of a smooth pattern over the angles that
  the vehicle covers. Vehicle and file agree with it to 0.6 dB, which is the effect of coarse steps at the ends of a
  sector. In files whose steps jump at random between almost 0 and 2.5 degrees, wide steps count as holes, which costs up
  to 0.9 dB.
- The console and the damaged body files behave as described.

For a later update, not a reason to wait: the Results table compares every azimuth of the body file with every one of the
vehicle (`response_comparison.py:655`). That takes 0.6 GB at 7,200 azimuths, 1.9 GB at 14,400 and 11 GB at 36,000, where the
window also stands still for 7 s. `np.isin(np.round(azimuths, 9), np.round(built, 9))` gives the same answer without that.

## Second check: what was still to fix (done in fb9a7798)

Both faults are in the table of averages, which `main` doesn't have. `tried_fixes_2.diff` cures them and the small points. It
applies to a01d6dbe. Both Assembly test files pass with it, and it agrees with a separate calculation on 1,400 random azimuth
lists.

1. **A compared file with its own azimuths gets a wrong average, up to 4 dB.** The vehicle is built every 5 degrees. The
   same pattern stored every 0.5 degrees near the nose shows −1.28 dBsm instead of 2.70. 4aa958a7 was right here.
   `results_averages.py`, part A.
   - `_within` picks the shared azimuths, but `_angle_weights` still works with the whole file.
   - Tried: count every look that the built sweep covers (`_covered_by_sweep`), and weigh only those.
2. **A look stored at -180 and at 180 beside a hole counts for nothing.** With a nose sector plus the tail look, "All
   angles" shows 0.0 dBsm instead of 6.8. The Tail range stops with `ZeroDivisionError`, and the table keeps the numbers of
   the range before. Part B.
   - Tried: work out the weights without the repeat, then share the first weight between the two.

Small, also in the patch:

- Two looks close together between two gaps, such as 10, 11, 60, 61, get unequal weights.
- A left-out placement whose name the Windows console can't show ends the command line with exit code 1, although the file
  is saved.
- Damaged body files can raise `EOFError`, `MemoryError`, `NotImplementedError` or `zlib.error` out of the check before
  Build. The last two do so on `main` too.

Not asked for: a flat wing seen exactly along its span has no single answer in this model. The looks beside it read −74 dBsm
in an azimuth cut and −17 dBsm in an elevation cut, and that one look follows the elevation cut. On `main` too. In an azimuth
cut it shows as a spike of one look at 90 and 270 degrees, which may be worth a line in the help text.

The freeze fix a01d6dbe is right. It also closes a gap that the review had missed: a job started at the wrong moment lost its
worker while it ran.

## Confirmed in the second check

- Shadowing: 410 random lines on meshes, 60 looks each, against a separate ray tracer. Largest deviation 0.07 dB.
- Wings: 110 random wings and 15,530 looks against the exact cylinder series, nose-on and tail-on included. Largest deviation
  0.0084% of the peak.
- Corners: "about 3 dB" is true for 106 random corners inside the limits. The warning is right in 3,000 of 3,000 cases.
- Bodies with only VV and HH take a wing, and the vehicle equals body plus wing to 2e-16. Points and lines are still refused.
- In the real window: 25 steps of building, reopening, cancelling and overwriting. Table, 3-D view and file always matched.
- The command line names left-out placements in its text and in the JSON.

# First check

The saved fields are right nearly everywhere, and `main` is wrong in most of the
cases that changed. What has to be fixed first is one line in the shadowing, and the Results page, which can show wrong
averages without a warning. Points 1, 6, 7 and 10 come with a fix that was already tried: `tried_fixes.diff` applies to
4aa958a7 (`git apply`), and both Assembly test files and the Assembly area check pass with it.

Run a script with `run.sh CHECKOUT SCRIPT`, for example `run.sh ../../.. results_page.py`. Set `PYTHON` to the Python that
has the packages. Each takes a few seconds and prints the right value beside the shown one.

## UPD-013, fix before the merge

1. **Seams on finely meshed curved bodies still lose part of their field.** A ring seam on a closed 1.2 m cylinder at
   10 GHz loses 0.14 dB with 12 mm facets, 0.28 dB with 6 mm, 0.79 dB with 3 mm and 1.73 dB with 1.5 mm. A convex body
   can't hide it, so 0 dB is right. `main` loses about 6 dB. `curved_seam.py`.
   - Cause: `skin_height_along_pieces`, `line_visibility.py:62`, takes the height at a facet edge as the highest skin.
     Where the skin falls on both sides of the edge, the highest point is at an end of the piece.
   - Tried: one line, 0.00 dB at every mesh size.
2. **A placement that the recipe leaves out comes back when it is renamed in the CSV, and the command line doesn't say
   so.** The tab says "Removed 1 stale point exclusion(s)". The command line builds it with exit code 0.
   `excluded_placement.py`.
   - `headless.py:83` reads the CSV again but never reports `model.membership_advisories`.
3. **The note about a body with two opposite V/H bases is only written into the output file.** Neither the tab nor the
   command line shows it, and every vehicle that `main` built on a conic body has both tags. `reopened_vehicle.py`.
   - `fields.py:447`: add the text to the validation warnings as well.
4. **"Within about 2 dB" is not true for wide corner faces that are off square, and no warning appears.**
   `corner_width.py`, against an exact 2-D solution:

   | Corner | Faces | Worst error, VV / HH | Looks more than 2 dB off |
   |---|---|---|---|
   | 85° | 3 and 5 wavelengths | 1.7 / 2.0 dB | none |
   | 87° | 10 | 1.7 / 1.4 dB | none |
   | 85° | 8 | 5.5 / 5.4 dB | 49 / 61% |
   | 85° | 10 | 30 / 14 dB | 69 / 88% |
   | 95° | 10 | 11 / 16 dB | 59 / 75% |
   | 92° | 20 | 9 / 11 dB | 14 / 22% |

   - The error follows width in wavelengths × sin(2 × angle error). Warn above about 1.2, and correct the text in
     `NUMERICAL_METHODS.md:922`, `fields.py:2415` and the help texts.
5. **Please state in the submission that every body-of-revolution result now carries the tag `earth V/H`.** The tag is
   right. But the image comparison then refuses a result solved before this update against one solved after it.
   `old_and_new_bor_image.py`. The comparison belongs to Plotting, and that session is asked to allow it.

Small: `expand_wing_sections.py:798` misses its own note when the file name holds a quote or a letter outside ASCII. The
slant advice doesn't say which polarization its number is for.

## UPD-014, fix before the merge

6. **Averages, medians and "If removed" are wrong when the stored azimuths have a hole.** Built from 0 to 60 and 300 to
   355 degrees, Results shows an average of 1.3 and a median of 0.2 dBsm. The mean and median of the 25 equally spaced
   looks are 3.8 and 2.3. Removing a part shows +0.1 dB instead of −0.1 dB. `results_page.py`, part A.
   - `_angle_weights`, `response_comparison.py:176`, gives the two looks at the edge half of the empty 240 degrees each.
     Tried: a gap much wider than both its neighbours counts as a hole.
7. **With "All angles", the Body row covers the whole body file, not the built range.** Built from 0 to 90 degrees, the
   body shows its peak at 145 degrees, average 3.4, median 2.2 dBsm. Right: 90 degrees, 2.2, 2.1. `results_page.py`,
   part B.
   - `_within`, `response_comparison.py:598`. Tried: every row uses the azimuths of the built vehicle.
8. **After opening another vehicle, the message says "Done. Saved" with the name of the previous one.** Part C.
   - Reset `_saved_output` when a recipe is opened. The Results page should be emptied there too, as `main` also doesn't.
9. **A body that holds only VV and HH can't receive a wing any more.** `main`'s wing tool did this. The tab says "Ready to
   build" and then refuses. `body_without_cross_pol.py`.
   - Accept it when wings are the only added parts. If that is too much for now, say it before Build is pressed and name
     GHOST Line Expansion, which still does it.
10. **Exactly nose-on and tail-on, an upright fin gets VV and HH swapped.** A wing with 30° dihedral gets wrong levels and
    no cross-polarization. **Already on `main`**, but wings now become a normal part of a vehicle. `nose_on_wing.py`,
    against the exact cylinder series.
    - `_station_field`, `expand_wing_sections.py:613`, tips the look by a millionth to define V and H, and never turns the
      field back. Tried: exact in every case.
11. **Three of the new tests fail on Windows,** because Windows shortens the temporary folder's name. Resolve the folder
    in `PanelGuidance.test_guides_from_an_empty_tab_to_a_saved_vehicle`,
    `PanelGuidance.test_names_fill_in_only_blank_responses_with_one_match` and
    `WingRecipes.test_recipe_builds_body_features_and_wings_together`. The program itself is right.

Small, optional: pressing Build again without a change fails once with "output was created after Assembly validation"
(also on `main`). In a 1280 × 680 window the settings of a part get 68 pixels after a build. 4,000 placement names that
collide take 3.3 s, because `vehicle_builder.py:153` rebuilds the set of names for each row.

## Confirmed by independent calculation

- UPD-013: the sign of VH and HV on conic and Assembly bodies, corner level and phase for square corners, the slant
  correction, feature positions with any nose azimuth, matching of azimuths numbered differently, the wider
  body-of-revolution azimuth rule, and the ray tracer (184,000 rays against brute force).
- UPD-014: body plus parts equals the vehicle, wings with and without a body, the automatic angle step, shadowing of wings,
  recipes of versions 5 to 8.
- The owner agreed to both open questions: the separate wing tool goes, and the wider azimuth rule stays.

## Please add to the submission text

- Corner estimates now have a physical phase, reach 180 degrees instead of 45 from the bisector, and add a saved
  `internal_phase_deg` to that phase. A saved script with a tuned value changes its meaning.
- Lines on flat skin with rounded coordinates were hidden by up to 6 dB on `main`, and are right now.
- Wing shadowing no longer has a switch of its own, and the section angle step can't be typed in the tab any more.

## Not checked by anybody

A real display, real CAD meshes, measured data, and a cluster run.
