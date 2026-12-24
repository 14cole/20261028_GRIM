# Faults found by using GRIM at random

`../../checks/random_use.py` clicks, types and drags through every tab with small files and reports each error. On Windows with real windows,
`main` 3c15c655 went through about 29,500 actions in four runs (seeds 31 to 34, run 51529523097). No crash, no freeze, and two faults:

1. **Assembly: "Choose file…" does nothing for a wing without sections.** When the last section of a wing is removed, the parts list shows
   "Choose file…" for that wing. A double click there raises `AttributeError` in `_choose_section_file`, and no dialog opens.
   `wing_without_section.py`. New with UPD-014.
   - `vehicle_ui.py:539` asks for the file of the first section, `wing_page.py:302` reads a table row that doesn't exist. "Add section"
     is what the user wants there.
2. **Plotting: a click into the plot raises an error in "I/Q difference A − B".** That view of Phase Analysis is the only one of eight. The curve
   isn't highlighted, and the console shows `'Line2D' object has no attribute '_grim_base_style'`. `click_in_analysis.py`. Older than the
   updates of 2026-12-24.
   - `iq_analysis.py:379` gives the curve a dataset key without a stored style. `_register_plot_line` stores both.

`tried_fix.diff` cures both and applies to 3c15c655.

Run a script with `run.sh CHECKOUT SCRIPT`, and set `PYTHON` to the Python that has the packages.
