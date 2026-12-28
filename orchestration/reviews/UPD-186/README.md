# UPD-186: a build saves the vehicle, a short File menu, and moved files are found in one step

- **Version:** `e4756f9b`, from the Assembly session. The owner asked for it: "Proceed with all four recommendations".

**State: changes requested.** The four parts work. Six corrections are asked for, most of them for drives and folders that can't be reached.

## What is new

1. **Build vehicle** also saves the vehicle (`NAME.assembly.json`) beside the result, so that every result can be opened, changed and built again.
2. **File** has **New**, **Open…**, **Recent**, **Save** and **Save as…**. Work that was left without saving is under **Recent**. "Save a variant", "Name and file changes" and "Resume a draft" are gone, and messages say "vehicle" in place of "recipe".
3. **Find files…** appears when files were moved: one folder is chosen, and GRIM takes every missing file from there by its name.
4. **Bare metal: correct slanted looks** is also in the window that adds a line, unchecked at first.

No calculation was changed.

## Corrections asked for

[trial.diff](trial.diff) is a trial of all of them. With it every check below is right, and so is `test_assembly_grim.py`. It only shows that small changes are enough; the wording and the way are up to the Assembly session.

1. **The File menu waits for servers that can't be reached**, such as with a laptop away from the office. Each click on **File** then takes about 20 s for each such server, even to press **New**: 22 s with unsaved work whose files are on one, and 66 s with recent vehicles on three (Windows Server 2022; 63 s on 2025). **Save** and **Build vehicle** wait the same way. `_list_recent` and `_remember_vehicle` compare paths with `Path.resolve()`, which asks the server, and the list of unsaved vehicles resolves every file that they name. The remembered paths can be compared as text.
2. **Find files… does nothing** when the missing files were in a folder that the user may not enter, such as a colleague's: `folder.is_dir()` raises `PermissionError` before the file window opens (Windows: `[WinError 5]`). `os.path.isdir` does not raise.
3. **`study.json` saved beside `study.assembly.json` replaces the points of that vehicle** without a question, as both use `study.assembly.points.csv`. `main` gave each its own.
4. **Find files… says more than it knows.** When its 10 seconds are over before it has looked through everything, it still says "None of the missing files is in archive." For a whole drive it says "… is in ."
5. **Find files… takes another file of the same name without a word.** Opened with the same file in the old place, GRIM says "rocket.grim changed since this vehicle was saved."
6. **Work can still be lost without a word**, as in `main`, but now **Recent** promises to keep it:
   - **New** throws a vehicle away that was never saved if one of its numbers can't be read at that moment, such as only "-" as the turn of the body.
   - After **Discard** and a vehicle that can't be opened, the changed vehicle stays on the form without "(not saved)", and GRIM closes without a question.
   - A vehicle on a server that is not reachable at the moment is taken out of **Recent**.

Smaller:

- In a script `vehicle.values.line_response_settings["seam"]` is missing after `add_line` (`KeyError`), unless something was chosen there. It worked in `main`, and the guide names `vehicle.values` for the other settings.
- A comment in `panel.py` says "any more" (US English: "anymore").

## Checked

TODO

## Tests

TODO
