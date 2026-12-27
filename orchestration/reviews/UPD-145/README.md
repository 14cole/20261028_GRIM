# UPD-145: each picture of a sweep shows its step, and clearer messages

- **Version:** `ab360727`, from the Plotting session. The owner approved it, the session says.

**State: right, and merged into `main` as `993dbb7b`.**

## What is new

- **Exported sweeps of Phase Analysis and Polarization.** GRIM calculates cuts with more than 25,000 samples in the background. The export did not wait for that, so each picture showed the step before, and GRIM said "complete". Now the export, the slider and **Play** wait for each step.
- **Exports of Measure, Delta Map and RF Compare.** Whether a step was drawn no longer depends on the text in the status bar. A second export of Measure stopped at its first step, and a dataset with the word "updated" in its name could make a failed step count as drawn.
- **Messages.** GRIM names the dataset and what it lacks, such as "Analysis unavailable: NAME has no VH channel." or "NAME has no phase, so it has no curve."

No calculation changes. **If you still use pictures of sweeps with such large cuts, export them again.**

## Checked

In the real window on Linux and on Windows Server 2022 and 2025 ([sweeps.py](sweeps.py), [isar_sweeps.py](isar_sweeps.py)). Each exported picture is compared with a plot of that step drawn by hand:

| | Result |
| --- | --- |
| Azimuth, Frequency, Elevation Sweep, Waterfall, RF Compare, Delta Map, Sector Stats: 39 sweeps, 92 pictures | All show their step |
| The eight phase views: 90 sweeps, 210 pictures | All show their step |
| The three Polarization views: 36 sweeps, 84 pictures | All show their step |
| Measure: 12 sweeps, 28 pictures | All show their step |
| ISAR images, composites and Azimuth vs. Downrange | All show their step |
| 78 sweeps with a second dataset that lacks the last steps, under different names, calculated directly and in the background | The export says the same in all cases |
| **Play**: 18 plots, 126 steps | Each step is drawn before the next one begins |
| Random use of slider, Play, export, Hold, views and datasets: 6 runs on Linux and 3 on each Windows | 0 faults |

## Tests

The same runs as for [UPD-143](../UPD-143/README.md). My scripts for the sweeps on Windows ([on_windows.py](on_windows.py), [on_windows_play.py](on_windows_play.py)): right on both versions. In a first run, seven lines on each came from two mistakes in my own script. They are corrected, and those parts ran again.
