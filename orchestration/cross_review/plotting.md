# Plotting and ISAR: what to look at

Read [the rules](README.md) first.

**Files:** `GRIM_Backend/{plotting,isar,datasets,io,ui,scripting}`
**Guide:** `GRIM_Backend/docs/README.md` and `complex_storage.md`
**Tests:** `GRIM_Backend/tests`
**Updates:** UPD-009 to 012, 015, 017, 019, 023, 025 to 027, 031, 033 to 041, 044, 046, 048 to 052, 054 to 056, 062, 066, 067, 075 to 077, 079 to 081, 084, 085, 088, 090, 101

## What has to be right

1. **Operations between files**: coherent and incoherent +, −, × and ÷, Δ dB, Align, Overlap, Join and its merge policies, Range Cal. Samples belong together by channel name and by direction (350 and −10 degrees are the same), also when the files store V in opposite directions, have holes, or have other frequencies and elevations.
2. **Statistics**: mean, median, percentiles, maximum, CDF, Sector Stats, RF Compare and Measure, for sectors through 0 degrees and for sweeps longer than one turn. Averages are taken in power, not in dB.
3. **ISAR**: level and place of a point for every method, window, aperture and zoom, the body axes of wide apertures, Composite, Mask Cut, image comparison, and the area that the samples support.
4. **Range direction** in Azimuth vs. Downrange, in ISAR and in the Time Gate, for GHOST 2-D files and for all others.
5. **Files**: what is saved and loaded again is the same, in both directions of time and range phase, with units, polarization basis and history. That includes the import of SENTRi tables and of CSV files.
6. **Recorded Python scripts** give what the buttons gave.

## How it has been checked so far

- Operations against plain arithmetic, on files with channels, sweeps and holes drawn by lot. Statistics against plain loops.
- ISAR with one point of known level and place, against a direct sum of all samples.
- The buttons in the real window, on Linux and Windows, and random clicks.

## Least covered, so good places to start

- **Real measured files.** All of the above used calculated fields.
- **Several elevations or frequencies that only partly agree.** Most of my cases had one elevation.
- Scenes with several points of very different level, points close to the edge of the supported area, and cross-polarized images.
- **Chains of operations**, such as Range Cal, then Phase Center, then Join, then ISAR: does each step pass on the direction of V, the phase convention, the frame of the body and the mark of an estimate?
- Extrusion, elevation cuts and the headless interface: the updates hardly touched them, but they use what was changed.

## Known, not a fault

- In statistics, a direction stored at both 0 and 360 degrees counts once, with its first sample. Maximum and minimum use both.
- A SENTRi file counts azimuth from 0 to 360, a PO result from −180 to 180. Operations match the two.
