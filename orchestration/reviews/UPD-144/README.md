# UPD-144: choose the axis that a part is mirrored across

- **Version:** `269cc3db`, from the Assembly session. The owner asked for it.

**State: right, and merged into `main` as `c4f5494c`.**

## What is new

- Beside **Mirror** there are three buttons: x → −x, y → −y and z → −z. They are on the page of a part and in both windows that add one.
- A new part starts with the axis of the parts that are mirrored already, or with the last one chosen.
- A vehicle saved before opens with x, as it was built. A version of GRIM before this one can't open a vehicle that is mirrored with the new setting.

## Checked

In the real window on Linux, on a rocket with an inlet, latches, bolts, a joint and a seam, and on Windows Server 2022 and 2025 ([mirror_axis.py](mirror_axis.py), [on_windows.py](on_windows.py)):

| | Result |
| --- | --- |
| Points and lines mirrored across x, y and z, against a calculation of my own, for VV, HH and VH | Within 0.05 percent of the peak |
| The same rocket drawn along y and along x: mirrored across x in one, and across y in the other | The same field |
| Built in the window and from the command line | The same field |
| A vehicle saved by the version before | Opens with x, and gives the same field |
| A saved vehicle with a faulty axis | Refused with a clear message, and the vehicle before stays |
| The row of buttons in all four themes, in narrow and wide windows, at 100, 125 and 150 percent | Whole and readable |
| Random use, five runs: axes by mouse and keyboard, parts added, removed and left out, vehicles saved and opened | 0 faults |

## Trifles, for later

- At a window width of about 1,200 to 1,250, the last letter of a button is cut by 1 to 3 pixels ([narrow_page.py](narrow_page.py)).
- Beside **Placement**, a text of two lines is cut at the bottom in windows up to about 1,500 wide. It was so before.
- If parts are mirrored across different axes, a part whose **Mirror** you uncheck shows the axis of another part.
- GRIM now looks for mirror images across three axes. With the largest points file that it takes, 10,000 points, adding a line part takes 10 seconds instead of 8.5. With usual files there is no difference.

## Tests

The same runs as for [UPD-143](../UPD-143/README.md). My scripts for the Assembly tab on Windows: all 179 points of the first table are right on both versions. In the random use, a step with the arrow keys did nothing there, because the window of my test was not in front. The same happens on Linux when I put it behind. I repeat that part in the next run.
