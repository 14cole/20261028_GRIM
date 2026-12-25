# Corner grading for linear, quadratic and cubic elements

A study of GHOST's 2-D meshes at sharp corners. The rules are replaced inside the study's own process only.

**Status: GHOST now uses the result**, with other rules [where a layer ends on metal](#where-a-layer-ends-on-metal) and on [tapered impedances](#tapered-impedances). The section [What GHOST does now](#what-ghost-does-now) describes the change and its validation. The other sections were written before the change, so "today" there means the older grading.

## Answer

**GHOST's corner panels shrink too slowly.** Next to a sharp corner, each panel is half the size of its neighbour. Making it a fifth of the size, with the same number of panels, costs nothing and lowers the error:

| Elements, per wavelength | Error, 1/5 instead of 1/2, same unknowns | Error with one more panel at each corner end | Largest error of all shapes, before → after → with one more |
|---|---|---|---|
| Linear, 20 | 0.51 × | 0.47 × | 8.3e-4 → 3.3e-4 → 3.2e-4 |
| Quadratic, 5 | 0.34 × | 0.26 × | 1.7e-3 → 4.6e-4 → 3.2e-4 |
| Cubic, 4 | 0.10 × | 0.03 × | 8.8e-4 → 2.3e-4 → 2.5e-5 |

**The automatic mode, GHOST's default for certified runs, does not use the corner rule at all.** It has a weaker one of its own. Giving it the corner rule, with the ratio 1/5 and one more element at each corner end, lowers its largest error from 3.2e-4 to 5.8e-5, with 5% fewer unknowns and 12–24% less time on average (two runs).

Errors are the largest difference of the complex field over all angles, relative to the peak. The factors are geometric means over 18 shapes with corners at 1 GHz, a few wavelengths across.

## What was tried

The shapes cover open metal and resistive edges, metal corners from 5 to 135 degrees, an inner corner, a cavity, impedance corners, changes from metal to impedance on a curve and at a corner, dielectric corners (permittivity 3 and 10), a coated square, a dielectric in a dielectric, and a dielectric block on metal. Every solve uses Dense, 180 angles and both polarizations.

**How far to trust the references.** Two very deeply graded meshes, cubic at 12 and quadratic at 24 panels per wavelength, agree to 5e-7 or better on every graded shape. The metal strip also has an exact solution (Mathieu functions, `strip.py`), and GHOST's deep mesh matches it to 6e-7.

### Ratio, at today's number of panels

Error relative to today, same unknowns:

| Ratio | Linear, 20 | Quadratic, 5 | Cubic, 4 |
|---|---|---|---|
| 0.5 (today) | 1 | 1 | 1 |
| 0.35 | 0.58 | 0.50 | 0.38 |
| 0.25 | **0.50** | 0.36 | 0.15 |
| **0.2** | 0.51 | **0.34** | 0.10 |
| 0.15 | 0.57 | 0.36 | **0.08** |
| 0.1 | 0.77 | 0.43 | 0.09 |

- **0.2 is close to the best for all three orders**, so one value is enough.
- **Adding panels at the ratio 0.5 costs more for the same gain.** Twice as many halvings give 0.39, 0.32 and 0.15, for 6%, 19% and 22% more unknowns.
- **The number of panels need not depend on the element order.** A rule that does is much more accurate for cubic elements (about 0.01), but far below any error that matters, for 48% to 112% more unknowns.
- **The gain holds from 0.1 to 3 GHz**, and is larger for electrically small bodies. This was checked at the ratio 0.25 on four to six shapes.
- **No shape gets clearly worse.** The dielectric square loses up to 14%. Its small corner error happens to cancel part of the smooth error today.
- **The condition number stays far below GHOST's limit of 1e6.** Of the shapes checked, the 30-degree metal wedge rises most, from 180 to 600. The dielectric bodies do not change.
- **Very unequal neighbours do not spoil the integrals.** Deep meshes with the ratios 0.5 and 0.2 agree to 1e-6.

### Larger bodies

| Body | Elements | Worst angle, today → 0.2 | Largest error, today → 0.2 |
|---|---|---|---|
| Open 2 m cavity, 6 GHz | Linear, 20 | 0.088 → 0.054 dB | 1.9e-4 → 2.0e-4 |
| | Quadratic, 7 | 0.061 → 0.015 dB | 5.7e-5 → 6.0e-5 |
| | Cubic, 4 | 0.045 → 0.004 dB | 2.6e-5 → 6.8e-6 |
| Coated airfoil, 2 GHz | Linear, 20 | 0.0026 → 0.0012 dB | 6.9e-6 → 4.9e-6 |
| | Cubic, 4 | 0.0012 → 0.0002 dB | 7.1e-6 → 1.4e-6 |
| Smooth kite, 6 GHz | all | no change | no change |

On a large body most of the error near the peak comes from the smooth surfaces, and grading cannot change that. The gain is then at the weak angles. Compressed solves these meshes as well as today's: on the cavity it agrees with Dense to 3e-12 or better, with at most 3 MiB more memory per polarization for each stored part.

## The automatic mode

On bodies of 512 linear panels or more it solves with quadratic elements and checks with cubic ones on the same coarse mesh. `_build_panels` skips the corner rule there. Instead, `panel_parameters` stretches the elements toward every corner, open end and junction (by the power 1.7), whether the field is singular there or not. So the elements that need the finest corners get the coarsest ones.

The study changes two expressions in `_build_panels`: the corner rule stays on, and the stretching goes. On 14 of 17 shapes, enlarged to that size, the automatic mode keeps its higher-order elements. The other three, plain dielectrics, are solved with linear ones and gain from the ratio alone.

| Automatic mode | Error | Largest error | Unknowns | Time |
|---|---|---|---|---|
| Today | 1 | 3.2e-4 | 1 | 1 |
| Corner rule, ratio 0.5 | 1.9 × | 7.6e-4 | 0.96 | 0.8 |
| Corner rule, ratio 0.2 | 0.38 × | 2.1e-4 | 0.96 | 0.8 |
| **Corner rule, ratio 0.2, one more element** | **0.22 ×** | **5.8e-5** | **0.95** | **0.8–0.9** |

- **Both changes are needed.** The corner rule at today's ratio is worse than what the automatic mode has now.
- **12 of the 14 shapes improve.** The strip (7e-6 → 6e-5) and the octagon (1.8e-5 → 2.7e-5) get worse, with 50% and 30% fewer unknowns. Both stay under the new largest error.
- On larger bodies the error falls from 1.7e-5 to 4.9e-6 (cavity, 6 GHz), 9.6e-5 to 6.7e-6 (10 GHz) and 4.3e-5 to 1.5e-5 (airfoil), with 4% fewer to 3% more unknowns. The time falls about 20% on the cavity; on the airfoil it rose by 1.6 s in 10, measured once.
- **Grading every junction, singular or not, was tried and rejected.** At the contact of a dielectric block with metal the field is smooth, and small elements there raised the condition number to 1e6. GHOST then refused the result and fell back to linear elements, ten times slower. The corner rule computes the strength of each singularity and leaves such contacts alone.

## What the certificate says

Every certified result was well inside GHOST's limits. The certificate also reports an estimate of the remaining error, and **where metal meets an impedance that estimate can be too low**: the true error was up to 1.5 times the estimate, at errors near 2e-4. The meshes that are compared share nearly the same corner panels, so the comparison probably sees little of the corner's error. With the ratio 0.2 the true error was at most about half the estimate, on all shapes and bodies.

## Recommendation

1. **Change the ratio from 0.5 to 0.2.** It is one constant, `JUNCTION_GRADING_RATIO` in `ghost_backend/twod/geometry.py`, with three conditions:
   - `_sharp_grading_levels` limits the smallest panel to 1e-7 m by counting halvings. With another ratio that limit must be counted in steps of the ratio, or panels can become too small.
   - **Contacts between sheets and dielectrics must keep 0.5.** Their three-mesh study removes three and six halvings and extrapolates. The study refuses such contacts, so nothing here applies to them.
   - Bodies of revolution have their own constant and call the same function. They were not studied, and must not change by accident.
2. **Then let the automatic mode use the corner rule**, with one more element at each corner end.
3. Both change every mesh with corners, and so every stored result on such bodies by about the size of today's error. They need the full validation suite and an independent review.

## What GHOST does now

The mesher (`ghost_backend/twod/geometry.py`) follows the recommendation, with one correction to the automatic mode that the validation made necessary.

- **Each corner panel is a fifth of its neighbour**, with the same number of panels. The smallest panel stays at 1e-7 m or more, counted in steps of the ratio.
- **The elements of the automatic mode follow the same rule**, with one more element at each graded end.
- **The older stretching stays where the corner rule adds nothing but the field is not smooth.** None of the study's larger shapes had such a place. Seen from an element of 17 mm, the end of a 5 mm dielectric plate looks regular, so nothing was refined there and the worst angle rose from 0.005 to 0.084 dB. Bends of 16 to 20 degrees, on polygons of 18 and 22 sides, went from 2e-5 to 1.5e-4. With the stretching kept, both are as before.
- **It goes at the inner corners of metal bodies.** The field is smooth there, and stretching only lengthens the elements elsewhere. On the 2 m cavity at 6 GHz it gave an error of 1.1e-4; without it, 4.8e-6.
- **Sheets that end on a dielectric still halve**, or stretch in the automatic mode, and bodies of revolution are unchanged. So is every mesh with the grading option off.
- **Two more places have rules of their own**, described below: the end of a layer on metal, and tapered impedances.

Errors of the application's own meshes, before and after, against the same references:

| Case | Error | Largest error | Worst angle within 40 dB of the peak |
|---|---|---|---|
| Linear, 20 per wavelength, 18 shapes | 0.51 × | 8.3e-4 → 3.3e-4 | 0.108 → 0.043 dB |
| Quadratic, 5 | 0.34 × | 1.7e-3 → 4.6e-4 | 0.174 → 0.049 dB |
| Cubic, 4 | 0.09 × | 8.8e-4 → 2.3e-4 | 0.129 → 0.025 dB |
| Automatic mode, 14 shapes of the study | 0.17 × | 3.2e-4 → 5.7e-5 | 0.091 → 0.014 dB |
| Automatic mode, 14 thin or coated shapes | 0.44 × | 4.7e-4 → 3.8e-4 | 0.020 → 0.008 dB |
| Automatic mode, 9 example geometries and 16 random polygons | 0.22 × | 9.2e-4 → 1.1e-4 | 0.193 → 0.035 dB |

The last row was not used to choose anything. All of these runs stay certified, with 4% fewer unknowns on average in the first two automatic rows and about 9% more in the last. Times are about the same.

- **Some cases get worse, from a very low error.** In the automatic mode the strip and a 2 mm metal plate go from about 6e-6 to 6e-5, with about half the unknowns; the octagon goes from 2e-5 to 3e-5 and one dielectric example from 2e-5 to 4e-5. With linear panels, metal plates of 1 mm or less and a 5 mm dielectric plate go from about 2e-4 to 3e-4. On the metal plates a small corner error used to cancel part of the smooth one.
- **Thin dielectric plates were a weak spot of linear panels before, and still are.** At 1 GHz and 20 panels per wavelength, a 1 mm plate of permittivity 3 has an error of 5e-3, up to 0.5 dB. Its mesh has no graded corner, so this change does not affect it.

### Where a layer ends on metal

The first version took fifths there too, down to 0.1 micrometres. The [review of that version](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-032/README.md) found that this raises the condition number where the layer is strongly magnetic, up to GHOST's limit of 1e6. Some bodies lost their higher-order elements, and one got no result.

- **Linear panels halve there, as before.** Fifths gain nothing with them.
- **The elements of the automatic mode take fifths**, but the smallest one is at least an eighth of what halving would leave.

Largest error of the automatic mode on the review's bodies, against its cubic meshes graded by hand, and the condition number:

| Body | Before | First version | Now |
|---|---|---|---|
| Six absorber wedges, mu 5-1j, 3 GHz | 8.7e-5, 3.9e3 | **no result** | 1.8e-6, 4.9e4 |
| Ferrite layer, 0.5 GHz | 6.2e-4, 1.7e3 | 4.5e-5, 2.6e5, linear | 2.7e-6, 5.7e4 |
| Iron-filled layer, 3 GHz | 2.0e-4, 1.5e3 | 4.7e-7, 8.5e5 | 2.4e-6, 3.2e4 |
| Trailing edge of ferrite, 0.8 GHz | 3.0e-5, 8.0e3 | 9.1e-6, 9.9e5, linear | 2.0e-6, 8.0e4 |
| Trailing edge of lossy absorber, 3 GHz | 5.1e-5, 4.5e3 | 1.2e-6, 9.7e5 | 3.3e-6, 3.2e4 |
| Trailing edge of glass, 4 GHz | 6.6e-5, 4.5e3 | 1.6e-5, 8.3e4 | 1.6e-5, 1.4e4 |

*Linear* means that the automatic mode fell back to linear panels. The two references agree to 6e-6 or better.

`layers.py` runs the automatic mode on 120 more bodies of eight materials:

| | Before | First version | Now |
|---|---|---|---|
| Solved with higher-order elements | 33 | 26 | 33 |
| Solved with linear panels | 86 | 91 | 86 |
| No result | 1 | 3 | 1 |
| Highest condition number at a layer's end | 6e4 | 1e6 | 1.5e5 |

No body is worse off than before. The one without a result is a metal box in ferrite, which GHOST also refused before. Its condition number does not come from the corners.

GHOST's coated airfoil has such ends as well. The first version was refused at 8 and 10 GHz with linear panels (condition numbers 1.2e6 and 1.7e6). Now it is solved, with 7.8e4 and 9.3e4, the same as before the change. In the automatic mode it has 4.8e4 and 5.6e4.

**With fixed quadratic or cubic elements, such an end is as accurate as before and no better.** The mesher does not know their order, so they halve like linear panels.

### Tapered impedances

GHOST samples a tapered law once per panel, at its centre. Next to a corner, a fifth spans a large part of a law that starts near zero. **Three panels now share each fifth there.** Error in HH of a certified run, and the worst angle within 40 dB of the peak:

| Body | Before | First version | Two panels | **Three panels, now** |
|---|---|---|---|---|
| Metal plate, 4 wavelengths, rear third from 0.1 to 377 ohm | 5.5e-4, 0.139 dB | 1.6e-3, 0.349 dB | 6.4e-4, 0.160 dB | 4.7e-4, 0.126 dB |
| The same, 16 wavelengths | 1.3e-4, 0.040 dB | 3.8e-4, 0.134 dB | 1.5e-4, 0.049 dB | 1.1e-4, 0.033 dB |
| Card, 1 wavelength, 0.1 to 1000 ohm | 5.2e-3, 0.237 dB | 7.1e-3, 0.509 dB | 3.3e-3, 0.147 dB | 2.3e-3, 0.172 dB |
| Card, 10 wavelengths, 0.1 to 1500 ohm | 1.4e-4, 0.020 dB | 2.3e-4, 0.033 dB | 1.1e-4, 0.015 dB | 8.2e-5, 0.011 dB |

Over 13 of the review's tapered bodies, the certified error is 0.33 (VV) and 0.74 (HH) times the earlier one on average, and at most 1.01 times. It costs 8 more unknowns at each graded end of a taper. Of the review's 200 cards of 0.02 to 3 wavelengths, GHOST refused 38 before, 16 with the first version and 11 now, and none that it solved before.

## Sides with equal scores

The automatic mode refines the sides with the largest scores until they have 60 % of the sum. On a symmetric body, mirror images have equal scores, up to about 1e-11. GHOST used to take them one by one, so rounding decided which of them was refined: three of the four sides of a metal square, and not the same three with Dense as with Compressed. It now takes every side that ties with the last one (within 0.1 %).

`ties.py` compares the two rules on the 21 shapes at 4 GHz, and on the 12 shapes without a dielectric also at 8 GHz. The error is that of the complex field over the peak, with Dense.

| Shape | Unknowns before | now | Error before | now | Compressed against Dense before | now |
|---|---|---|---|---|---|---|
| Metal, 5 degree edges, 4 GHz | 567 | 612 | 2.4e-6 | 1.3e-6 | 1e-6 | 3e-13 |
| Metal square, 4 GHz | 909 | 984 | 3.9e-6 | 6.2e-7 | 3e-6 | 7e-14 |
| Metal square, 8 GHz | 1734 | 1884 | 3.7e-6 | 2.6e-7 | 2e-13 | 1e-13 |
| Metal L, 4 GHz | 903 | 948 | 5.4e-6 | 1.5e-6 | 4e-13 | 4e-13 |
| Metal L, 8 GHz | 1698 | 1788 | 5.2e-6 | 1.6e-6 | 2e-13 | 3e-13 |
| Open metal cavity, 4 GHz | 1068 | 1143 | 4.0e-6 | 1.2e-6 | 3e-13 | 4e-13 |
| Open metal cavity, 8 GHz | 2010 | 2160 | 5.5e-6 | 1.5e-6 | 3e-13 | 4e-13 |
| Metal octagon, 4 GHz | 837 | 936 | 1.6e-6 | 9.5e-7 | 2e-6 | 3e-13 |
| Metal octagon, 8 GHz | 1569 | 1776 | 2.2e-5 | 3.9e-6 | 2e-5 | 3e-12 |
| Impedance square, 4 GHz | 909 | 984 | 2.0e-6 | 8.0e-7 | 4e-14 | 7e-14 |
| Impedance square, 8 GHz | 1734 | 1884 | 2.2e-6 | 4.0e-7 | 2e-6 | 2e-13 |
| Square, metal to impedance, 4 GHz | 933 | 1008 | 5.0e-6 | 5.0e-6 | 1e-13 | 2e-13 |
| Square, metal to impedance, 8 GHz | 1758 | 1908 | 3.7e-6 | 2.4e-6 | 6e-13 | 4e-13 |
| Circle, metal to impedance, 8 GHz | 1542 | 1548 | 2.7e-6 | 2.6e-6 | 3e-12 | 3e-12 |
| Dielectric square, 4 GHz | 2406 | 2616 | 2.6e-6 | 2.5e-7 | 4e-6 | 2e-12 |

The other 18 runs give the same result as before, bit for bit. Where the mesh changes, up to 13 % more unknowns make the error 1 to 14 times smaller, because the side that was left out dominated it. The field of a symmetric body is now symmetric to 1e-12 instead of 3e-5 (metal octagon, 8 GHz).

## Not covered

Accuracy of sheet contacts, bodies of revolution, thin layers, bistatic runs, and corners of 160 degrees or flatter, which GHOST does not grade today. An 18-sided metal polygon has an error of about 2e-4 at these densities with any rule. All runs were on Linux.

## Files

| File | Contents |
|---|---|
| `corners.py` | Shapes, rules and fixed meshes |
| `certified.py` | Certified runs, linear and automatic, against the true error. Commit fbbb329e, on the branch `claude/elegant-johnson-glw64q`, has the version that ran the older automatic mode |
| `strip.py` | The exact strip |
| `ties.py` | Sides with equal scores: one rule against the other |
| `layers.py`, `layers.jsonl` | The automatic mode on 120 layered bodies, for one or more checkouts |
| `fixed.jsonl`, `certified.jsonl` | The results above; `set` names the pass, `adopted` is the application after the change |

```
cd tools/GHOST
python studies/corner_grading/corners.py --all                # 2 minutes, 4 processes
python studies/corner_grading/certified.py                    # 1 minute
python studies/corner_grading/strip.py
python studies/corner_grading/ties.py                         # 4 minutes, 4 processes
python studies/corner_grading/layers.py CHECKOUT ...          # 1 minute each, 4 processes
python -m unittest tests.test_twod_corner_study tests.test_twod_corner_grading     # 10 seconds
```
