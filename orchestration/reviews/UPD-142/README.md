# UPD-142: an eye hides a part in Assembly's 3-D view

- **Version:** `619d84ea`, from the Assembly session. The owner asked for it.

**State: right, and merged into `main` as 95c238c8.**

## What is new

- **Each part that is drawn has an eye** in the parts list. A click hides the part in the 3-D view, and one more click shows it again.
- **The eye in the header** hides every part but the body. If something is hidden, it shows everything.
- Only the view changes: a hidden part still counts in the vehicle. To leave a part out of the calculation, uncheck **Use** as before.
- What is hidden stays hidden while you change the vehicle. It is not saved with it.

## Checked

In the real window on Linux, on a rocket with an inlet, latches, bolts, a seam and a joint, and on Windows Server 2022 and 2025 ([eyes.py](eyes.py), [on_windows.py](on_windows.py)):

| | Result |
| --- | --- |
| Each eye and the one in the header: what the view draws, its marks and arrows, the badge about points off the surface | Right |
| The vehicle built with parts hidden and shown | The same field |
| The eyes in all four themes, chosen row or not | They can be seen |
| Double-click to zoom, **Choose which…**, points off the surface, parts that can't be drawn yet | Right |
| Random use, seven runs: eyes, Use, mirrored parts, parts added and removed, vehicles saved and opened, camera, units, themes | 0 faults |

## Trifles, for later

- With the body hidden, a change of the vehicle fits the view to what can be seen. After the body is shown again, the view stays close until **Fit** or the next change.
- A hidden gap around a round body can be seen again after it got another name.

## Tests

The same runs as for [UPD-138, 140 and 141](../UPD-138/README.md). My script on Windows Server 2022 and 2025: 98 points right on each, 0 wrong.
