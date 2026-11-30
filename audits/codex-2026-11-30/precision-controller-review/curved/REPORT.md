# Withheld curved boundaries and a 3.87-wavelength body

The opted-in public controller returned P3 fields inside the requested tolerance on 18 of 20 jobs across the two originally registered shapes. Two jobs refused to publish. All 18 accepted jobs used the submitted-mesh P2/P3 controller branch. Both actual polarization errors stayed below 0.045 times the requested tolerance. The six tightened limits used the ordinary factor 1.5. A separate pass with a `0.8t` maximum complex-change threshold and the other five limits kept at their original values gave identical accept/refuse decisions and accepted fields. The comparison for the rounded PEC pear covers a 3.8736-free-space-wavelength maximum dimension on the small-job route. The original study plan is in `PLAN.md`. A separate supplementary design in `SMOOTH_PLAN.md` compares directly with an exact smooth physical body.

## Fixtures, references and classification

The 3.6 GHz dielectric body represents a translated 44.5 mm-radius circle with 49 unequal chord lengths and lossy magnetodielectric parameters. The 4.4 GHz PEC pear has a smooth asymmetric profile, a cambered tail, 79 literal facets and about 264 mm maximum span. The corresponding `.geo` files and `common.py` reproduce the physical primitives. Native mesh density settings were 0 (Automatic) and 6, 10, 16 or 24 points per wavelength. The custom policies use complex RMS/max `0.5t/t`, magnitude RMS/max `20t/100t` dB, and phase RMS/max `200t/1000t` degrees. Both research and baseline executions used all 180 physical directions, 0° through 358° in 2° increments, and both polarizations.

The independent same-polygon reference integrates boundary trace equations with high-order collocated Gauss–Nyström and singularity-treated near-panel quadrature. It does not call shipping GHOST. We varied order, panel subdivision and integration, and checked small independent residuals and matrix condition. Separately, fixed shipping Galerkin P3 used 5, 8 and 12 equal subdivisions per original facet, outside the Automatic search. Reference geometry is exactly the same in both solvers, with no fitted phase or scaling. Per channel, the empirical uncertainty is the largest of the final Nyström refinement change, final Galerkin refinement change and final cross-code discrepancy. The peak-normalized complex errors and reference uncertainty are recorded in `summary.json`. A classification uses uncertainty on both the numerator and normalizing peak. Both channels must be definitive. Each target requires reference uncertainty ≤0.2t. Refinement agreement provides empirical uncertainty rather than a proven upper bound.

| Literal boundary | TE uncertainty | TM uncertainty | TE / TM difference between independently implemented final solvers |
|---|---:|---:|---:|
| Irregularly faceted dielectric circle | 4.15e-7 | 2.00e-7 | 1.56e-7 / 1.48e-7 |
| PEC pear | 6.59e-8 | 2.06e-7 | 3.95e-8 / 7.31e-8 |

The largest permitted reference uncertainty at the tighter target was `2e-5`. The dielectric polygon reference differs by 1.36% TE / 4.93% TM from its *ideal smooth circle*, computed with a translated exact cylindrical series. Resampling the smooth pear with four times as many facets changes the 79-facet fields by 0.397% TE / 0.416% TM against the original polygon. The latter is a shape-sampling comparison, not a continuum limit. A mesh-convergence check on a supplied `.geo` can certify the literal drawing while its underlying smooth design is represented inaccurately.

## Full execution costs and refusals

| Shape, 10 jobs at each policy setting (5 mesh densities × 2 targets) | Publications / refusals | Median full-process wall (s) | Median / largest process peak MiB | Largest returned field error / target |
|---|---:|---:|---:|---:|
| Dielectric polygon, shipping P1 | 4 / 6 | 2.16 | 98.6 / 100.7 | 0.233 |
| Dielectric polygon, submitted P2/P3 | 8 / 2 | 3.49 | 104.9 / 116.5 | 0.0442 |
| Dielectric polygon, P2/P3 with 0.8 max guard | 8 / 2 | 2.44 | 104.8 / 119.7 | 0.0442 |
| Pear, shipping P1 | 8 / 2 | 2.15 | 99.7 / 103.2 | 0.336 |
| Pear, submitted P2/P3 | 10 / 0 | 2.54 | 119.6 / 130.2 | 0.0178 |
| Pear, P2/P3 with 0.8 max guard | 10 / 0 | 2.86 | 120.3 / 129.8 | 0.0178 |

The two research refusals were the dielectric polygon at `1e-4` with 6 and 10 PPW. Six PPW exceeded both complex RMS and maximum change; ten PPW exceeded RMS alone. Neither returned a user field. There was no secondary h retry. All other returned reference-checked fields for all routes were within target; there were zero ambiguous classifications. A baseline refusal is counted with its complete wall time. The median matched-setting full-time ratios were 1.78× for the dielectric shape and 1.13× for the pear; corresponding process-RSS ratios were 1.06× and 1.18×. These are single fresh processes per setting under shared Linux scheduling. Initial research cases overlapped the tail of the reference computations. The 0.8 runs' differing timings with identical returned fields illustrate this variation. They do not establish a speed effect of the margin.

## Separate test against an exact smooth boundary

A new 2.7 GHz, 29.7 mm-radius translated **perfectly conducting circle** was represented by 263 regular facets whose polygon area equals the circle area. The radius of the input vertices follows directly from polygon area; no field or frequency selected the correction. The independent translated circular series on the true smooth boundary and Gauss–Nyström on the actual polygon agreed to `2.89e-7` TE / `4.58e-7` TM. The worst combined polygon-reference and faceting envelope was `4.81e-7`, within the `2e-5` reference criterion. The fixed P3 polygon calculation and Nyström were additionally independently refined. `smooth-summary.json` and `references/analytic-smooth.npz` preserve these comparisons.

The submitted-mesh P2/P3 route accepted at `1e-3` and `1e-4`. At the tighter target its field error against the **analytic smooth circle** was `2.74e-7` TE / `4.65e-7` TM, and against the submitted polygon oracle `1.63e-8 / 7.39e-9`. The 0.8 maximum-change guard accepted the same fields. The singleton baseline P1 pair also passed both targets. Its errors against the smooth geometry were `2.18e-7 / 2.61e-7`. Discretization and geometry errors partially cancel on that particular body; an improved polygon approximation need not monotonically improve the field relative to another shape. Including this supplementary control, the original research route published 20 of 22, refused two, and produced zero wrong or unresolved outputs. The 0.8 route had the same counts; it reran the same geometries and does not add 22 independent geometries.

## Reproduce

Use the clean production checkout at `0ebf027` as `MAIN` and the independent research branch with its actual `research_small_job_p3` option as `CAND`. Run from a scratch copy of this folder. `sweep.py` skips jobs that already have both a result and a host record. Use a fresh `results/` and `references/` to repeat from scratch. `native.py` times the post-import geometry/solver operation, while `.host.json` covers process spawn through exit and includes imports. Each process uses one numerical thread; CPU 1 can be overridden by `CPU`. Smooth-circle harmonic arrays and all accepted public angular fields are saved without display-space transformations. The implementation of singular quadrature is copied from the preceding independent discretization audit at `1ecee22` for reproducibility.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
bash run_refs.sh "$MAIN"
bash chain.sh "$MAIN" "$CAND"
bash run_smooth.sh "$MAIN" "$CAND"
python score.py
python stats.py
python smooth_score.py
```

The results apply to monostatic 2-D problems, one Linux machine, these bodies and these frequencies. Windows and a physical 32 GB desktop were untested.
