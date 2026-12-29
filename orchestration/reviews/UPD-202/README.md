# UPD-202, Plotting and ISAR: sweeps with parts of different step sizes

It corrects four faults that the [second review round](../../cross_review/results/second_round/plotting.md) found.

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8179597780), `a3629bce`.

**State: approved.** Complete runs together with UPD-200 and UPD-201: Linux 116 of 116 files, Windows Server 2025 all tests, probes and random use. The 2,308 recorded results are the same as before.

## What was checked

- **Mask Cut.** The review's sweeps of 20 to 120 degrees in steps of 0.5 degree, with 0.2 or 0.1 degree in the last 10: Include +0.2 dB everywhere, the same as in an even sweep. `main` was up to 14 dB too low. In the window, from ISAR and from Composite: Include +0.2 dB, Exclude −31 to −34 dB in every part of the sweep. Full circle: +0.1 dB. Finer frequency steps in a part of the band: within 0.1 dB.
- **Random sweeps.** One to four parts with steps of 0.05 to 1 degree, one to three frequency parts, also through 0/360, with jitter, missing looks or a second pass, against the exact field of each of three targets. Include is more than 1 dB off in 4 of 88 cases. In `main` it was in 57 of 120, by up to 17 dB. All four have jitter: the worst, 3.3 dB, mixes steps of 0.25 and 0.08 degree with a jitter of 17% of the step.
- **Shown area.** The sweep of 0.5 degree with 0.1 degree in 10 to 20 now opens at ±0.86 m, with nothing above −33.7 dBsm beside the target of 0 dBsm. `main` opened it at ±4.29 m, with false spots up to −17 dBsm.
- **Two passes with a small azimuth offset** give one image for offsets of 2 to 45% of the step, and so do three passes. One missing look in such a pair still splits the image in two.
- **Jitter.** 1,001 looks with up to ±0.35 of a step: none of 2,400 sweeps is split.
- **Ends of a sweep.** Any cut loses 1 to 4 dB in the last tenth of a sweep, with even steps too. That is no fault of this update.

## Known limits

- Backprojection counts every sample alike, so a part with finer steps weighs more. Beside a target this leaves up to −21 dB in ISAR and −16 dB in Composite, and up to −9 dB if a part of the band has five times finer frequency steps. `main` has the same. Weighting the samples by their spacing would lower it.

Scripts: [isar_steps_random.py](../../cross_review/results/second_round/scripts/isar_steps_random.py), [isar_one_case.py](../../cross_review/results/second_round/scripts/isar_one_case.py), and those named `isar_…` in the [folder of the review round](../../cross_review/results/second_round/scripts).
