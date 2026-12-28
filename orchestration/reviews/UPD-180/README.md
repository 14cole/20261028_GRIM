# UPD-180: Mask Cut takes ordinary sweeps and noisy data

- **Version:** `0896f9d5`, from the Plotting session, on top of [UPD-179](../UPD-179/README.md).

**State: one correction asked.**

## What is new

- **Sweeps of ordinary size can be cut.** Before, everything above about 11,000 samples was refused, such as 81 angles by 201 frequencies. This now takes about a second, and 401 by 401 samples 4 to 20 s.
- **Noise is no reason to refuse any more.**
- The method, window, units and flips of the plot no longer change a cut.
- The guide describes what the window really does, and how far a cut can be trusted: well inside the band and the sector to a few tenths of a dB, at their first and last few percent only to several dB.

## Correction asked for `0896f9d5`

If a scene was entered (**Plot Settings**, **Advanced**) and a strong target lay outside it, **Include** kept a large part of that target, without a message. In 27 of 32 random cuts of this kind the error of **Include** was above −18 dB, up to −5.7 dB, relative to the targets inside. Before the update, GRIM refused such cuts. The same happened when a target lay just outside the area that the samples support, in sweeps with few looks. The cause is known, and a small trial fix ([trial.diff](trial.diff)) is right in all 32.

## Checked

| | Result |
| --- | --- |
| [cuts.py](cuts.py): random targets and random masks of three to six corners, against the exact field of the targets inside | 324 cuts with the trial fix: the error of Include is −22 to −29 dB (median of each kind) in the middle of the band and sector, with a target outside a scene at most −19 dB, and Include plus Exclude is the source. One cut was off by −16.8 dB, a little above the −18 dB that the script allows |
| [in_window.py](in_window.py): a body of 26 points in the real window, cut with the mouse | with the trial fix all right: the nose, a part of the body with the nose outside the scene, noise, 401 × 401 samples, and closing during a cut. `main` refused each of these |
