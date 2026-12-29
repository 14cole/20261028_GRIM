# Third round, GHOST

## CEM Tools: a rename can still lose a file (new today, rare)

UPD-201 made copies of a chain such as `a` to `aa` right when nothing goes wrong. If one of the files can't be replaced, for example because it is open in another program on Windows, a file is lost: `a.grim`, `aa.grim` and `aaaa.grim`, keyword `a`, replacement `aa`, same folder, **Overwrite**, with `aaaa.grim` locked. After the error `aa.grim` holds the content of `a.grim`, and what was in `aa.grim` is gone. Script with a simulated lock: [ghost_rename_locked.py](scripts/ghost_rename_locked.py).

**Cause:** `rename_files` (`cem_tools/operations.py`) replaces the targets from the start of the chain and deletes its temporary copies after an error. From the end of the chain (`aa` to `aaaa` first), a file is replaced only after its own copy is in place, and an error loses nothing. Renaming in place leaves such a file under a temporary name `.cemtools-rename-...` in the same case; the same order cures it.

## Checked and right

Thin strips: closed shells within 0.3% of the Mie series, open strips within 5% of rectangles of TYPE 3 on every mesh (this morning up to 74% off). Joining and subtracting files with moved origins. The mark for outdated results.
