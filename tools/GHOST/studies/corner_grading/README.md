# Corner grading for linear, quadratic and cubic elements

A study of GHOST's 2-D meshes at sharp corners. No application code is changed: the rules are replaced inside the study's own process only.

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

On a large body most of the error near the peak comes from the smooth surfaces, and grading cannot change that. The gain is then at the weak angles. Compressed and the FMM candidate `direct` solve these meshes as well as today's: on the cavity both agree with Dense to 3e-12 or better, with at most 3 MiB more memory per polarization for each stored part.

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

## Not covered

Sheet and dielectric contacts, bodies of revolution, tapered impedances, thin layers, bistatic runs, and corners of 160 degrees or flatter, which GHOST does not grade today. An 18-sided metal polygon has an error of about 2e-4 at these densities with any rule. All runs were on Linux.

## Files

| File | Contents |
|---|---|
| `corners.py` | Shapes, rules and fixed meshes |
| `certified.py` | Certified runs, linear and automatic, against the true error |
| `strip.py` | The exact strip |
| `fixed.jsonl`, `certified.jsonl` | The results above; `set` names the pass |

```
cd tools/GHOST
python studies/corner_grading/corners.py --all                # 2 minutes, 4 processes
python studies/corner_grading/certified.py                    # 1 minute
python studies/corner_grading/strip.py
python -m unittest tests.test_twod_corner_study               # 5 seconds
```
