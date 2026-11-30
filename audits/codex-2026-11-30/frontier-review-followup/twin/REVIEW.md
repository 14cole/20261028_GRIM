# The all-dimension controller publishes the wrong twin field

I reproduced Claude’s two mesh levels on the literal offset conductors, built three new cubic and one quadratic Galerkin reference meshes, and computed two independent physical-trace Nyström checks. The experimental change-based controller passes a target of 1e−3 while the published TE field is **1.2650e−3 wrong**. Its 1e−4 setting would refuse this specific field. A check based on actual facing-element length would have identified this conductor gap. Applying a single length threshold to all close materials would also reject three coating fields that agree very closely with their refined references.

## Controller replay

The 5 GHz incident fields have 180 monostatic angles from 0° through 358°. The geometry is two offset closed PEC rectangles separated by 0.400 mm of air along 30 mm of overlap. The error and change below are the maximum of the absolute complex-field differences, divided by the peak absolute reference or fine field of the corresponding polarization. No amplitudes, angles or phases were fitted.

The upstream record identifies `cx_ref_ghost.py 5 4 1` (coarse) and `8 8 2` (fine). I executed that script twice with its original geometry builder and native main 394f782, intercepted the literal text to save it, and set one numerical thread. The submitted meshes have 86 and 168 elements. GHOST's default supplemental grading actually solves 130 and 258 panels, with 390 and 774 P3 unknowns per channel. Every new complex field matched its upstream counterpart within 2.30e−14 of channel peak. Launch-to-exit wall time was 2.87 + 4.05 = 6.92 s and maximum tree RSS 149 MiB on the shared review host. Claude's original two-process sum was 3.86 s and peak 174 MiB with two numerical threads. This reproduces the decision, and the two costs should not be used to compare scaling or speed.

| Measurement | TE | TM |
|---|---:|---:|
| Change, coarse to fine | 2.28567e−4 | 2.68161e−6 |
| Coarse error, our finest P3 | 1.03819e−3 | 2.69702e−6 |
| Fine error, our finest P3 | 1.26503e−3 | 7.86238e−8 |
| Fine error, Claude’s original order-12/depth-16 reference | 1.26286e−3 | 8.42276e−8 |

Both changes are below 5e−4, the acceptance cutoff. In TE the errors point substantially in the same direction. The finer mesh worsened the answer, with error 5.53 times the observed change. Shipping's algebraic quality gate passes both discrete solves. This reproduces a failure of the new proposed study controller, which is not the shipping Automatic policy.

## Reference construction and uncertainty

I inserted physical breakpoints at the interior projections of the other body's two tips, constructed independent regular meshes with endpoint grading in each resulting subinterval, and limited panel size on both full facing edges. Three separate P3 meshes used 372, 545 and 742 panels. Their discrepancies against the final P3 reference were 9.84e−7 and 9.07e−8 TE and 1.76e−7 and 1.61e−8 TM; a 691-panel P2 with its own mesh differed by 2.28e−6 and 1.23e−7. The 742-panel reference passed the native condition gate, max estimated condition about 1.19e5. All reference coordinates, solver records and complex fields are retained.

As a separate discretization check I solved the direct physical-trace equations at Gauss nodes using Nyström (no fitted extinction rows), independent source meshes, explicit projection breakpoints and projection-aware quadrature order 52. The 1,218-/2,208-unknown solutions differed from final P3 by 2.02e−6 / 9.68e−8 TE and 3.83e−7 / 2.52e−9 TM respectively. This control shares the earlier Codex kernel routine used by Claude; the two GHOST and Nyström implementations have different tests, polynomial bases and assembly. The finer direct TM first-kind equation has condition estimate 3.48e7, relevant when interpreting extremely small differences. The original Claude reference differs from our final P3 by 2.18e−6 TE and 7.79e−9 TM. These are observed agreement and mesh-sensitivity measures, without rigorous upper bounds.

