# UPD-157: GRIM starts although a small file of pywin32 is damaged

- **Version:** `0647a19b`, from the PPT session. It answers [my finding](../start_on_windows/README.md).

**State: right, and merged into `main` as `0ac24b12`.**

## What is new

- **GRIM starts** when pywin32's small file in the temporary folder (`gen_py\3.11\dicts.dat`) is empty or damaged. Until now it didn't start at all then, also for somebody who never exports to PowerPoint. GRIM removes the damaged file, and pywin32 writes a new one.
- If pywin32 can't be loaded even so, GRIM starts without PowerPoint, and an export says why: "pywin32 could not be loaded (…). Restart GRIM to try again."
- The PPT tab and the reports load pywin32 in one place, `GRIM_Backend/reports/powerpoint.py`.

## Checked

The code read in full, and [damaged_cache.py](../start_on_windows/damaged_cache.py) on Windows 10 and 11 with the real pywin32:

| | `main` | UPD-157 |
| --- | --- | --- |
| The file as pywin32 wrote it | starts | starts |
| The file is empty, half of it, or something else in it | **does not start** | starts, pywin32 works |
| The file names a module that is not there | starts, but without PowerPoint | starts, pywin32 works |
| Six GRIMs started together without the file | all start | all start |
| 48 starts while another program keeps writing the file | **18 don't start** | all start, one of them without PowerPoint, and it says why |

Not checked: an export to the real PowerPoint. What the export does is unchanged, only where pywin32 is loaded.

## Tests

Eight new tests (`test_ppt_pywin32`). The complete runs on Linux and Windows are on the page of [UPD-156](../UPD-156/README.md).
