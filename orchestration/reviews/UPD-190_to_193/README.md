# UPD-190 to 193: the first corrections of the second review round

- **[UPD-190](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8176634560), FREDDY,** `cd3b67e9`: six faults ([findings](../../cross_review/results/second_round/freddy.md)). The most important: an exported coating could belong to an older stack without a word.
- **[UPD-191](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8176704123), Plotting,** `33880ded`: Join and Coherent +, −, ÷ say when only one of the files was moved with Phase Center; a percentile band drawn twice with Hold stands there once; Time Gate and Images A/B have the colors of the theme.
- **[UPD-192](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8177150340), PPT,** `a3a89518`: a slide says when its data changed after the plot was drawn; no share above 100% in Statistics; the guide names the exceedance that there is ([findings](../../cross_review/results/second_round/chain.md)).
- **[UPD-193](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8177270689), GHOST,** `728acf76`: CEM Tools refuses to join files with different origins; the title no longer lies on the legend, and the y label of the Geometry page is whole in a window 1024 px wide.

All four start from `main` `c01fce49` and merge without a conflict.

**State: all four are in `main` (`52ae152c`).**

## What was checked

| | `main` | now |
| --- | --- | --- |
| FREDDY: layer changed after a run, then **Export and attach** | the old coating, no word | asks first, **No** is preselected; the results say "Setup changed since this run." |
| FREDDY, Material Mix: best share 0.03%, limits 0 to 1% | found by 4 of 8 searches, the others stop 11 dB short | found by 8 of 8; with limits of 0 to 100% by 7 of 8, as before |
| FREDDY: [972,461 random recipes](recipes.py) with random limits | | all inside their limits, each adds to one within 1e-15 |
| Join in CEM Tools: [second half moved by 0.1 m](moved_files.py) | a file that is wrong by four times its mean level above 10 GHz | refused, names the file and its move |
| The same two files in Plotting: Join, Coherent +, −, ÷ | not a word in the window | the status line and the history say which file was moved, and by how much |
| Both halves moved alike | CEM Tools drops the phase reference | joined, the move stays noted |
| PPT, Statistics: 68 numbers of samples | up to 100.1% | none above 100% |
| GHOST, 14 frequencies or 14 incidences, window 1024 px wide | title 44 to 81 px on the legend | nothing overlaps, in Dark and Windows Classic |
| GHOST, Geometry page, 1024 px wide | y label up to 10 px outside the picture | whole; at 1200 and 1400 px it stands where it did |

- [looks.py](looks.py) draws every changed place in Dark and Windows Classic; I looked at the pictures.
- Numbers: 2,308 recorded results of `main` are identical with UPD-190 and 191. Changed texts are the ones that the updates name.
- Linux: all 112 test files and checks pass with all four.
- Windows: all 98 test files, all 14 checks and 7,956 random actions pass with UPD-190 to 192. With UPD-193 (and UPD-194) all checks, 8,814 random actions and every test file but one pass; that one tests UPD-194 only.
