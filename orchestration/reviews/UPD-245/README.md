# UPD-245, PPT: five faults of the second review (P23 to P27)

26515f59, on `main` 030e6faf. The findings stand on [the page about Codex's second round](../../cross_review/results/codex_second_round/README.md).

**1. Closing with a deck.** [`closing_cases.py`](closing_cases.py) closes GRIM in 40 ways with a stand-in for PowerPoint: the 27 of [the first check](../four_additions/README.md) and 13 new ones.

| | `main` | UPD-245 |
| --- | --- | --- |
| The deck's only file was replaced by single plots | closes without a question, the deck is lost | asks |
| PowerPoint doesn't answer after "Export deck" | no way out but to end GRIM | "Keep GRIM open", also with Escape, X or by closing again; the export still counts once it ends |
| The export fails at once or late | the deck stays | the deck stays |
| The deck stands in two files, or in a file and a PNG folder, and one of them is replaced | closes | closes, the deck is still there |
| All 40 cases | the rows above are wrong | 40 right |

**2. Image Imprinter.** [`imprint_random.py`](imprint_random.py) puts formats on random selections (crops, groups, locked aspect ratio, placeholders) in a simulated PowerPoint that refuses or leaves out single reads and writes, seed 1, 3,898 cases:

| | `main` | UPD-245 |
| --- | --- | --- |
| PowerPoint didn't say what a shape is | 405 times pictures got another picture's format | refused, nothing changed |
| A size or the lock of the aspect ratio wasn't taken | 159 times reported as done | refused, all put back |
| A read or write was refused | 66 times reported as done, but wrong | all put back, or the changed pictures are named |
| Without a fault | 766 right | 766 right |
| A location or crop left out without an error | not noticed (347) | the same |

The last row is a made-up case. I know of no PowerPoint that does it.

    export PYTHON=…/python; ../../cross_review/results/second_round/scripts/run.sh CHECKOUT ../../../../reviews/UPD-245/closing_cases.py CHECKOUT OUT [CASE …]
    QT_QPA_PLATFORM=offscreen python -W ignore imprint_random.py CHECKOUT 1 4000

## Tests

- PPT's eight test files pass on Linux. All 107 test files and 14 probes pass on Windows, together with UPD-244 (run 52660874085, tree b7a376dd).
- Random use: PPT tab 24,454 actions on Linux, whole GRIM 4,520 on Windows, no error.
- Not checked: real PowerPoint. It is on the list for the owner's PC.
