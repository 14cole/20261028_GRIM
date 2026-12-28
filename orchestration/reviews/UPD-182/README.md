# UPD-182: Mask Cut works on Composite images too

- **Version:** `b3972fab`, from the Plotting session. The owner asked for it: they find a gap in the Composite and want to draw around it there.

**State: changes requested.** The cuts are right wherever the azimuth steps support the place. Farther out they read too low without a word: see [the open point](#open-a-mask-beyond-what-the-azimuth-steps-support).

## What is new

1. **Mask Cut takes a Composite like an ISAR image:** draw, **Finish Cut** or **Create comparison set**, **Save Mask**, **Load Mask**. The Composite shows magnitudes only, but the cut separates the measured samples of all azimuths of the panel, which have their phase. The new dataset is plotted as Composite again.
2. **The same boundary gives the same cut on both.** A mask that was saved on the Composite can be loaded on ISAR, which is turned to its own look, and the other way around.
3. **Two faults are corrected**, which `main` has on ISAR as well:
   - A cut of data in body axes (GHOST, SENTRi, Assembly) listed its azimuths backward, so **Coherent +** and **Coherent −** with the source were refused.
   - With only one of **Flip X** and **Flip Y** on, a saved mask was loaded beside its place on an image that looks from another side. A mask that was saved from such an image, away from azimuth 0°, has to be drawn again.

ISAR images, Composites, and cuts on ISAR are the same as before.

## Open: a mask beyond what the azimuth steps support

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

A cut from only those azimuths that support the place is right at any distance: at 1.05 to 2 times the distance it stays within 0.6 dB in the middle of the sector.

**Asked for:** Mask Cut says so in its message line when a drawn or loaded mask reaches beyond the supported area, as it does today for a mask that is loaded on ISAR, and the guide says what to do. The test for the area is already in `isar/support.py`. Not asked for: a general note about azimuth steps.

## Checked

**[composite_cuts.py](composite_cuts.py)** makes random targets and random masks of three to six corners. Every scene has its own axes, time convention, unit, flips, elevation, and order of the azimuths. The field of every target is exact, so the samples that a cut must hold are known.

- 146 random cuts on Composite, on Linux: the error of Include is −28 dB in the median and −18.5 dB at worst, in the middle of the sector and the band. The worst ones have a gap in the azimuths or noise.
- The mask saved on the Composite gives the same cut on ISAR, and on ISAR of another part of the sweep, which looks from another side. The loaded boundary stands where it was drawn, to the last digit.
- With the image formed, every target stands on the Composite where the check expects it, at its level within 0.1 dB.
- The two faults of `main` are repeated there with [the same script](composite_cuts.py) and gone here: azimuths backward in every cut with body axes, and saved masks 0.17 to 1.85 m beside their place with one flip.

**[same_cuts.py](same_cuts.py)** compares cuts on ISAR images with the version before, for all four methods: 52 of 52 are identical, value for value.

**[in_window.py](in_window.py)** uses the real window with the mouse: polygon and rectangle, inches, feet, and meters, flips, plain and body axes, Include and Exclude, **Coherent +** and **−** with the source, two panels, a frame of a sweep, another plot during a cut, and a change of the theme. A full circle of 1,440 by 401 samples is cut in about 50 s here, with 2.1 GB; the window answers within 0.4 s meanwhile, and closing Mask Cut stops the cut.

## Tests

For `b3972fab` on `main` 29f44f14:

| | Linux | Windows |
| --- | --- | --- |
| Test files | 93 of 93, with 1,250 tests, 3 of them new | 93 of 93 |
| Checks of every tab | 14 of 14 | 14 of 14 |
| Recorded results against `main` | 2,307 identical; 1 changed, a mask loaded with one flip | |
| The scripts above | right | right on Windows Server 2022 and 2025, at 100, 125, and 150 percent |
| Random use of GRIM | 3,353 actions, no error | 12,688 actions, no error |

The new tests fail on the version before, and also pass on a system without fonts and at a normal screen resolution.
