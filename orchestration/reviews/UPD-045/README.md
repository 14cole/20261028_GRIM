# UPD-045: the body estimate also counts what bounces between surfaces

**Right in the main, and a clear gain.** Against a full-wave solver that shares nothing with GRIM, the level into corners comes from up to 23 dB too low to within about 3 dB. Three faults need a correction first, all with a tried remedy in [`tried_fixes.diff`](tried_fixes.diff). The guide needs four sentences more.

**After the revision `2446c8b8`** (sent before this review arrived): the shallow ridges are right now, and so are sheets with the same triangles on both sides. Still open are sheets with other triangles on the back, the double foci and Cancel. [`../UPD-053/tried_fixes.diff`](../UPD-053/tried_fixes.diff) has the remedies for the newest
commit `e429884f`; with it `bounce_cases.py CHECKOUT dish,sheets,ridge,cancel` ends with ALL RIGHT.

## Against a full-wave solution

`corner_bodies.py CHECKOUT` compares closed metal bodies of 2 to 5 wavelengths, turned to a skew position, with my own solver (`../UPD-042_043/full_wave_box.py`). Error of the average level for looks into the corner, VV/HH/VH:

| Body | One bounce (UPD-043) | Up to six |
|---|---|---|
| Step | -5.1 / -8.4 / -20.8 dB | -0.1 / -1.0 / +0.3 dB |
| Three faces | -10.4 / -17.8 / -23.4 dB | +2.1 / -3.1 / +0.8 dB |
| Channel | +1.3 / -4.1 / -12.0 dB | -0.2 / -1.8 / -2.9 dB |
| Duct, as deep as wide | -6.8 / -5.9 / -16.3 dB | -2.9 / -2.9 / -2.3 dB |
| Small aircraft | -3.5 / -1.1 / -15.2 dB | -1.4 / -1.4 / -6.6 dB |

Over all looks it is at most 4 dB off, and the phases fit.

## To correct

An independent reviewer read and tested the update without knowing my results. I checked each of their findings with cases of my own, `bounce_cases.py CHECKOUT [CASE,CASE]`:

1. **Sheets without thickness that are drawn on both sides** (`sheets`). With the same triangles on both sides only the side that comes first in the file is kept, so the other one returns nothing: a corner of two such plates is gone, or complete, depending on the order. The message speaks of holes. This
   one is already in UPD-043. With other triangles on the back, half of the rays end on the back of the sheet that they hit, and the corner reads 4 to 6 dB low, without any message.
2. **Two foci at the same place** (`dish`). Behind a round dish both foci coincide. Rounding then makes the root imaginary in `_roots_within`, and 5 to 17 % of the tubes count none instead of two, which turns their phase around. The level drops by 1.6 to 2.5 dB when the mesh points don't stand in
   rows. A brute-force double integral agrees with the regular mesh.
3. **Cancel** (`cancel`) isn't looked at while `MeshBody` is prepared. With swept wings drawn as long thin triangles it answered 18 s after the click.

With the patch all three are right, every other drawing that was tried gives the same numbers to the last digit, the table above stays, and the 3 test files of this area pass.

## For the guide

- **Ducts** (`ducts`, exact solution of round bodies): "up to about 5 dB" for a hollow tail holds when it is about as deep as wide. At 2.5 widths deep and 45 to 75 degrees off its axis the estimate is 9 to 10 dB low, at 3 to 5 widths 4 to 13 dB. Thirty bounces instead of six halve that.
- **Shallow ridges between flat faces** (`ridge`): faces that meet at less than 30 degrees are taken for curved skin. A corner with a ridge of 20 degrees in one plate reads 1.8 dB low with 2 triangles a face and is right with 512. The message to export with a finer tolerance can't help there, since flat faces
  don't get finer.
- **Time** (`thin`): wings drawn as one strip of long thin triangles from root to tip take 5 times as long as the same surface in short ones with 60 facets around the wing, and 16 times with 160 (8 minutes instead of 30 s for 360 looks on 4 cores). They yield five times as many tubes, and each ray meets
  six times as many boxes. Tighter boxes in the tree didn't help, I tried that.
- **Parts that overlap with flush faces**: what lies in one plane twice counts twice, up to 6 dB for that face. The parts have to be joined into one solid before the export. The first bounce does this too.

## What held up

Turning, moving, mirroring, scaling and splitting the triangles; the order of triangles and corners; a corner turned about the look, with its cross-pol and sign; curved mirrors against a double integral; a ball above a plate against its mirror image; small gaps, open roots, bodies drawn inward or twice;
one and four workers give identical numbers; an estimate from before reads as "one bounce" and unchanged; memory below 400 MB for a worker.

Not checked: more than 130,000 triangles, a run with 2,000 looks.
