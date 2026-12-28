# UPD-176: the same output name again builds at the first click, and a missing or damaged file is always named

- **Version:** `b83505d8`, `2a515ccf`, `9d09dce7`, `bc7948d7` and `e4518012`, from the Assembly session, together. They take up points that were left from [UPD-175](../UPD-175/README.md), and what this review found in the first commits.

**State: right, and merged into `main` as `0c288749`.**

## What is new

- **Building again under the same output name works at the first click.** Before, when the name had been confirmed again in **Save as**, for example with Enter or with **Browse…**, GRIM asked whether to replace the file, said "output was created after Assembly validation" and saved nothing. The second click worked.
- **A response that is missing, damaged or another kind of file is named in plain words** everywhere in the tab: "rocket.grim is damaged or not a .grim response. Export it again, or choose another file." Before, many kinds of damage showed the words of Python, such as "Error -3 while decompressing data".
- **A damaged file no longer silences the tab.** Before, **Build vehicle** or **Add** could do nothing and say nothing.
- **A part's response that was solved again is noticed** when you come back to GRIM's window, as the body's is. GRIM then says "Ready to build." again instead of "Done. Saved …".
- A damaged file that is dropped on the tab is refused. Before, GRIM asked whether it is the body or a part.
- In a script, a build that fails leaves the files of an earlier build as they were.

No calculation has changed.

## Checked

The code and its tests read in full, and these scripts, on Linux and on both Windows systems (`damaged_reading.py` and `damaged_from_a_script.py` on Linux only):

| | Result |
| --- | --- |
| [output_names.py](output_names.py): 900 random steps with output names, checks, builds, Cancel, and another program that writes the same file | each build saves at the first click and holds the parts that are checked, as a build from a script does. GRIM checks the placements only as often as needed |
| [damaged_in_window.py](damaged_in_window.py): each response of a vehicle damaged in 16 ways, also dropped, on the **Results** page, in a gap around the body, and in the windows for a new part | all 347 cases right. Before, 238 of them showed raw words, did not name the file, or left the tab silent |
| [other_files.py](other_files.py): tables, meshes, texts and copies with another ending, chosen or dropped where a response belongs | all 212 cases right. Before, 57 were wrong |
| [solved_again.py](solved_again.py): each response solved again at any moment, also while a check or a build runs | in 1,320 attempts, what is saved held the old or the new response, never some of both, and the next build is right |
| [summary.py](summary.py) and [damaged_reading.py](damaged_reading.py): 10,500 files damaged at random | all are named, or read with the right values |
| [damaged_from_a_script.py](damaged_from_a_script.py): 64 builds from a script with a damaged file | each error names the file, and nothing is saved. Before, 50 did not name it |

## For later

None of these gives a wrong result, and all are older than this update:

- If another program is just writing a response while GRIM checks or builds, GRIM saves nothing, and may show Python's words, such as "No data left in file" ([just_written.py](just_written.py)). All is right after the next return to the window. GRIM itself can't cause this, because it puts a finished file in place in one step.
- **Plotting:** a damaged file is named, and the other files of the same drop are loaded. Only a file whose damage looks like an unknown version of the zip format stops the others as well ([damaged_in_plotting.py](damaged_in_plotting.py)). This is very rare.

## Tests

| | Linux | Windows |
| --- | --- | --- |
| Test files | 88 of 88, with 1,214 tests | 88 of 88 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against the version before | 2,309 the same, none changed | |
| The scripts above | all right | all right on Windows Server 2022 and 2025 |
| Random use of GRIM | 2,700 actions in the Assembly tab, no error | 9,700 actions in all tabs, no error |

The four Assembly test files that need no window also pass on Python 3.13.
