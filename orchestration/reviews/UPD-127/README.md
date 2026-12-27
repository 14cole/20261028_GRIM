# UPD-127: legends, gray texts on Windows Classic, and FREDDY's messages

- **First version:** `e28f1ac4`, one commit on `main` 460a9a27.
- **Revised version:** `6839d271` corrects the FREDDY messages, and `01f55a2a` one test.

**State: right, and merged into `main` as aeed4cb4, together with UPD-128 and UPD-130.**

## Found in the first version, and corrected in `6839d271`: a FREDDY message could end GRIM

A long FREDDY run can end at any moment, and then its message comes up. In the first version the message belonged to the window that was active at that moment. Two progress windows of GRIM close by themselves while the message is still open. They took the message with them, and GRIM ended at once. Now the message belongs to the main window. This never reached `main`.

[message_while_busy.py](message_while_busy.py), in the real window, on Linux and on Windows 10 and 11:

| FREDDY's run ends while | `main` before | First version | Revised version |
| --- | --- | --- | --- |
| Assembly builds a vehicle ("Combining response grids…") | Right | **GRIM ends** | Right |
| Plotting makes an animation of a sweep and the encoder is at work | Right | **GRIM ends** | Right |
| Plotting exports a sweep as pictures | Right, the export waits | Right, the export waits | Right, the export waits |
| GRIM is minimized | Right | Right | Right |

A new test holds a progress window over a main window, which closes and deletes itself while the message is open.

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

The three Plotting updates UPD-127, 128 and 130 were tested together, on `main` 460a9a27.

- Linux: 94 of 94 files, 1,063 tests, 12 of them new. All 2,312 recorded results are the same as in `main`.
- Windows: 80 of 80 test files and 14 of 14 probes. GHOST's folder alone is right. Random use: 9,012 actions without an error. The scripts of the three updates are right on Windows 10 and 11.
