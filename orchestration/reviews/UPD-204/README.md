# UPD-204, GHOST: CEM Tools, Rename: a target that is open in another program costs no file

Commit 7f5ce4c9b8fb930bc68697d6e44bbe5150b72ca4, reviewed on `main` f52955c4 (tree 88480c03e95aeb3c26080d2f68db55369f0c2c6f).

**What it corrects:** renaming as copies in the same folder with Overwrite, or in place, lost a file when a later target of a chain (a to aa, aa to aaaa) was open in another program ([finding](../../cross_review/results/third_round/ghost.md)).

**How:** in a chain the last file goes first, so a file is replaced only after its own copy or new name is in place. In place there are no temporary names any more.

| Check | `main` | with UPD-204 |
| --- | --- | --- |
| Random renames with every file of the folder locked in turn, 106,500 cases ([script](../../cross_review/results/third_round/scripts/ghost_rename_every.py)) | files lost in 115 of about 15,000 cases, a temporary name left in some | nothing lost, no temporary name left |
| The same without a lock, 24,408 cases | right | right |
| Random renames against a simple model of the result ([script](../../cross_review/results/second_round/scripts/ghost_rename.py)), 57,362 cases | right | right, the same refusals |
| Input and output the same folder in different spellings (`..`, a link, a relative path) | | nothing lost |
| GHOST's tests of kept files, Python 3.11 and 3.13; the tab in GRIM | pass | pass, with three new tests |

Read as well: names that differ only in upper and lower case on Windows (a chain can't become a circle), and the way back after an error in place.

**Result:** right. [Windows run 52504249740](https://github.com/14cole/20261028_GRIM/actions/runs/52504249740): 103 of 103 test files, 14 of 14 probes, 3,947 random actions (seed 6701) without an error. Merged into `main` as `7140d772` on 2026-12-29.
