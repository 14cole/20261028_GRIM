# UPD-070: azimuth counts in the axes of the mesh, as in SENTRi

Commit `497b4a0a` of the Assembly session. The PO Solver tab counted azimuth from the nose. Now it is phi of the mesh's own axes, 0 at +x and 90 at +y, with nothing to choose. A PO file and a SENTRi file of the same mesh can be compared as they are. The result records where the nose is for Assembly, so older files keep their meaning.

**State: right, with one small fault. A correction is proposed (`tried_nose.diff`).**

## The fault

Solve a body, shift its azimuth in Plotting by 30 and then by -30, save it, and use it as the body in Assembly. The levels are the solver's again, but the shift has dropped the record of the nose. Assembly takes the nose at 0 in place of 90 without a word, and all parts stand 90 degrees off. With `tried_nose.diff` it takes the solver's record whenever the levels are the solver's.

## How it was checked

| Part of `azimuth_axes.py CHECKOUT` | What it does | Result |
|---|---|---|
| `sentri` | A lopsided metal body in a skew position, solved full-wave by my own solver in the axes of the mesh, written as a SENTRi table and read by Plotting | At the same azimuths the PO file is alike to 0.94 (VV, +0.6 dB), 0.96 (HH, +0.4 dB) and 0.63 (VH, -3.6 dB). Turned by quarters or mirrored: 0.42 at most |
| `rays` | The rays of the tab's 3-D view | They start where that azimuth and elevation point |
| `plotting` | A prism with three different sides through 40 operations of Plotting, then into Assembly | With the correction, Assembly finds the nose each time, says that it takes 0 for granted, or refuses the file |
| `assembly` | A point on the right side of a box | Phase and shadow follow from the axes of the mesh |

The 3-D view of the tab names the axes X, Y and Z only. Assembly keeps "X right / Y nose / Z up".

Good to know for a difference between the two solvers in Plotting: a SENTRi file has azimuths from 0 to 360, a PO file from -180 to 180. Use Wrap on one of them first, because Align matches the plain numbers.
