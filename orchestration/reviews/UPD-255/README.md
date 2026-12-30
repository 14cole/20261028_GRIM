# UPD-255: FREDDY, damaged project files are refused, and every mixing rule is tested with unequal shares

FREDDY session, commits `a1bfc937` and `1f5cd7d6` (a test corrected for Windows). It answers F34, F36 and T11 of [Codex's second round](../../cross_review/results/codex_second_round/README.md) on FREDDY. Reviewed on 2026-12-30.

**Result: right.** A project file with a misspelled entry, or one of the wrong kind, used to open with something else in its place, without a word. Now it is refused with the name of the entry, and the open window stays as it was. A setting that is missing gets its default, so projects of earlier versions still open.

## Checked

With [`projects.py`](projects.py):

| What | `main` | UPD-255 |
| --- | --- | --- |
| 256 projects written by all 32 versions of FREDDY in this repository | 0 refused | 0 refused, all read the same |
| 60 random projects written by the version before | 0 refused | 0 refused, all read the same |
| One entry of a random project damaged: opens as something else without a word | 28 of 108 | 4 of 192, see below |
| The same: refused | 22 of 108 | 125 of 192, each with the open window exactly as before |

The rest opens with what the file says, with the default for a missing entry, or as it was saved. Where a project holds no fixed color scales, those of the session stay, as before and as intended.

The four that still open as something else: a component of a mixture is missing, a recipe has lost its units, and a curve of a fixed color scale is missing or misspelled.

All rules for mixtures are now tested with shares that aren't equal, so a rule that swaps two materials is caught.

**Tests:** FREDDY's 200 tests pass on Python 3.11 and 3.13, on Linux and Windows. On the first Windows run one new test failed, because Windows shortens the name of its temporary folder; I repeated it here with a folder behind a link, the session corrected the test, and it passed. 1,315 random actions on the FREDDY tab without an error. Complete tests on `main` with UPD-252 and 254: see [UPD-252](../UPD-252/README.md#checked).

## What stays

- A number that is valid but wrong can't be noticed.
- A recipe without its units opens with 0 to 100% for each material, and a renamed curve in a fixed color scale is kept without a word.
- A project from before 2026-10-29 could be refused if it holds settings that no later version knows. There is none in this repository to try.

## Start

    OPENBLAS_NUM_THREADS=1 python -W ignore projects.py FOLDER_WITH_FREDDY write OUT 1 200
    OPENBLAS_NUM_THREADS=1 python -W ignore projects.py FOLDER_WITH_FREDDY read OUT read.json one
    OPENBLAS_NUM_THREADS=1 python -W ignore projects.py FOLDER_WITH_FREDDY damaged 2 100
