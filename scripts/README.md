# Independent PPT review

Run from a directory containing a clean source checkout named `grim`, this
`scripts` folder, and a Python 3.11+ virtual environment named `venv` with
that checkout's requirements installed. No test folders or history required.
The review branch contains only these scripts and their instructions.
Use a fresh folder for each revision. On Windows use `venv\Scripts\python`.

```sh
venv/bin/python scripts/seam.py
venv/bin/python scripts/gaps.py
```

Use the same command with each name below. Each starts a fresh process. Run
one at a time in a disposable directory. Synthetic CSVs and images under
`scripts/out` can be overwritten on another run. Set REVIEW_OUT to e.g.
`out2` for a separate run. Do not publish that directory or raw logs.
Recipes and GUI diagnostics can include local paths.

| Script | What to look for |
| --- | --- |
| levels.py | All six slots and next page, VV/HH, polar, phase API, method and wrap, sector and exceedance levels, units and missing seam |
| populations.py | Missing, zero, full-zero sectors, split CSV rejoined in another order |
| seam.py | Closed vs open endpoints with the same physical directions. Compare A alone with A+B, A+C, C+A |
| edges.py | Multiple turns, close frequencies, automatic distribution axis, Wrap advice |
| gaps.py | Numeric peak, 120 dpi preview raster and 160 dpi export. Broken vs connected vs singleton |
| overlays.py | Duplicate labels, two conventions, reordered rows, six datasets and legend modes |
| freq.py | Missing MHz cut notice, 500 Hz vs 2 kHz separation |
| state.py | Fallback and return, recipe, deck edits and frozen sections |
| canvas.py | Plotting, Waterfall, ISAR, setup, source rename and removal on the reviewed revision |
| refused.py | Refused plot of the same vs different type |
| transfer.py | Plotting selection with a hole vs a full sweep |
| office.py | Simulated Office, real files and export worker, including another writer |
| imprint.py | Simulated selected picture shapes, pairing and rollback |
| scale.py | Low levels and 219,661 CSV rows with a 61st cut |

`expect.md` records the starting predictions. The scripts add case-specific
expectations. `inputs.py` writes synthetic versioned CSV. `window.py` supplies
private INI settings and drives Qt widgets, substituting paths for file pickers
and acknowledging modal messages. Row moves invoke the insertion handler.
`probe.py` checks independent values against the plan. For raster checks
it takes coordinates from the rendered axes as a ruler, then searches the
preview and the saved image for series color near expected and offset positions.
The original preview and export renderers still run. Some images were
also inspected visually. Offscreen Linux may log Arial fallback warnings.

A printed FAIL is a mismatch with the prediction, including the failures
under review. Passing comparisons also have to reject a spoiled expectation.
Crashes, uncaught assertions or a traceback indicate an incomplete run.
Keep the terminal output. Exit status alone does not classify findings.
Office simulations never attach to PowerPoint or touch a user's files.
The simulated SaveAs sentinel is deliberately not a usable slide deck.
