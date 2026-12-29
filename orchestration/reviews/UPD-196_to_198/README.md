# UPD-196 (FREDDY), UPD-197 (PPT) and UPD-198 (Assembly)

They correct faults that the [second review round](../../cross_review/results/second_round/README.md) and the Codex reviews found.

**State: approved.**

## UPD-196, FREDDY: nine faults from the Codex review, part 1

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8178269112), `db104dc0`.

- **Rows between the requested frequencies.** 3,104 random stacks with material files that hold resonances and narrow spikes: exported rows against the exact stack at 20,000 frequencies. Largest difference in the reflection 0.0100, which is the limit; never more than FREDDY says. `main` missed up to 1.05. Median 9 added rows, at most 0.06 s.
- **Solver.** 11,988 random stacks (up to five layers, lossless, negative and magnetic materials, resistive sheets, 0 to 89.999999 degrees, TE and TM) against a solution of Maxwell's equations with 40 digits: reflection within 2e-8, transmission within 5e-7 dB. No stack was refused.
- **S-parameters.** Samples below their own cutoff get the right phase branch: 1,566 of 1,566 without noise, `main` none. A few lossy samples in a waveguide (0.3% of all samples tried) lose the right branch at a noise of 0.01, always with a warning. A better comparison is passed on for the next update: it gets more samples right than `main` in every group.
- Read: the question before attaching a file that has changed, numbers in the windows that keep every digit, mixes with a share of 0, and the refusal of stacks whose layers cancel each other's decay.

Scripts: [freddy_solver.py](../../cross_review/results/second_round/scripts/freddy_solver.py), [freddy_sparameters.py](../../cross_review/results/second_round/scripts/freddy_sparameters.py), [freddy_codex.py](../../cross_review/results/second_round/scripts/freddy_codex.py).

## UPD-197, PPT: five faults from the Codex review, part 1

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8178271343), `84de28d3`.

- **"Use current Plotting setup".** 179 random selections (whole sweeps, sectors, one sample left out, every second, any) in five sweeps, by azimuth, elevation and frequency: every selection with a hole is refused with a way out, and whole sweeps are the same on the slide.
- Three smaller things are left and passed on for the next update: a polar plot of a sector shows the full circle on the slide, a rectangular sector shows the samples in the plot's margin, and two files in Hz can lose frequencies that they share (2 of 101).
- Read: the dot for a single sample between gaps, eight digits in titles, and the report file that appears during an export.

Script: [ppt_transfer.py](../../cross_review/results/second_round/scripts/ppt_transfer.py).

## UPD-198, Assembly: all faults of the second review round

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8178414498), `46e6ea7a`.

- **A line on a flat top or bottom at elevation 0.** A groove in a flat top reads −9.5 dBsm (VV), the exact value; `main` left it out. Up to 0.25 degrees below its skin it stays at the level that it has along the skin. Further away nothing changes, to the last digit. Behind an upright plate it stays dark. The same holds for a line up a side wall.
- **A ring line on a tube seen from its end** reads −23.2 dBsm (VV), exact −20.0. `main` gave nothing. In the submission's own case it is 12 dB too low, so a groove around a tube seen from its end is still no exact answer.
- **Example rocket**, seams with "correct slanted looks", VV and HH: 208 of 360 looks at elevation 0 change, by at most 1.3 dB; the mean by at most 0.03 dB. At 15 and 30 degrees 12 to 14 looks change, by at most 0.3 dB.
- **A copy at a pointed nose tip** points along the axis, and has the right level.
- **Files:** Save as, Find files, left-out parts, results of the same name, a full disk, and points left in GRIM's own folder: the scripts of the review find none of the faults anymore. Random work with several vehicles and with left-out parts: no difference to builds of my own.
- **A 2-D file that does not cover 0 to 180 degrees** is refused only where a cut sees its line edge-on or below the file's first angle, with the angles that are missing. This is new for elevation 0.
- Random use of the tab on Linux: 7,403 actions, no error.

Scripts: [edge_on.py](../UPD-198/edge_on.py), [short_file.py](../UPD-198/short_file.py), [same_builds.py](../UPD-198/same_builds.py), and those named `assembly_…` and `files_…` in the [folder of the review round](../../cross_review/results/second_round/scripts).

## Tests with all three

| Where | What | Result |
|---|---|---|
| Linux | complete run: all test files of the three suites and the 14 probes | 114 of 114 files |
| Windows Server 2025 | all test files in three parts | 100 of 100 |
| Windows Server 2025 | the 14 probes | 14 of 14 |
| Windows Server 2025 | random use of the whole window, two seeds | 8,189 actions, no error |
| Linux | random use of the PPT and the FREDDY tab | 9,282 and 3,169 actions, no error |

The static comparison with `main` finds nothing bad. It lists 14 existing tests that were edited; each follows a change that its submission names.
