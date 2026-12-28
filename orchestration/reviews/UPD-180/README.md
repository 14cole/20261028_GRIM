# UPD-180: Mask Cut takes ordinary sweeps and noisy data

- **Version:** `0896f9d5` with the correction `35ea8ba4`, from the Plotting session, on top of [UPD-179](../UPD-179/README.md).

**State: right, and merged into `main` as `b00f9b82`.**

## What is new

- **Sweeps of ordinary size can be cut.** Before, everything above about 11,000 samples was refused, such as 81 angles by 201 frequencies. This now takes about half a second, and 401 by 401 samples about 5 to 10 s.
- **Noise is no reason to refuse any more.**
- The method, window, units, flips and scene of the plot no longer change a cut.
- The guide describes what the window really does, and how far a cut can be trusted: well inside the band and the sector to a few tenths of a dB, at their first and last few percent only to several dB.

## Corrected in this review

If a scene was entered (**Plot Settings**, **Advanced**) and a strong target lay outside it, **Include** kept a large part of that target, without a message. In 27 of 32 random cuts of this kind the error of **Include** was above −18 dB, up to −5.7 dB, relative to the targets inside. The same happened when a target lay just outside the area that the samples support, in sweeps with few looks. In `35ea8ba4` the worst of 117 such cuts is at −19.0 dB, and the rocket below is at −26.5 dB instead of −7.3 dB. Before the update, GRIM refused these cuts.

## Checked

| | Result |
| --- | --- |
| [cuts.py](cuts.py): random targets and random masks of three to six corners, against the exact field of the targets inside | 732 cuts. The error of Include in the middle of the band and sector is −22 to −29 dB (median of each kind), and Include plus Exclude is always the source. In four cuts it is above the −18 dB that the script allows, see below |
| [in_window.py](in_window.py): a body of 26 points in the real window, cut with the mouse | all right: the nose, a part of the body with the nose outside the scene, noise, 401 × 401 samples, and closing during a cut. `main` refused each of these |
| Memory | what a cut asks for is enough: 0.33 GB asked and 0.27 GB used for 401 × 401 samples, 0.82 and 0.58 GB for 801 × 401 |

## Tests

| | Linux | Windows |
| --- | --- | --- |
| Test files | 106 of 106, with 1,243 tests | 92 of 92 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| The scripts above | all right, apart from the weaker cuts named below | the same |
| Random use of GRIM | 1,978 actions on the Plotting tab, no error | 7,516 actions in all tabs and 4,294 on the Plotting tab, no error |

## Good to know

- **A sector above 90° with a narrow band** (0.8 to 2.4 GHz) can give a weaker cut: four of 38 random ones were off by −13 to −18 dB. Before, GRIM refused nearly all cuts of this kind.
- **With an entered scene that holds every target**, a cut was a little better before: −28 dB in the middle 60% of the sweep (median of 20 random cuts), now −27 dB, and −20 dB in the rest, now −14 dB.
