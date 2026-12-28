# UPD-186: a build saves the vehicle, a short File menu, moved files are found in one step, folders for parts, and a copy with all files

- **Version:** `a246d5fa` from the Assembly session: `e4756f9b`, corrected in `330ac128` and `a246d5fa`, with folders and the copy in `a3c3073a`. The owner asked for the first part ("Proceed with all four recommendations") and for folders with sub parts that are saved and loaded together with the files.

**State: changes requested, for the second time.** The six corrections of the first round are right, and folders and the copy work well. New are one fault that matters (an old result can count as the current one) and five small ones, all of them in the new parts.

## What is new

1. **Build vehicle** also saves the vehicle (`NAME.assembly.json`) beside the result, so that every result can be opened, changed and built again.
2. **File** has **New**, **Open…**, **Recent**, **Save**, **Save as…** and **Save copy with files…**. Work that was left without saving is under **Recent**. "Save a variant", "Name and file changes" and "Resume a draft" are gone, and messages say "vehicle" in place of "recipe".
3. **Find files…** appears when files were moved: one folder is chosen, and GRIM takes every missing file from there by its name.
4. **Bare metal: correct slanted looks** is also in the window that adds a line, unchecked at first.
5. **Folders in the parts list**, also in one another: **+ Add part → Folder**, dragging, or **Move to** on a right click. A folder has the check box and the eye of all its parts, and can be closed. They are saved with the vehicle and change nothing in the result.
6. **Save copy with files…** makes a new folder with the vehicle, its result and a copy of each file it uses, sorted as in the parts list. It opens anywhere without the first files.

No calculation was changed: the 2,308 results that the checks record are the same as in `main`.

## Corrections asked for

[trial2.diff](trial2.diff) is a trial of all six (37 lines, for `a246d5fa`). With it every check below is right on Linux. Points 1 to 5 were run on Windows Server 2022 and 2025 as well and are right there; point 6 was added after that. The wording and the way are up to the Assembly session.

1. **An old result counts as the current one.** Build the vehicle, solve its body again in the **PO Solver** tab into the same file, and go back to **Assembly**: GRIM still says "Done. Saved rocket_vehicle.grim", and **Save copy with files…** puts the result from before beside the new body and says "with all files of the vehicle." The copy then opens with that result as its own. **Save** does the same. The reason: files are only looked at again when GRIM's window comes to the front, and here it was in front all the time. The same happens when another program writes the file while GRIM is in front. In the trial `_result_files()` also asks `files_changed()`, and `event()` looks at the files when the tab is shown, too.
2. **The second copy lands inside the first one** (Windows). GRIM proposes "rocket files" again. Since that folder is there now, Windows opens the file window in it, with an empty name, and the next copy goes in there. A name that is still free ("rocket files 2") avoids it.
3. **A copy that fails leaves files behind** (Windows). Files that can only be read are copied as such, and `shutil.rmtree` can't delete them there. After "No space left on device" the folder stays with a part of the files.
4. **Some names of folders can't be copied on Windows 10**, such as "Aux. panels": "The folder … was not found." or `[WinError 267]`. Windows keeps "aux" for itself also with a dot and more after it, and GRIM puts its "_" at the end. "Aux_. panels" works. So do `nul_.txt` and `CONIN$_`. One line of `test_folders_get_names_that_windows_allows` expects the present form (`LPT1.x_`) and changes with it.
5. **Removing a folder can lose the place of parts** when a folder in it has the same name: with `A/A/B` and `A/B`, removing the outer `A` puts both `B` on one place, and the parts of one of them are in no folder afterward. `PartFolders.remove` moves the folders one by one while others still wait.
6. Smaller: when GRIM is closed with the **X** of its window while the name of a folder is being typed, the name is lost without a question. **File**, the copy and **Build** take it.

## The first round

All six corrections are right: the **File** menu asks nothing of servers that can't be reached, **Find files…** opens beside a folder that may not be entered, says when it could not look through everything and when it took another file of the same name, work is not lost anymore after **New**, **Discard** or without the server, and `study.json` has points of its own. So are the two smaller ones. [trial.diff](trial.diff) was the trial for them.

## Checked

**[folders.py](folders.py)** uses folders and the copy as a person does:

- **Random use** (`random`): parts and folders dragged, moved, named, removed, checked and hidden, saved and opened, compared with a tree of its own after each step. No difference. A build with folders gives the same result as one without.
- **[folder_tree.py](folder_tree.py)**: 60,000 random changes without a window, with only four names, so that equal ones meet often (correction 5).
- **The folder of a part stays** when the part is renamed, gets points or loses them, is removed, or when the vehicle is changed during a build or a copy (`kept`, `during`). Several rows marked, boxes, eyes, arrows and keys (`marked`).
- **Files dropped** on a folder, on a part, and beside the list (`drops`). Folders from a script, and a vehicle whose folders are damaged (`scripts`).
- **The copy** (`copies`, `lost`, `names`, `failures`, `large`): opened after the first files are gone, it builds the same result. Missing files, files used twice, 36 odd names, a folder that is there, no rights, a full drive, held and read-only files, a path of 238 characters, large files.
- **Pictures** in the four themes, with long names, narrow windows and deep folders (`look`).

**On Windows Server 2022 and 2025, with the real mouse and keyboard:** [rows_dragged.py](rows_dragged.py) drags rows in the list, to the 3-D view and out of the window, with Ctrl and Esc, and over the edge of a long list. [explorer_drag.py](../../checks/explorer_drag.py) drags files out of Explorer onto folders and parts. [file_windows.py](file_windows.py) types names into the real file windows of **Save as…**, **Open…**, **Find files…** and **Save copy with files…**.

**[vehicle_files.py](vehicle_files.py)** goes through the vehicle's file, **Recent** and **Find files…**: random use compared with a model of its own, files that can't be written, moved files, drives that are not there, work that must not get lost, odd names, narrow windows. **[server_gone.py](server_gone.py)** counts what GRIM asks of a server that is away: nothing for the **File** menu.

The scripts of earlier updates give the same as before: UPD-148, 154, 160, 168, 169, 170, 175 and 176.

## Tests

| Revised version | Linux | Windows |
| --- | --- | --- |
| Complete set of tests and checks | right: 107 of 107 files, 1,278 tests, 19 of them new | right: 107 of 107 files |
| Random use of GRIM | 2,727 actions, no error | 5,224 actions, no error |
| Scripts for the vehicle's file, **Recent** and **Find files…**, and those of earlier updates | right | right, 415 of 415 on Server 2022 and on 2025 |
| Scripts for folders and the copy | right except for corrections 1, 5 and 6; all right with the trial | right except for the corrections, on Server 2022 and 2025; with the trial, corrections 1 to 5 are right on both |

The tests of the calculation are right on Python 3.13 as well.
