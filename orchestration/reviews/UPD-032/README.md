# Review of UPD-032: smaller steps toward sharp corners (GHOST 2-D)

Next to a sharp corner, an open end or a jump of the impedance, each panel is now a fifth of its neighbour instead of half. Every 2-D result on such a body changes a little.
The owner agreed to the change on 2026-12-24; the answers are in the record of the session that submitted it.

**Result: merged on 2026-12-24, as `6af4e10e`.** The gain is real, and every body that `main` solved still gets its result. The sections after the next one are the earlier reviews, of `f675aa62` and `1806ba65`.

## The merged version 6af4e10e

- **A layer that ends where the impedance beside it changes: solved.** Its meshes are the same as with my tried patch in all 774 cases that I compared. On the merged tree `more_layers.py` with 16 such bodies refuses none, with the condition numbers of `main` and errors of 0.03 to 0.97 times those of `main`.
- **All tests** pass on the merged tree, 70 of 70 files on Linux and on Windows, GHOST's own tests on Windows as well. `contacts.py` gives the same picture on Windows.
- **Recorded results:** 2,292 as before, 37 changed by at most 0.4 percent of the peak, all of them 2-D bodies with corners or open ends and one field of a wing built from them. Two tests hold new reference values for this reason. The new ones are closer to converged meshes.

## The revision f675aa62

- **Metal that meets a layer: solved, and better than my patch.** Every body of `contacts.py` that `main` solves gets its result, and the automatic mode is 3 to 230 times more accurate there than on `main`, except on the box coated
  all around with lossy absorber, where VV gets slightly worse (6.3e-5 to 9.3e-5) and HH better (4.5e-5 to 1.7e-5).
- **Tapers: solved.** Over the 19 bodies of `tapers.py` the error is 0.43 times that of `main` on average, at most 1.01 times. Of 200 short cards 11 are refused instead of 38, none that `main` solves.
- Everything else has the same mesh as in `1806ba65`: compared on 180 cases, among them all example files, each with linear and with higher-order elements.
- Linux: 65 of 66 files, the other one is the known hint about PySide6 with Python 3.11. Windows: all. Recorded results: 2,291 identical, 37 changed by at most 0.4 percent of the peak.

**Left: a layer that ends where the impedance of the metal beside it changes.** `more_layers.py` tries 13 kinds of bodies with random sizes and materials. With the revision, 7 of 32 bodies of two kinds get no result, although `main`
solves them. The other 172 bodies, of 11 kinds, are fine. A simple example at 3 GHz: a metal slab of 40 x 10 mm, on it a layer of 5 mm from 10 to 30 mm (eps 5-0.1j, mu 5-1j), and 200 ohm on the metal left and right of it:

| | `main` | f675aa62 | with `layer_end_jump.diff` |
|---|---|---|---|
| Condition number | 4.3e4 | **no result**, 1.4e6 | 5.2e4 |

The reason: a square end of a layer on flat metal has no singularity of its own, so `_sharp_vertices` does not mark it as a layer's end. The jump of the impedance is then graded by fifths, also with linear panels. My first patch
had the same gap.

`layer_end_jump.diff` (applies to f675aa62) remembers these ends and treats a jump there as a layer's end. All 32 bodies are solved, with the condition numbers of `main`, and so are 81 others of all kinds. The meshes of the 180 cases stay
the same, and the tests of the corner meshing pass. Against hand-graded cubic elements the error on 17 of these bodies is 0.03 to 1.08 times that of `main`. Fifths would be up to 20 times better still, but there the condition limit stands in
the way, also with the corrected estimate for coated bodies.

## Closer to the truth? An independent solution says yes

`metal_reference.py` solves metal polygons without any code of GHOST: another integral equation, of the second kind, on nodes that crowd at every corner. It meets the exact round cylinder, satisfies reciprocity to 1e-10 and
conservation of energy to nine digits. The eight shapes are not in the author's study. Largest error of the field, relative to the peak, over 180 angles in both polarizations:

| Shape | Linear pair, `main` | with UPD-032 | Automatic, `main` | with UPD-032 |
|---|---|---|---|---|
| Kite, 3.1 GHz | 4.9e-5 | 2.6e-5 | 1.3e-4 | 1.3e-5 |
| Arrowhead, 2.9 GHz | 1.1e-4 | 6.0e-5 | 3.9e-4 | 5.9e-5 |
| Wedge of 6 degrees, 3.3 GHz | 7.7e-5 | 4.0e-5 | 2.4e-4 | 3.2e-5 |
| Plate, 4 mm, 3.4 GHz | 3.9e-5 | 1.9e-5 | 3.9e-5 | 1.9e-5 |
| T beam, 3.2 GHz | 9.6e-5 | 5.5e-5 | 1.0e-4 | 3.4e-6 |
| Step, 2.7 GHz | 8.9e-5 | 4.7e-5 | 8.9e-5 | 4.7e-5 |
| Wing section with a blunt edge, 2.6 GHz | 2.9e-5 | 1.4e-5 | 2.9e-5 | 1.4e-5 |
| 14 x 9 inches, 7.3 GHz | 6.2e-5 | 3.4e-5 | 4.6e-5 | 2.5e-6 |

