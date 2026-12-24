# The PPT tab closes a template that is open in PowerPoint

Found by the session on the owner's Windows PC, with real PowerPoint 16 ([its report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8024021530)).
It was older than the updates of 2026-12-24. **Fixed on `main` since 681726ec (UPD-020)**, and confirmed with real PowerPoint: the template stays open with its
unsaved changes in all 12 cases ([report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8024437641)).

**What happens.** The template chosen in the PPT tab is open in PowerPoint with unsaved changes. GRIM's check button or an
export closes it without a question, and the changes are lost. The report itself is right.

**Why.** `_open_presentation` in `GRIM_Backend/reports/report.py` calls `Presentations.Open`. For a file that is open already, PowerPoint
returns the user's presentation, not a new one. GRIM adds its slides there, deletes the user's, saves it under the report's name and closes it.

**In an older version:** save and close the template in PowerPoint before a check or an export.

## What a fix must do

- Open a copy of the template, in `write` and in `preflight_template`. Real PowerPoint opens a copy as a presentation of its own.
- Keep the copy until the presentation is closed, and leave nothing behind, also after a failure.
- Give the copy a name that no open presentation has.

`tried_fix.diff` does this and applies to 3c15c655. It also cures a second, small fault in the same tab: `job_is_running` counts a job as
over before the slot has cleared it away (`../window_freeze/job_gap.py`, part "Reports"). Only code can reach that, not a person.

## How it was checked

The PowerPoint stand-in in `../../checks/probes/probe_ppt.py` now returns the open presentation for the same file, like the real program.
`python orchestration/checks/run.py CHECKOUT OUT --probes --only=ppt` has three failures on `main` and none with the fix. All other results stay
the same. The four PPT and job test files pass.
