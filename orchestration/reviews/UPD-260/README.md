# UPD-260: ten faults of the PPT tab

PPT session, commits `aa2c72a1` and `82f1aace`. Reviewed on 2026-12-30. The faults are from [Codex's second PPT review](../../cross_review/results/ppt_codex_2/README.md), repeated there on `main` f4198acd.

**Result: right.**

## What is new

| Finding | Now |
| --- | --- |
| P36 | A distribution curve with a fixed level range warns about samples that are cut, and counts samples |
| P38 | From the seventh dataset on, one whose usual color comes a second time gets another line pattern. Colors and patterns that you chose stay |
| P39 | A title such as "5 common samples, 4 to 5 valid" says when a frequency has fewer valid samples |
| P40 | A title that leaves its box at any edge is named |
| P35 | Next and Previous go on after a page that can't be drawn |
| P32, P33, P34 | Left-over pictures are tried again and named, a new presentation is closed if PowerPoint refuses its size, and a finished picture export stays a success |
| P41, P42 | Imprint names a placeholder that it can't read, and reads the aspect lock again before it changes it |

P31 (another program saves the same file at the same moment) stays as it is. P30 is [UPD-259](../UPD-259/README.md).

## Checked

| What | Result |
| --- | --- |
| The change, read completely | no fault found |
| Eleven of Codex's scripts, `main` against this version | all ten corrected. An export in which one step at a time fails, a call to a stand-in for PowerPoint or a file operation: something stayed behind after 15 of 133 steps before, most times without a word, and after 2 of 135 now. These two are the closing itself, and GRIM says so |
| [`counts_and_patterns.py`](counts_and_patterns.py), two seeds, against my own counts | 0 wrong of 28,167 titles of bands, 28,211 clipping counts and 28,211 sets of line patterns |
| [`many_datasets.py`](many_datasets.py): 8 and 14 datasets in the window, rectangular and polar, one color and one pattern chosen by hand | no two look alike, before 2 and 8 did. The chosen ones stay |
| Codex's own [second check](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8212935676) | all eleven of its cases corrected, P30 included |
| Complete run on Linux together with UPD-256 to 259 | all 124 test files and probes pass. Two of the new tests first failed with Ubuntu's Python 3.11.18, whose `tempfile` keeps a copy of the function that they replace. The session has corrected the tests, not the program |
| Complete run on Windows with the same updates | the same |
| [Random use](../../checks/random_use.py) of the PPT tab with the same updates, 200 s | 8,106 actions, no error |

**No change needed:** Codex notes that a pattern chosen by hand for the seventh dataset can equal the automatic one of the first. What you choose stays as chosen, and no other line changes because of it.

## To look at with a real PowerPoint

All of this ran with stand-ins for PowerPoint. The next check on the owner's PC should look at two things:

- Whether PowerPoint counts the space at the end of a wrapped title line as part of its width. Then P40 could warn about a title that is fine.
- Whether Imprint's Capture still works with an empty and a filled title placeholder selected beside a picture (P41).

## Start

`QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 python -W ignore counts_and_patterns.py CHECKOUT SEED SECONDS`.
`PYTHONPATH=CHECKOUT/GRIM_Backend/tests python -W ignore many_datasets.py CHECKOUT OUT_FOLDER [NUMBER ...]`.