The largest error within 40 dB of the peak goes from 0.081 to 0.020 dB in the automatic mode. HH alone gets slightly worse for linear panels on the arrowhead and the wedge, by at most 0.007 dB. All runs stay certified.
As a side result, GHOST itself agrees with a solution that shares nothing with it.

GHOST's example geometries at their natural size (`material_examples.py`, in metres at 1 GHz, against cubic elements at 40 per wavelength): the error is halved on average, and by six for two dielectrics side by side. Impedance
coatings are better in VV and slightly worse in HH, by at most 3e-4 of the peak.

## Metal that meets a dielectric or magnetic layer

The smaller panels raise the condition number where a layer ends on metal: an absorber wedge, a flush layer, a trailing edge of absorber. GHOST refuses more than 1e6. The second review found this, and `contacts.py` confirms it.
Condition number and unknowns in the automatic mode:

| | `main` | UPD-032 | with `tried_fixes.diff` |
|---|---|---|---|
| Six absorber wedges on metal, mu 5-1j, 3 GHz | 3.9e3, 1,912 | **no result**: 1.06e6, also with the linear pair | 4.4e3, 1,900 |
| Ferrite layer, 6 mm, 0.5 GHz | 1.7e3, 394 | 2.6e5, **falls back** to 1,103 linear unknowns | 2.8e3, 415 |
| Trailing edge of ferrite, 0.8 GHz | 8.0e3, 904 | 9.9e5, **falls back** to 2,529, 19 s instead of 4 | 7.6e3, 931 |
| Trailing edge of lossy absorber, 3 GHz | 4.5e3, 736 | 9.7e5, 751 | 4.6e3, 754 |
| Iron-filled layer, 6 mm, 3 GHz | 1.5e3, 478 | 8.5e5, 556 | 2.4e3, 487 |
| Trailing edge of glass, 4 GHz | 4.5e3, 460 | 8.3e4, 442 | 4.4e3, 508 |

In the second review 11 of 75 layered cases lost the higher-order elements that `main` accepts, all with |mu| of 5 or more, or eps 10. The submission names at most 7.9e4 on fixed meshes; the linear pair reaches 9.9e5 here.

The patch halves the panels there, as `main` does and as UPD-032 already does for sheets. It gives up a part of the gain at these contacts: the largest error of the iron-filled layer is 2.0e-4 of the peak on `main`,
5e-7 with UPD-032 and 1.5e-4 with the patch. A ratio in between, or a limit for the smallest panel, may keep more of it.

Without such a contact there is no problem. For a metal box coated all around with lossy absorber the error falls from 1.8e-4 to 5.9e-5 with linear panels. Where two dielectrics meet, HH gets up to three times worse, but stays
within 2e-5 of the peak.

`main` itself refuses many coated bodies, although their results are right. That is a separate point: [coated bodies](../coated_bodies/README.md).

## Tapered impedances

A tapered law is sampled once per panel, at its centre. Next to a corner the first panels now span a factor of five of a law that starts near zero, instead of two. `tapers.py`, automatic mode:

| | `main` | UPD-032 | with `tried_fixes.diff` |
|---|---|---|---|
| Metal plate of 4 wavelengths, whose rear third goes linearly from 0.1 to 377 ohm: HH error | 5.5e-4, 0.14 dB | **1.6e-3, 0.35 dB** | 6.4e-4, 0.16 dB |
| The same plate, 16 wavelengths: HH error | 1.3e-4, 0.04 dB | **3.8e-4, 0.13 dB** | 1.5e-4, 0.05 dB |
| Card of 1 wavelength, 0.1 to 1000 ohm: HH error | 5.2e-3, 0.24 dB | **7.1e-3, 0.51 dB** | 3.3e-3, 0.15 dB |
| Card of 10 wavelengths, 0.1 to 1500 ohm: HH error | 1.4e-4, 0.02 dB | 2.3e-4, 0.03 dB | 1.1e-4, 0.02 dB |
| VV error of these four | 1.1e-4, 3.1e-5, 8.9e-4, 1.5e-4 | 6.5e-5, 1.4e-5, 5.6e-4, 8.0e-5 | 6.2e-5, 1.4e-5, 3.5e-4, 2.5e-5 |
| Certified runs refused, 200 cards of 0.02 to 3 wavelengths | 38 | 16 | 11 |

The first number is relative to the peak, the second the largest error in dB within 40 dB of the peak.

With constant impedances on the same shapes the error falls to a third, so the taper is the reason. Exponential tapers are fine. The patch puts two panels into each step, on tapered segments only, and costs 8 to 12 unknowns.

## Tests

- Linux: 64 of 65 test files and area checks (the other one is the known hint about PySide6 with Python 3.11 there), 589 tests, 9 of them new. Windows: all, also the GHOST folder alone.
- Recorded results: 2,290 identical, 37 changed, by at most 0.35 percent of the peak (the examples with a taper).
- With `tried_fixes.diff`, 24 of 25 test files of the 2-D solver pass. The stored airfoil values in `test_twod_geometries` need renewing once more, because that body has such contacts.

The second review also compared 15 shapes of its own with two hand-graded references: error 0.65 of `main` for the certified linear pair and 0.50 for the automatic mode, no new steps in frequency sweeps, bodies of revolution
identical to the bit. A saw with 30 teeth needs 1,245 unknowns instead of 675; that is fine.
