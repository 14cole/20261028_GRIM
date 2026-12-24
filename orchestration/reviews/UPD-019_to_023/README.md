# Review of UPD-019 to UPD-023

| | What | Result |
|---|---|---|
| UPD-019 | Plotting: crops with a step on long sweeps, the Undo Delete line under Mask Cut and Measure | Merged as 60c0b5c4 |
| UPD-020 | PPT: a template that is open in PowerPoint keeps its unsaved changes ([the fault](../open_template/README.md)) | Merged as 681726ec |
| UPD-021 | PPT: a direction stored at both 0 and 360 counts as in Plotting | Merged as 42b15fc4 |
| UPD-022 | PPT: titles that fit, a preview in the slide's shape, a clear message when the report can't be replaced | Merged as c51743e3 |
| UPD-023 | Plotting: corrections to UPD-019: crops with a step on very fine sweeps, Undo Delete offered only while it works | Merged as 6688a6c8 |

## What was checked

- **UPD-019.** 12,000 random crops on both versions (`crops.py`, `crops_judge.py`). The 7,776 with a step that can be judged follow a plain rule: nothing
  outside the bounds, and every pass keeps the same directions. Crops without a step and on shorter sweeps are the same as before. On a sweep of exactly one turn a
  stepped crop that starts on the look stored twice now returns it once, 9 of 1,637 cases.
- **UPD-020.** Real PowerPoint 16 on the owner's Windows PC: 12 of 12 cases keep the user's template and its changes, `main` lost them in 12 of 12. All 60
  pictures of a 15-slide report are identical to before.
- **UPD-021.** 1,800 random reports with one or two datasets (`ppt_cases.py`, `ppt_judge.py`): degrees and radians, any storage order, missing and zero values, one turn, less and more. The rule
  in the judge is written from the README, without GRIM's functions. 882,434 values compared, none wrong. On `main` 83,181 of 423,275 differ from the rule.
  `ppt_versus.py` shows what moves: only full circles, sweeps longer than one turn, and sectors of data in radians. Azimuth cuts and files of less than one turn in degrees are identical.
  With four files of 7,201 azimuths and 161 frequencies the statistics take less than half the time as before, with 37 MB more at most.
- **UPD-022.** Looked at in the running tab at two window sizes, with a 130-character title and polar plots. 80 exported pictures compared with `main`: 54 are identical to
  the byte, and in the other 26 the title was too wide for its picture before. Real PowerPoint 16: every title stays clear of legend and plots, the preview shows the same size and
  line breaks, and all 29 checks with reports that are open, locked or read-only pass ([report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8024894655)).
- **UPD-023.** 9,000 random crops on both versions: no difference, and all 5,778 that can be judged follow the rule.
- All of them: tests and area checks on Windows and Linux. UPD-019 to 022 also had an independent second review, which found nothing that should stop them.

## For a later update (done in UPD-024)

- PPT: in a template with its own title placeholder a title of 155 characters starts above the page and runs under the legend, and the preview doesn't show it.
- PPT: right after PowerPoint's window is closed, an export over the same report is refused for about half a second. A short wait would hide that.
- PPT: clean-up of the template copy must never raise. `Path.exists()` can raise in Python 3.11 when a network folder drops at that moment, and the finished report would then be discarded
  (report.py, end of `_template_copy`). `os.path.exists` doesn't raise.
- PPT: when the disk is full, the message names the template, not the folder that is full.
- PPT: a new file that a virus scanner still holds leads to the message that the report is open in PowerPoint (report.py, `os.replace`). Asking again with `r+b` would tell the two apart.
- PPT: in a preview area much wider than 16:9 a long error message runs over the edge of the white page (`show_feedback`). It stays readable.

Run a script with `run.sh CHECKOUT SCRIPT ...` and absolute paths, and set `PYTHON` to the Python that has the packages. The judges need only Python and NumPy.
