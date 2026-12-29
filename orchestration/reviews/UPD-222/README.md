# UPD-222, PPT: GRIM asks before it closes with a deck that isn't exported

Commit 31def6f77f65c9b917b50869ed6969173f544aee. One of the [four additions](../four_additions/README.md) that the owner approved on 2026-12-29. Result: right, merged into `main` on 2026-12-29.

**What changes for the user:** if slides in the deck were added, removed or moved since the last export, closing GRIM shows the PPT tab and asks: **Export deck**, **Close without exporting** or **Cancel**. An export of the deck as PNG images counts, too. If the export fails or is canceled, GRIM stays open.

**Checked in GRIM's window, with its real questions answered by clicks** ([close_with_deck.py](../four_additions/close_with_deck.py)): 27 cases, all right. Among them: no deck, a deck that is exported already, slides added, removed, moved or put back after an export, a file that exists already (replaced or not), a folder or a template that can't be used, PNG images, closing during an export, Escape, figures from Plotting, a dataset that changed, and the question for unsaved datasets that follows. A stand-in writes the file, because only Windows has PowerPoint.

**Tests:** complete run on Linux together with UPD-223, 120 of 120 files, and on Windows, 106 of 106 files, the 14 probes, and 5,395 random actions without an error. 2,815 random actions on the PPT tab on Linux without an error.

**Good to know**
- Data that changed after the export doesn't count as a change of the deck. The deck's list marks such slides already.
- While the export before closing runs, the window takes no clicks.
- Not checked: a real export through PowerPoint from this question. It is on the list for the owner's Windows PC.
