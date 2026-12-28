# UPD-186: a build saves the vehicle, a short File menu, moved files are found in one step, folders for parts, and a copy with all files

- **Version:** `4b263fa6` from the Assembly session: `e4756f9b`, corrected in `330ac128`, `a246d5fa` and `4b263fa6`, with folders and the copy in `a3c3073a`. The owner asked for the first part ("Proceed with all four recommendations") and for folders with sub parts that are saved and loaded together with the files.

**State: one small correction asked for.** The six corrections of the second round are right, and all tests pass on Linux and Windows. One rare way is left in which an old result counts as the current one.

## What is new

1. **Build vehicle** also saves the vehicle (`NAME.assembly.json`) beside the result, so that every result can be opened, changed and built again.
2. **File** has **New**, **Open…**, **Recent**, **Save**, **Save as…** and **Save copy with files…**. Work that was left without saving is under **Recent**. "Save a variant", "Name and file changes" and "Resume a draft" are gone, and messages say "vehicle" in place of "recipe".
3. **Find files…** appears when files were moved: one folder is chosen, and GRIM takes every missing file from there by its name.
4. **Bare metal: correct slanted looks** is also in the window that adds a line, unchecked at first.
5. **Folders in the parts list**, also in one another: **+ Add part → Folder**, dragging, or **Move to** on a right click. A folder has the check box and the eye of all its parts, and can be closed. They are saved with the vehicle and change nothing in the result.
6. **Save copy with files…** makes a new folder with the vehicle, its result and a copy of each file it uses, sorted as in the parts list. It opens anywhere without the first files.

No calculation was changed: the 2,308 results that the checks record are the same as in `main`.

## Correction asked for

**An opened vehicle does not notice that a line or a 3-D part at points was solved again.** GRIM now keeps the result together with the dates and sizes of the files that it was made from. For a vehicle that is opened, it takes them before the points and lines are read, so the responses of these parts are not among them. When such a file is saved again while the Assembly tab is shown, for example by a sweep in the GHOST tab that ends in the meantime, **Save copy with files…** puts the result from before beside the new file, and **Check placements** followed by **Save** keeps it as the current one. The body, its mesh, and 3-D parts that stay where they were solved are right, and so is everything right after a build.

[trial3.diff](trial3.diff) takes the dates of every file that the vehicle names (9 lines, for `4b263fa6`). It also has one line for a case that a person can hardly reach: a folder's name that is still being typed can be given to a folder of the same name in the vehicle that is opened next. With the trial the scripts below that look at old results, typed text, folders and the copy are right on Linux and on Windows Server 2022 and 2025.

## The rounds before

- **Second round:** six corrections for `a246d5fa`, with [trial2.diff](trial2.diff). All are right in `4b263fa6`: an old result does not count as the current one when a file was solved again in another tab, a second copy gets a name of its own, a copy that fails leaves nothing behind, folders such as "Aux. panels" can be copied on Windows 10, removing a folder keeps the place of every part, and text that is still being typed counts when GRIM is closed. For the last one the session went further than I had asked: it holds for every field of the tab, not only for the name of a folder.
- **First round:** six corrections for `e4756f9b`, with [trial.diff](trial.diff). All are right since `330ac128`: the **File** menu asks nothing of servers that can't be reached, **Find files…** opens beside a folder that may not be entered, says when it could not look through everything and when it took another file of the same name, work is not lost anymore after **New**, **Discard** or without the server, and `study.json` has points of its own.

## Checked

**[folders.py](folders.py)** uses folders and the copy as a person does:

- **Random use** (`random`): parts and folders dragged, moved, named, removed, checked and hidden, saved and opened, compared with a tree of its own after each step. No difference. A build with folders gives the same result as one without.
- **[folder_tree.py](folder_tree.py)**: 90,000 random changes without a window, with only four names, so that equal ones meet often (correction 5).
- **The folder of a part stays** when the part is renamed, gets points or loses them, is removed, or when the vehicle is changed during a build or a copy (`kept`, `during`). Several rows marked, boxes, eyes, arrows and keys (`marked`).
- **Files dropped** on a folder, on a part, and beside the list (`drops`). Folders from a script, and a vehicle whose folders are damaged (`scripts`).
- **The copy** (`copies`, `lost`, `names`, `failures`, `large`): opened after the first files are gone, it builds the same result. Missing files, files used twice, 36 odd names, a folder that is there, no rights, a full drive, held and read-only files, a path of 238 characters, large files.
- **Pictures** in the four themes, with long names, narrow windows and deep folders (`look`).

**[old_results.py](old_results.py)** looks at the state of the result: each file of the vehicle is saved again, one at a time, while GRIM stays in front, right after a build and with an opened vehicle, followed by a check, **Save** or a copy (`each`). It also types text in every field of the tab and closes GRIM, 56 cases (`typed`), and opens another vehicle while a name is being typed (`other`).

**[on_a_drive.py](on_a_drive.py)** gives a Windows machine a network drive with a letter and runs the scripts with the vehicles on it, where each file has two names (`X:\…` and `\\server\share\…`). Nothing in GRIM goes wrong there, and **Recent** shows each vehicle once.

**On Windows Server 2022 and 2025, with the real mouse and keyboard:** [rows_dragged.py](rows_dragged.py) drags rows in the list, to the 3-D view and out of the window, with Ctrl and Esc, and over the edge of a long list. [explorer_drag.py](../../checks/explorer_drag.py) drags files out of Explorer onto folders and parts. [file_windows.py](file_windows.py) types names into the real file windows of **Save as…**, **Open…**, **Find files…** and **Save copy with files…**.

**[vehicle_files.py](vehicle_files.py)** goes through the vehicle's file, **Recent** and **Find files…**: random use compared with a model of its own, files that can't be written, moved files, drives that are not there, work that must not get lost, odd names, narrow windows. **[server_gone.py](server_gone.py)** counts what GRIM asks of a server that is away: nothing for the **File** menu.

The scripts of earlier updates give the same as before: UPD-148, 154, 160, 168, 169, 170, 175 and 176.

## Tests

| Version `4b263fa6` | Linux | Windows |
| --- | --- | --- |
| Complete set of tests and checks | right: 107 of 107 files, 1,282 tests, 23 of them new | right: 107 of 107 files |
| Random use of GRIM | 2,004 actions with the trial, no error | 9,304 actions, no error |
| Scripts for the vehicle's file, **Recent** and **Find files…**, and those of earlier updates | right | right, 415 of 415 on Server 2022 and on 2025 |
| Scripts for folders and the copy | right | right, 197 of 197 on Server 2022 and on 2025 |
| Scripts for old results and typed text | right except for the correction; all right with the trial | right with the trial on Server 2022 and on 2025 |
| Vehicles on a network drive | right with the trial, with a linked folder in its place | right with the trial on both, 241 of 241; the random use of the vehicle's file has to run again, because my script took the two names of a file for two files |

The 2,308 results that the checks record are the same as in `main`.
