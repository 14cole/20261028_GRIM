# UPD-182: Mask Cut works on Composite images too

- **Version:** `37a8704b`, from the Plotting session: `b3972fab` and the message that this review asked for. The owner asked for the update: they find a gap in the Composite and want to draw around it there.

**State: approved.** The cuts are right wherever the azimuth and frequency steps support the place. Farther out, Mask Cut now says that they read too low, and how to cut the place right.

## What is new

1. **Mask Cut takes a Composite like an ISAR image:** draw, **Finish Cut** or **Create comparison set**, **Save Mask**, **Load Mask**. The Composite shows magnitudes only, but the cut separates the measured samples of all azimuths of the panel, which have their phase. The new dataset is plotted as Composite again.
2. **The same boundary gives the same cut on both.** A mask that was saved on the Composite can be loaded on ISAR, which is turned to its own look, and the other way around.
3. **Two faults are corrected**, which `main` has on ISAR as well:
   - A cut of data in body axes (GHOST, SENTRi, Assembly) listed its azimuths backward, so **Coherent +** and **Coherent −** with the source were refused.
   - With only one of **Flip X** and **Flip Y** on, a saved mask was loaded beside its place on an image that looks from another side. A mask that was saved from such an image, away from azimuth 0°, has to be drawn again.

4. **A message says when a mask lies too far out** for the azimuth or frequency steps, as soon as the boundary is drawn, changed, or loaded, on Composite and on ISAR: "The azimuth steps support only 56.4 in to the side of the center. Part of the mask lies farther out at some azimuths, where Include reads too low. Plot only the other azimuths to cut it right." The guide explains it. Inside the limits there is no message.

ISAR images, Composites, and cuts on ISAR are the same as before.

## A mask beyond what the azimuth steps support

Every look supports places up to `c / (4 f da)` across its line of sight, with the azimuth step `da` in radians. At 10 GHz that is 17 in to each side with steps of 1°, and 68 in with steps of 0.25°. ISAR shows only the area that all looks support. A Composite shows more: a place far ahead of the center is seen well by the looks from the nose and the tail, so it stands there clearly and at its true level. A cut fits all azimuths together, though, and reads such a place too low.

[beyond.py](beyond.py) measures it with a target of 0 dB at every azimuth, straight ahead of the center, in a full circle with steps of 1° from 2 to 3 GHz. These support 1.43 m.

| Target ahead, in supported distances | On the Composite | Include from 0° | from 30° | from 60° | from 90° |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.6 | 0.0 dB | 0.0 | −0.1 | −0.1 | 0.1 |
| 0.9 | 0.0 dB | 0.0 | −0.1 | −0.1 | −0.4 |
| 1.05 | 0.0 dB | 0.0 | −0.1 | −0.3 | −1.3 |
| 1.2 | 0.0 dB | −0.1 | −0.2 | −1.1 | −4.3 |
| 1.5 | 0.0 dB | −1.1 | −1.7 | −8.2 | −27.4 |
| 2 | 0.0 dB | −12.4 | −9.5 | −26.1 | −50.6 |

At 1.5 times the distance the cut still looks right when it is plotted as Composite again, because the best look decides there. Over azimuth it is wrong.

A cut from only those azimuths that support the place is right at any distance: at 1.05 to 2 times the distance it stays within 0.6 dB in the middle of the sector. That is what the new message advises.

**[notes.py](notes.py)** compares the message with the law of the field alone: random sweeps with missing looks, elevations, both kinds of axes, units, and flips, and random masks from the center to 1.8 times the limits.

- 400 random masks, on Composite and on ISAR: the message comes exactly when some look does not support the whole mask, names the right distance, and gives its advice only if some azimuths do support it.
- 100 cuts of only the advised azimuths read as well as the same cut at the center, within 0.5 dB.

## Checked

**[composite_cuts.py](composite_cuts.py)** makes random targets and random masks of three to six corners. Every scene has its own axes, time convention, unit, flips, elevation, and order of the azimuths. The field of every target is exact, so the samples that a cut must hold are known.

- 146 random cuts on Composite, on Linux: the error of Include is −28 dB in the median and −18.5 dB at worst, in the middle of the sector and the band. In sweeps with missing azimuths it can be −16.6 dB, as on ISAR in `main`.
- The mask saved on the Composite gives the same cut on ISAR, and on ISAR of another part of the sweep, which looks from another side. The loaded boundary stands where it was drawn, to the last digit.
- With the image formed, every target stands on the Composite where the check expects it, at its level within 0.1 dB.
- The two faults of `main` are repeated there with [the same script](composite_cuts.py) and gone here: azimuths backward in every cut with body axes, and saved masks 0.17 to 1.85 m beside their place with one flip.

**[same_cuts.py](same_cuts.py)** compares cuts on ISAR images with the version before, for all four methods: 52 of 52 are identical, value for value.

**[in_window.py](in_window.py)** uses the real window with the mouse: polygon and rectangle, inches, feet, and meters, flips, plain and body axes, Include and Exclude, **Coherent +** and **−** with the source, two panels, a frame of a sweep, another plot during a cut, and a change of the theme. A full circle of 1,440 by 401 samples is cut in about 50 s here, with 2.1 GB; the window answers within 0.4 s meanwhile, and closing Mask Cut stops the cut.

## Tests

For the first version, `b3972fab`, on `main` 29f44f14:

| | Linux | Windows |
| --- | --- | --- |
| Test files | 93 of 93, with 1,250 tests, 3 of them new | 93 of 93 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against `main` | 2,307 identical; 1 changed, a mask loaded with one flip | |
| The scripts above, without `notes.py` and the part `beyond` | right | right on Windows Server 2022 and 2025, at 100, 125, and 150 percent |
| Random use of GRIM | 3,353 actions, no error | 12,688 actions, no error |

For the version with the message, `37a8704b`:

- **Linux and Windows, all tests and checks:** together with UPD-183 to 185, in the table of [UPD-185](../UPD-185/README.md).
- **Windows, before UPD-185 was there:** 93 of 93 test files, 14 of 14 checks, 8,904 random actions without an error.
- **The scripts above on Windows Server 2022 and 2025:** right. Five lines of each run said "WRONG" because two limits in my scripts were too strict for sweeps with missing azimuths. I corrected the limits and repeated the same cases. The largest deviation, −16.4 dB, is the same on ISAR in `main`.

The new tests fail on the version before, and also pass on a system without fonts and at a normal screen resolution.
