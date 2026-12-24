# UPD-054 and UPD-055: axis and color bar numbers return to automatic places

**Both right, merged on 2026-12-24.** After a tick step was entered and set back to 0, the numbers stayed where the step had put them, or lost the places that the plot had chosen for itself.

`tick_steps.py` uses 13 plots of the real window at random (steps, limits, Fit, color limits, several color bars, drawing anew, another window size) and checks after every action: with a step the numbers stand at its multiples, without one they are chosen as when the plot was drawn.

| | Faults |
|---|---|
| `main` before | 104 |
| with UPD-054 | 0 on the axes, 70 on color bars |
| with UPD-054 and UPD-055 | **0** in 2,121 checks on Linux and 1,039 on Windows |
