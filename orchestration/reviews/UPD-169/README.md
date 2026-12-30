# UPD-169: "Bare metal: correct slanted looks" is a check box

- **Version:** `15c30254`, from the Assembly session. The owner approved it, the session says.

**State: merged into `main` as `fff73375`.** The page and the box work as described here. But what the box does to HH turned out to be wrong for looks straight back to the radar, for bare metal too. [UPD-254](../UPD-254/README.md) corrects that: the box is now "Gap: correct slanted looks" and changes VV only.

## What is new

- **On the page of a line expansion there is one check box, "Bare metal: correct slanted looks".** It takes the place of the button **Response model…** and its window. It is off at first, as the correction was before.
- **The two phases and the fade toward edge-on stand under Advanced**, closed at the end of the same page. It opens by itself when a saved vehicle uses one of them.
- The two warnings that led to the old window now name the check box and **Advanced**.

Saved vehicles keep their settings, and no result changes.

## Checked

The code and its tests read in full, and a script in GRIM's window: [bare_metal.py](bare_metal.py).

| | Result |
| --- | --- |
| The check box with the mouse and the keyboard | stored, told by the check, and in the field that is built |
| Numbers typed into the three boxes, left with Enter, Tab or a click elsewhere, also while a short job locks the page | what stands in the box is what is stored |
| Two lines with different settings, picked in turn, mirrored, dropped again, removed and added again | each keeps its own |
| Vehicles saved by the version before, with each setting, opened in three ways | the same settings and the same field |
| 228 random vehicles built before and after | every number is the same. 64 warnings have the new words |
| 370 random steps on several lines | no error |
| Small windows, up to 150 percent scaling | nothing cut, each control can be reached |

## Tests

Tested together with UPD-164 to 170, as they are in `main` now. The figures stand on the page of [UPD-164 to 166](../UPD-166/README.md#tests).
