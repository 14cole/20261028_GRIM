# UPD-170: a file that another program is using is named, and read later

- **Version:** `e84a52be` with the corrections of `e9b3fde3`, `1b85afb1` and `8f3e4efc`, from the Assembly session. It corrects two small points that were left from [UPD-160](../UPD-160/README.md).

**State: right, and merged into `main` as `1044cc92`.**

## What is new

- **GRIM names a file that another program is using right now:** "rocket.grim can't be opened now. Another program may be using it." It reads the file once it is free and you come back to the window. Before, GRIM called such a file damaged and asked you to export it again.
- **A saved vehicle stays saved when its body was solved again.** Before, it counted as changed, and GRIM asked about it when you closed the window.
- A build into a folder where GRIM may not write names that folder.
- After **New vehicle**, the 3-D view shows the units of the new vehicle.

## Checked

The code and its tests read in full, and two scripts in GRIM's window: [held_files.py](held_files.py) and [never_ends.py](never_ends.py). On Windows, a second program really holds the files.

| | Result |
| --- | --- |
| Each of the rocket's seven files saved again and held at once: at the return to the window, at a check and at a build | named each time, and right again by itself once the file is free |
| A mesh that was saved again and held | the 3-D view has the new one after the next return to the window |
| Files held at the moment when they are added or dropped | named, and never taken as the body by mistake |
| The result file held by another program, and a folder where nothing may be written | named. The older result stays whole, and nothing is left behind |
| 20 returns to the window while a file is held | no message box, and no entry or page changes |
| A body or a mesh solved again, then GRIM closed | GRIM asks only when something else was changed, too |
| A folder that you may no longer enter | the tab stays usable, and all is right once the folder is open again |
| 800 random steps with files saved, held and let go | no error, and the same field in the end |

## Corrected on the way

- A mesh that was saved again and held did not come into the view when it was free again.
- A build into a folder without write access named a hidden file, not the folder.
- The first correction could lock the whole tab when the folder of a mesh could no longer be entered.

## For later

None of these gives a wrong result:

- With an entry under **Frequencies and angles** that can't be read, the page still shows "Checks passed" of the last check. A part that you switch off stays in the 3-D view until the entry is right.
- When the folder of a body or a 3-D part can no longer be entered, GRIM doesn't always say so.
- When such a folder could be entered again, GRIM went on asking for the file until something was changed, checked or built. [UPD-175](../UPD-175/README.md) has corrected that.

## Tests

Tested together with UPD-164 to 170, as they are in `main` now. The figures stand on the page of [UPD-164 to 166](../UPD-166/README.md#tests).
