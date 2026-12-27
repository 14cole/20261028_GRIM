# UPD-127: legends, gray texts on Windows Classic, and FREDDY's messages

- **First version:** `e28f1ac4`, one commit on `main` 460a9a27.

**State: one correction is needed, because a FREDDY message can end GRIM. Everything else is right.**

## To correct: a FREDDY message can end GRIM

A long FREDDY run can end at any moment, and then its message comes up. With this update the message belongs to the window that is active at that moment. Two progress windows of GRIM close by themselves while the message is still open. They take the message with them, and GRIM ends at once: whatever isn't saved is lost.

[message_while_busy.py](message_while_busy.py), in the real window, on Linux and on Windows 10 and 11:

| FREDDY's run ends while | `main` | UPD-127 | Proposed correction |
| --- | --- | --- | --- |
| Assembly builds a vehicle ("Combining response grids…") | Right | **GRIM ends** | Right |
| Plotting makes an animation of a sweep and the encoder is at work | Right | **GRIM ends** | Right |
| Plotting exports a sweep as pictures | Right, the export waits | Right, the export waits | Right, the export waits |
| GRIM is minimized | Right | Right | Right |

The proposed correction is in `_MessageBox._parent` in `tools/FREDDY/ibc/ui_controls.py`. The message belongs to the main window instead of a progress window:

```python
if kw.get("parent"):
    return kw["parent"]
window = QApplication.activeWindow()
# A progress window closes by itself and would destroy the message with it.
while window is not None and not isinstance(window, QMainWindow) and window.parentWidget() is not None:
    window = window.parentWidget().window()
# No window is active if a long run ends while the user works in another program.
return window or next((w for w in QApplication.topLevelWidgets()
                       if isinstance(w, QMainWindow) and w.isVisible()), None)
```

It also needs a test: a progress window over a main window that closes and deletes itself while the message is open.

## Right

| | `main` | UPD-127 |
| --- | --- | --- |
| Legend off, then Grid, another theme or another size of the window | The legend comes back | Stays off, also in the I/Q views |
| A dataset whose name begins with an underscore ([underscore.py](../UPD-126/underscore.py)) | Left out of every legend of line plots | In all of them, also in pictures for slides |
| Dot of the first run in I/Q repeated runs, on dark themes | Contrast to the background 1.1 | Gray edge around every dot, contrast 3.7 to 4.7 |
| Gray texts on Windows Classic: "Plot Tools", "Ready", "No layers configured", the explanations in Join, Crop and Regrid | Contrast 2.6 | 4.6 |
| Buttons that are switched off on Windows Classic ([freddy_pages.py](freddy_pages.py)) | As pale as they should be | The same in every tab |
| FREDDY's messages on dark themes, Windows 10 and 11 | White | Dark, as all others |

Every tab was compared by picture before and after ([every_tab_in.py](every_tab_in.py)): on Dark nothing changes, and on Windows Classic only gray texts do, and the axes of the 3-D view in Assembly, which are a little darker.

## Tests

The tested version is `main` 460a9a27 with this update.

- Linux: 94 of 94 files, 1,057 tests, 6 of them new. All 2,312 recorded results are the same as in `main`.
- Windows: 80 of 80 test files and 14 of 14 probes. GHOST's folder alone is right. Random use: 7,141 actions without an error. The scripts of UPD-126 for legends, bars and texts are right on Windows 10 and 11.
