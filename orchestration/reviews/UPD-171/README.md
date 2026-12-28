# UPD-171: Results over all frequencies and elevations, and the table as a file

- **Version:** `12d257f0`, from the Assembly session. The owner chose it from four recommendations, the session says.

**State: right, and merged into `main` as `d60b4a5f`.**

## What is new

- On the **Results** page, the lists **GHz** and **Elevation** begin with **All**. The curves then show the average over all frequencies, over all elevations, or over both, and the table compares the parts over the same set. The average is taken over the power in square meters, not over the dB values.
- **Save table…** writes the table as a CSV that Excel opens. Each row also names the frequency, the elevation, the polarization and the angles.
- With **All**, the **Interference** page shows the strongest frequency and elevation at the chosen angle, and names them.

After a build the page opens as before, with one frequency and one elevation. No result file changes.

## Checked

The code and its tests read in full, and a script in GRIM's window: [all_cuts.py](all_cuts.py). It works out every number itself from the saved files.

| | Result |
| --- | --- |
| 216 choices of frequency, elevation, polarization and angles | the table and the plot are those of the files |
| The table for all frequencies and elevations against Plotting's own statistics of the same file ([same_as_plotting.py](same_as_plotting.py)) | the same average, median and peak, to 0.0001 dB |
| 30 choices on the Interference page | the strongest one, with the numbers that it has when it is chosen alone |
| Four tables saved and read again, one of them while another program uses the file | as they are shown, and the file in use is named |
| A saved result beside the new one, with fewer frequencies or other elevations | right, or GRIM says what the file doesn't hold |
| 21 frequencies, 31 elevations and 360 azimuths | built and shown in 11 to 14 seconds. Another choice is there after half a second |
| Another choice, a new build, **New vehicle** and closing GRIM while the page still works | right |
| Every theme, and the smallest window | readable |
| 380 random actions | no error |

## Tests

UPD-171 to 175 were tested together, as they are in `main` now.

| | Result |
| --- | --- |
| Complete run on Linux | 102 of 102 files, 1,209 tests. All 2,309 recorded results are the same as before |
| Complete run on Windows | 88 of 88 test files, 14 of 14 probes, 467 tests of GHOST's folder alone |
| Random use of the whole window on Windows | 17,007 actions without an error |
| The scripts of these pages on Windows 10 and 11 ([on_windows.py](../UPD-172/on_windows.py), [on_windows_again.py](../UPD-172/on_windows_again.py) and [on_windows.py](../UPD-174/on_windows.py) of UPD-174) | right on both. Four calls ran twice, because my scripts didn't wait long enough or expected the wrong words |

The complete run on Windows was made before UPD-175 came. The tests that UPD-175 can touch, the probes and the random use then ran once more with it.
