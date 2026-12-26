# UPD-095 and 096: no hint beside "+ Add part", and one "Choose…" button for a response file

Commits `aba17a67` and `793f7352` of the Assembly session, on top of UPD-093.

**State: both are right.** They sit on top of UPD-093 and go into `main` together with it.

The Assembly tab had two buttons beside each response file, one for the disk and one for loaded datasets. Now one button lists the loaded datasets, with "Browse…" at the end. With nothing loaded, a click opens the file dialog at once.

| Check | Result |
|---|---|
| `choose.py`: the buttons in GRIM's real window, pressed with the mouse, for the body, the page of a point, the page of a line and the table of all responses | Right: each line chooses its file, "Browse…" takes one from the disk, a canceled dialog changes nothing |
| Datasets that can't be used: a copy that isn't saved, a file that is no `.grim`, a file that was moved away | Gray, at the end of the list, with the reason |
| Renamed, saved, removed, or loaded while the list is open | The list follows |
| Names with quotation marks and "&", two files of the same name | Shown as they are. Two files of the same name look the same in the list; with the mouse on one, the status bar shows its folder, in all five places |
| 60 more datasets, the smallest window, datasets that were loaded before the tab was opened | Right |
| The same on Windows at 100, 125 and 150 percent, twice each (without the check of the status bar) | 252 of 252 checks right |
| Pictures of all tabs in all four themes, `main` against all six updates (`../white_edges/same_look.py`) | Only GHOST and Assembly look different, where the updates change them |
| The Assembly probe, which presses the new button too | All 40 recorded results are identical |