## A geometric check on the actual solved faces

I kept the original fine controller's native solver options, default supplemental grading, physical outlines, both polarizations and all incidence angles. I captured element endpoints after formulation mesh preparation and changed only the mesh of the two facing edges. Here h is the largest physical element overlapping the slot, and g is the shortest normal face separation. It is an element-length measurement; at cubic order a single element has additional polynomial degrees of freedom.

| Intervention | Solved panels | Maximum h/g | TE discrepancy | TM discrepancy |
|---|---:|---:|---:|---:|
| Coarse controller | 130 | 28.33 | 1.038e−3 | 2.70e−6 |
| Fine controller | 258 | 9.09 | 1.265e−3 | 7.86e−8 |
| Insert only two opposite-tip projections | 260 | 9.09 | 1.144e−4 | 6.01e−9 |
| Cap both faces at 2g without explicit projections | 338 | 1.82 | 1.317e−6 | 3.25e−9 |
| Cap at 2g and insert the two projections | 339 | 1.82 | 3.42e−7 | 3.25e−9 |
| Cap both faces at g | 431 | 0.94 | 5.49e−8 | 3.26e−9 |
| Cap both faces at g/2 | 610 | 0.50 | 4.36e−8 | 3.26e−9 |

The largest distance from the projected endpoint to the nearest boundary mesh vertex was 0.909 mm on the fine controller, over twice the gap width. The two projected breaks alone served 1e−3 and missed 1e−4. Uniformly limiting the element length to 2g served both targets here, even without the extra breaks. The last two rows lie at the scale of reference sensitivity. The observed accuracy does not distinguish them reliably. Measuring h/g before qualification identifies a *risk* that ordinary global convergence can conceal. This witness provides no universal multiplier for arbitrary conductors, frequencies, corner angles, polynomial orders or intervening media.

The archive also includes a separately labeled control series with native mesh grading disabled, using precisely the submitted elements. It reveals the sensitivity to shipping's actual mesh formation. Do not pool those timings or accuracy values with the table above.

## What a blanket gap cap would discard

I reconstructed the original fine controller on each held coating, intercepted the actual mesh before the linear solve, and measured the directly overlapping parallel portions of its type-3 and type-4 faces. The table uses their normal separation, which is 0.99763 times the vertically specified gap. Errors come from re-reading Claude's saved fine fields against their archived refined GHOST references. These coating comparisons are single-code, distinct from the independently refined two-PEC-body comparison.

| Held coating and frequency | Actual h/g | Fine field discrepancy TE / TM |
|---|---:|---:|
| 0.40 mm at f* | 4.40 | 4.32e−9 / 1.57e−9 |
| 0.10 mm at 3 GHz | 25.58 | 1.43e−8 / 8.27e−8 |
| 0.02 mm at 3 GHz | 127.88 | 3.01e−8 / 1.42e−7 |

A universal h≤g veto would reject the published wrong twin **and all three of these accurate coating cases**. It would also reject the 2g-cap twin result that already meets 1e−4. The appropriate next investigation is a material- and geometry-aware decision about where to resolve opposing traces, with a local field check that can trigger extra work or refusal and with independent far-field references. Neither this proposed check nor a pair change alone supports a released field-accuracy target.

## Reproduction

Supply `GRIM_ROOT` for GHOST main 394f782 and `SURVEY` for Claude’s frontier-review directory at 8cb6a60. Preserve the original relative audit layout for Claude's imported `methods`, `fx` and `vendor/codex_coated.py`. `RESEARCH_PYTHON` optionally selects the Python executable. Run `sh reproduce.sh` in a fresh extraction with NumPy, SciPy and GHOST's pinned dependencies. `python score.py` independently checks the archived values without solving again. `actual-*/solved-mesh.npz` contains both endpoints of every actual element. Core reference and field comparisons ran on Linux. The two targeted changes preserve all physical edges. This review includes no Windows or physical 32 GB desktop timing.
