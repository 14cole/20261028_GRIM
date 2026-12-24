# Review of UPD-032: smaller steps toward sharp corners (GHOST 2-D)

Next to a sharp corner, an open end or a jump of the impedance, each panel is now a fifth of its neighbour instead of half. Every 2-D result on such a body changes a little.
The owner agreed to the change on 2026-12-24; the answers are in the record of the session that submitted it.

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

## Tapered impedances

A tapered law is sampled once per panel, at its centre. Next to a corner the first panels now span a factor of five of a law that starts near zero, instead of two. `tapers.py`, automatic mode:

| | `main` | UPD-032 | with `tried_fix_tapers.diff` |
|---|---|---|---|
| Metal plate, 16 wavelengths, whose rear third goes linearly from 0.1 to 377 ohm: HH error | 1.3e-4 | **3.8e-4** | 1.5e-4 |
| The same, largest error within 40 dB of the peak | 0.040 dB | **0.134 dB** | 0.049 dB |
| The same plate, 4 wavelengths: HH error | 5.5e-4 | **1.6e-3** | 6.4e-4 |
| Card of 10 wavelengths, 0.1 to 1500 ohm: HH / VV error | 1.4e-4 / 1.5e-4 | 2.3e-4 / 8.0e-5 | 1.1e-4 / 2.5e-5 |
| Card of 1 wavelength, 0.1 to 1000 ohm: HH / VV error | 5.2e-3 / 8.9e-4 | 7.1e-3 / 5.6e-4 | 3.3e-3 / 3.5e-4 |
| Certified runs refused, 200 cards of 0.02 to 3 wavelengths | 38 | 16 | 11 |

With constant impedances on the same shapes the error falls to a third, so the taper is the reason. Exponential tapers are fine. The patch puts two panels into each step, on tapered segments only, and costs 8 to 12 unknowns.

## Tests

- Linux: 64 of 65 test files and area checks (the other one is the known hint about PySide6 with Python 3.11 there), 589 tests, 9 of them new. Windows: all, also the GHOST folder alone.
- Recorded results: 2,290 identical, 37 changed, by at most 0.35 percent of the peak (the examples with a taper).
