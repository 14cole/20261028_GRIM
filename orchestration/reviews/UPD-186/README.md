# UPD-186: a build saves the vehicle, a short File menu, and moved files are found in one step

- **Version:** `e4756f9b`, from the Assembly session. The owner asked for it: "Proceed with all four recommendations".

**State: changes requested.** The four parts work. Six corrections are asked for, above all that a click on **File** does not wait for servers that can't be reached.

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
3. **Find files… says more than it knows.** When its 10 seconds are over before it has looked through everything, it still says "None of the missing files is in archive." For a whole drive it says "… is in ."
4. **Find files… takes another file of the same name without a word.** Opened with the same file in the old place, GRIM says "rocket.grim changed since this vehicle was saved."
5. **Work can still be lost without a word**, as in `main`, but now **Recent** promises to keep it:
   - **New** throws a vehicle away that was never saved if one of its numbers can't be read at that moment, such as only "-" as the turn of the body.
   - After **Discard** and a vehicle that can't be opened, the changed vehicle stays on the form without "(not saved)", and GRIM closes without a question.
   - A vehicle on a server that is not reachable at the moment is taken out of **Recent**.
6. **`study.json` saved beside `study.assembly.json` replaces the points of that vehicle** without a question, as both use `study.assembly.points.csv`. `main` gave each its own. It takes someone who types ".json": Windows makes `study.assembly.json` of "study". Either the points are named after the whole file name, or **Save as…** always ends a name in `.assembly.json`.

Smaller:

- In a script `vehicle.values.line_response_settings["seam"]` is missing after `add_line` (`KeyError`), unless something was chosen there. It worked in `main`, and the guide names `vehicle.values` for the other settings.
- A comment in `panel.py` says "any more" (US English: "anymore").

## Checked

**[vehicle_files.py](vehicle_files.py)** uses the tab as a person does, on a rocket with an inlet, latches and a joint, and compares with what a person expects:

- **Random use** (`random`): 930 steps in six runs (parts on and off, another result, **Build**, **Save**, **Save as…**, **New**, **Open…**, **Recent**, a dropped vehicle). After each step the title, the parts, the result, every file, every saved vehicle, the questions and the **Recent** menu are compared with a model of its own, and every result with that of a script from the same vehicle. No difference.
- **The vehicle can't be written** (`failures`): a held file at **Save**, **Save as…** and after a build, a folder that is gone, a full disk. GRIM names what is wrong, nothing is half written, and "(not saved)" stays.
- **Moved files**: a gap around the body and two files of one name (`rings`), the user's own CSV or the saved points gone (`sources`), another file of the same name (`other`), a folder without rights (`forbidden`), 60,000 files and a whole drive (`large`).
- **Drives that are not there** (`offline`), and work that must not get lost (`kept`, `drafts`, `cases`).
- **Odd names** with "&", "%", brackets, "<b>", letters of other alphabets, and 120 letters (`names`), narrow windows in the four themes (`sizes`), the menu with the mouse and the keyboard (`click`), the 3-D view (`view`), the box for bare metal (`bare`), a vehicle that the version before saved (`old`), and the command line (`script`).

**[file_windows.py](file_windows.py)** types names into the real file windows of Windows with the real keyboard, with the endings of files hidden and shown. "study", "wing" and "v1.2" become `study.assembly.json` and so on, a vehicle of the same name is replaced only after one question, **Open…** opens what was typed, and **Find files…** takes the folder. Right on Windows Server 2022 and 2025.

**[server_gone.py](server_gone.py)**: the files of the vehicle are on a server that can't be reached. Windows takes 21 s for the first question and remembers the answer for a while, so opening such a vehicle takes that long once, in `main` as well.

The scripts of earlier updates give the same as before: files that are held or solved again (UPD-170, 175, 176), names of the output (UPD-176), and the box for bare metal (UPD-169).

## Tests

| First version | Linux | Windows |
| --- | --- | --- |
| Assembly tests | right (153 in the tab; 173 of the calculation, on Python 3.13) | right |
| Checks of the Assembly tab | right; 26 recorded results are the same as in `main`, 3 texts changed as intended | right, and so are three others |
| The scripts above | right except for the corrections | the same, on Server 2022 and 2025 |
| Random use of GRIM | 2,647 actions, no error | 3,508 actions, no error |

The complete tests follow with the corrected version.
