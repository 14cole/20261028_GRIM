# UPD-182: Mask Cut works on Composite images too

- **Version:** `b3972fab`, from the Plotting session. The owner asked for it: they find a gap in the Composite and want to draw around it there.

**State: in review.**

## What is new

1. **Mask Cut takes a Composite like an ISAR image:** draw, **Finish Cut** or **Create comparison set**, **Save Mask**, **Load Mask**. The Composite shows magnitudes only, but the cut separates the measured samples of all azimuths of the panel, which have their phase. The new dataset is plotted as Composite again.
2. **The same boundary gives the same cut on both.** A mask that was saved on the Composite can be loaded on ISAR, which is turned to its own look, and the other way around.
3. **Two faults are corrected**, which `main` has on ISAR as well:
   - A cut of data in body axes (GHOST, SENTRi, Assembly) listed its azimuths backward, so **Coherent +** and **Coherent −** with the source were refused.
   - With only one of **Flip X** and **Flip Y** on, a saved mask was loaded beside its place on an image that looks from another side. A mask that was saved from such an image, away from azimuth 0°, has to be drawn again.

ISAR images, Composites and the cuts themselves are the same as before.

## Checked

**[composite_cuts.py](composite_cuts.py)** makes random targets and random masks of three to six corners. Every scene has its own axes, time convention, unit, flips, elevation, and order of the azimuths. The field of every target is exact, so the samples that a cut must hold are known.

TODO

**[in_window.py](in_window.py)** uses the real window with the mouse:

TODO

## Tests

| | Linux | Windows |
| --- | --- | --- |
| Test files | TODO | TODO |
| Checks of every tab | TODO | TODO |
| Recorded results against the version before | TODO | |
| The scripts above | TODO | TODO |
| Random use of GRIM | TODO | TODO |
