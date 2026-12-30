# UPD-248: names with dollar signs stand in every plot as they are written

Plotting session, commit `da445c89`, on top of UPD-246. Reviewed on 2026-12-30. The fault came from [Codex's second round](../../cross_review/results/codex_second_round/README.md) (PPT and Plotting).

**Result: right.** Matplotlib reads text between two dollar signs as a formula. A dataset called `cost $5 to $6_x` stood in the legend as `cost 5to6_x`, and `run $A__B$` left the plot empty. GRIM now turns formulas off for all of its plots; powers of ten on logarithmic axes are still written as such.

- [`every_tab.py`](every_tab.py): three datasets with such names and a plain one in five kinds of plots, then every tab opened and every figure drawn. In `main` the names are read as formulas and drawing fails; with the update none of about 600 texts is, and every figure can be drawn.
- [`dollar_names.py`](../../cross_review/results/codex_second_round/scripts/dollar_names.py): the names stand in the azimuth, frequency and Waterfall plots as in the table.
- Codex's script for PPT's labels: 16 of 16 names as written, before 8, with an error for two of them.
- Searched in the code: GRIM uses no formula in its own plots, and no other place turns them on again.
- The five new tests fail on `main`. Windows: see [UPD-247](../UPD-247/README.md).

FREDDY and GHOST started on their own keep Matplotlib's usual way.

## Start

    OPENBLAS_NUM_THREADS=1 python -W ignore every_tab.py CHECKOUT
