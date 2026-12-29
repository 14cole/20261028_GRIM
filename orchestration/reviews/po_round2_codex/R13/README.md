# PO SOLVER CROSS REVIEW 2 (Codex): R13

**Verdict.** The first transfer preserved all ten displayed curves, but Plotting could show a previous file version and Assembly could erase four edits on a repeat handoff.

## What was tested

Codex ran the Qt window at `c7edff98ee165cc1e925faa015015b7656e497e1` twice with fresh settings. The first pass opened six files named `sample.grim` in folders A through F. The control used `A.grim` through `F.grim` in those folders. Each had a separate 12-triangle box and a synthetic grid with 360 azimuths, four elevations, 50 frequency entries and two channels. The files contain arbitrary number sequences to identify each curve. They have no physical interpretation.

This is an automated window test on Linux with Python 3.12.14 and PySide6 6.11.1 offscreen. It calls the open-result handler, changes controls, clicks the transfer buttons and answers the real confirmation dialogs. It skips the file chooser. It does not cover manual use on Windows, solver runs, build output, timing or numerical accuracy. No application files changed.

## File identity and lost edits

| Step | Observation in both passes | Why it matters |
| --- | --- | --- |
| Reopen a replaced file in PO Solver and click **Show in Plotting** | A normal rewrite displayed the new curve. When the replacement preserved byte count and modification time, PO Solver showed version 8 and Plotting still showed version 7. | **Stale data.** An explicit reopen did not invalidate Plotting's cached version. [The handoff](../../../../GRIM_Backend/po/to_plotting.py#L27-L53) compares file size and modification time. |
| Send F to Assembly, enter a turn of 12 and 1 in each of the three study fields, return to PO Solver and send unchanged F again | All four entries remained until the second handoff, then became blank. No question appeared. | **Lost edits.** The [replacement check](../../../../GRIM_Backend/assembly/vehicle_ui.py#L948-L992) accepts the same path without asking, then clears all four fields. |
| Change E's box file on disk, leave the result alone and accept replacement of F by E | Assembly selected E's changed mesh. Its SHA-256 differed from the one in E's result. The only question concerned replacing the body. The status announced success. | **Unverified pairing.** [The path lookup](../../../../GRIM_Backend/po/workspace.py#L1333-L1362) reports a mismatch internally, but the handoff discards that information. This observation ends at the pickers. Later build checks were not tested. |

## What a user could mix up

- Opening A through F left A's mesh in the input form while F was marked. The initial Assembly transfer correctly selected F's result and F's mesh. The form and selection have independent state.
- The [documented five-run limit](../../../../GRIM_Backend/docs/PO_SOLVER.md#L47-L51) left B through F checked. A remained in the list and on disk. Comparing all six through that button takes another selection.
- With identical filenames the five PO legend entries all read `sample`. Plotting repeated each channel label five times. Assembly asked “The body of this vehicle is sample.grim. Use sample.grim instead? The other parts stay.” Different names distinguished F from E. Declining kept F in both tests.
- Repeating the Plotting transfer with untouched files left the table at five rows. A normal rewrite of F added a sixth row with the same name as its older version.
- After switching the Assembly body from F to E, the automatically proposed output remained in folder F. With unique names it still read `F/F_vehicle.grim`. [The form](../../../../GRIM_Backend/assembly/panel.py#L1616-L1620) proposes an output only for an empty field. No build or overwrite was attempted.

## Checks and possible changes

For the initial azimuth cut at the 3 GHz and 1° entries, all 360 x values matched exactly and all displayed y values matched to 1e-9 absolute tolerance for each of ten VV and HH curves in each pass. The six original response files retained their hashes through the initial transfers and declined replacement. The deliberate file replacements followed those checks.

Possible changes to test separately include invalidating the cached row on explicit reopen, retaining edits on an unchanged handoff and requiring an explicit mesh choice after a mismatch. Qualifying duplicate labels with parent folders and refreshing an untouched default output would help distinguish runs. No change was implemented or timed.

## Repeat

From the review branch with the repository requirements installed, run

`python orchestration/reviews/po_round2_codex/R13/window_check.py`

[Script](window_check.py) · [Recorded observations](observed.json)

The script uses temporary data. The preserved-timestamp test checks size and modification time before transfer. The two environment arrays list OS, Python, PySide6, NumPy, Matplotlib and the Qt platform in that order. Plot layout may vary with installed fonts.
