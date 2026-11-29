# Adaptive coated-polygon solver with all refinements charged

**Keep the prototype experimental.** On three lossy coated PEC polygons it autonomously selected meshes meeting the requested complex-field targets, including both polarizations. On exact resonances, the fields converged to grossly wrong TE scattering despite very small residuals. The frozen resource cap stopped the bad runs. Computing one to three further refinements showed the same two-change acceptance test would eventually approve errors exceeding 200% of peak field. A production selector needs a resonance-safe formulation or independent physical validation with a reliable fallback.

## Selection rule and fair timing

The selector in `adaptive_run.py` was frozen before comparing to independent fields. Its SHA-256 is recorded in `selector.sha256`. In each fresh process the rule tried ungraded Gauss orders 4, 6, 8, then order 6 with successively deeper dyadic corner grading. Each level assembled both channels, condition-estimated and solved each original system for all angles, projected the fields and verified the original relative residual ≤1e−10. A finite positive condition estimate was recorded. No maximum-condition threshold was fit to these examples.

For channel F, the observed change is max-angle |F_new − F_old| divided by max-angle |F_new|. Both TE and TM had to change by ≤half the requested tolerance on **two consecutive refinements**. The research limits were 12 tested levels and 2,304 unknowns per polarization. The selector reads geometry, material, frequency, angle count and tolerance only. Fields from another process, the production solver and independent references do not enter the decision. All previous levels, including unsuccessful ones, contribute to the elapsed time.

The test used 2.5 GHz, relative permittivity 2.6−0.12i and permeability 1.15−0.04i, a PEC core, and 180 angles 0°, 2°, …, 358°. Shape and material conventions are identical to the independent GHOST polygon runs. Fresh repeats used the same one BLAS thread and CPU 0 on the Linux host. Comparisons to GHOST use VV = TE, HH = TM and original complex amplitude including phase. A regular 32-gon is treated as that literal polygon. Comparing it to a true circle would add a separate boundary shape error.

## Results on the lossy shells

Two independent fresh processes for each row; elapsed time and process peak RSS are medians. The timed interval starts just before reading the parsed-coordinate JSON, includes all mesh selections and both-channel computations, and ends when final fields are selected. The native geometry-to-file comparison is below. Errors are the worst disagreement against the finest available P1 and P2 GHOST references for the **same** literal shape, normalized to each reference channel's peak.

| Shape | Target | Levels | Final unknowns per channel | Full time, s | Peak MiB | TE error | TM error |
|---|---:|---:|---:|---:|---:|---:|---:|
| Regular 32-sided boundaries | 1e−3 | 3 | 768 | 1.555 | 99.3 | 6.63e−6 | 6.92e−6 |
| Regular 32-sided boundaries | 1e−4 | 3 | 768 | 1.570 | 99.3 | 6.63e−6 | 6.92e−6 |
| Asymmetric coated PEC | 1e−3 | 5 | 672 | 1.167 | 87.6 | 7.91e−5 | 1.29e−4 |
| Asymmetric coated PEC | 1e−4 | 8 | 1,680 | 8.395 | 280.3 | 1.43e−5 | 1.49e−5 |
| Same core moved to 0.8 mm gap | 1e−3 | 6 | 1,008 | 2.628 | 134.1 | 2.36e−5 | 2.37e−5 |
| Same core moved to 0.8 mm gap | 1e−4 | 7 | 1,344 | 4.519 | 198.2 | 1.52e−5 | 1.31e−5 |

The largest observed original-equation relative residual across the ordinary cases was 2.77e−15. The largest estimated condition number was 3.96e4. For asymmetric and near-gap fixtures the GHOST P1 s128 versus P2 s32 comparison differs by at most 7.79e−6. The largest last-refinement change on either reference family was 3.09e−5. The regular P1 s16 versus P2 s8 difference is at most 3.25e−6. The last changes are comfortably smaller than 1e−4, while they remain relevant to interpreting specific digits of the reported errors. These are empirical comparisons, not continuum error bounds.

On the asymmetric shape we also evaluated all 360 one-degree angles, one fresh run at each target. Times were 1.26 and 9.81 s, with the same mesh choices as at 180 angles. The selected fields on the 180 shared directions agree within 1.10e−15 of peak. A new independent production P2 s64 solve at all 360 directions found TE/TM errors 7.38e−5 / 1.29e−4 at target 1e−3 and 5.27e−6 / 6.95e−6 at target 1e−4. The P2 s32→s64 reference change on all angles was 9.19e−6 / 9.71e−6. An a posteriori angular Fourier truncation of the computed far fields required signed mode order 10 and 12, respectively, for each polarization at these thresholds. This describes this small shape's angular bandwidth; every angle was actually solved.

The level-limit negative stopped an asymmetric 1e−3 run after the first two meshes. It emitted no selected field. Its last TM discrepancy was 1.08e−3, exceeding the target. On the 0.8 mm case, a negative with a cap of 200 unknowns stopped before its next mesh; the last TM discrepancy was 2.82e−3 against target 1e−4.

## Actual .geo input to actual .grim output

On the two asymmetric geometries we used the production `load_geometry_snapshot` on the same `_auto.geo` files as the shipping benchmark, read both actual loops, their medium IDs, permittivity and permeability, ran the same unchanged selector, and used the native production `export_solver_result` to write two-channel raw-complex `.grim`. The artifact explicitly labels the method experimental and records the actual field-stability evidence. Its metadata contains no release certification. Source coordinates/materials, every candidate field at every trial level, and the two exported final complex channels were compared outside the timer. Every equality was bit-exact. All elapsed measurements include input conversion, temporary experiment adapter/diagnostic I/O, mesh selection, every full solve, output preparation and final archive write. As in the shipping harness, library imports are outside the timer.

| 180 angles, target 1e−3 | .geo parse + conversion | All selector work | Prepare + write .grim | Full file-to-file | Peak MiB | Shipping Standard Auto / Dense file-to-file |
|---|---:|---:|---:|---:|---:|---:|
| Asymmetric | 2.6 ms | 1.114 s | 14.8 ms | **1.138 s** | 87.6 | 1.97 s / 1.65 s |
| 0.8 mm gap | 2.3 ms | 2.331 s | 11.9 ms | **2.351 s** | 134.3 | 1.82 s / 1.62 s |

Each entry is the median of two untraced fresh runs. Input-adapter and intermediate diagnostic writes add another 6–7 ms to the candidate totals. Standard Auto peaks were about 104.4 and 104.3 MiB, respectively. Its shipping mesh-convergence target is different. The Auto fields on these two cases were within 3.29e−4 and 3.06e−4 of the compared reference peaks, respectively. They qualify for 1e−3 on these cases and missed 1e−4. The 0.8 mm geometry is a concrete case where the experimental path meeting the moderate target takes more time and more memory.

A second comparison in `../shipping/matched/` applied the same numerical two-change threshold to a GHOST P2 mesh ladder. In its first run at 1e−3, GHOST Dense / Compressed took 4.11 / 6.14 s for asymmetric and 4.54 / 5.91 s for near gap. At 1e−4 those runs took 27.97 / 40.93 s and 30.34 / 44.14 s. These include the work at earlier levels and output of accepted fields. The ladders differ in discretization and size progression, and this GHOST research ladder is separate from the normal Standard Auto path. More optimized selectors could change these costs on both sides.

## Resonance stress test found a false-stability failure

The unchanged selector was tested at the analytical square-core interior (1,1) frequency in the vacuum shell, and again with a physical lossless dielectric coating. The shape and frequency were provided by the independent resonance experiment. At 180 angles and both tolerances, all four frozen jobs ended unaccepted at the 12-level limit. Final levels had 1,296 unknowns and six Gauss nodes per panel at depth 9.

| Exact core resonance | Reference | Last TE / TM peak error | Last TE / TM relative residual | Last TE / TM condition estimate |
|---|---|---:|---:|---:|
| Vacuum, 4.2397056000 GHz | GHOST bare-square P2 s96 | 2.132 / 4.67e−7 | 4.52e−15 / 5.29e−14 | 1.89e12 / 4.07e12 |
| Lossless dielectric, 2.8264704000 GHz | GHOST coated P2 s48 | 3.601 / 9.28e−5 | 1.04e−14 / 2.48e−14 | 6.45e12 / 4.34e12 |

The vacuum job's last TE change was just 1.66e−4. In a separate offline experiment, **without altering the frozen selector**, we computed three more meshes of the same family. At vacuum depth 10 the exact same stability arithmetic satisfies 1e−3; at depth 11 it satisfies 1e−4. TE error remains **2.1323 times the peak reference field**. The lossless dielectric satisfies 1e−3 at depth 11 and 1e−4 at depth 12, with TE error **3.6003 times peak**. Both channels meet the change rule. Original-system residuals stay small. Thus raising the level cap would convert a useful refusal into false success if no independent safeguard were added. This is a property of this trace formulation at these singular frequencies. It does not establish a universal safe condition cutoff. A mathematically independent formulation or physical consistency test and a reliable fallback are required; a release should demonstrate that the safeguard catches these cases and retains correct near-resonance solutions.

## Reproduce

From the `adaptive` directory on the study's Linux host, with the sibling modules and native references generated, run

```bash
sha256sum -c selector.sha256
bash run_suite.sh
bash repeat.sh
bash reference360.sh /path/to/main
bash native_io.sh /path/to/main
bash role_resonance.sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c 0 python tail_check.py
OPENBLAS_NUM_THREADS=1 python compare.py
OPENBLAS_NUM_THREADS=1 python other_checks.py
```

Use fresh result directories for another run. `summary.json` contains every per-level discrepancy against each independent reference, shipping runs, repeated wall time and high-water RSS. `additional.json` has native file-to-file timings and the resonance diagnostics, including every failing level. Each per-run directory stores every requested complex field at every mesh and its original-equation diagnostics. The `native/` folder also contains actual `.grim` files; `negative_tail/` contains the extra unaccepted research meshes. Python 3, SciPy 1.17.0, NumPy 2.3.5, one Linux host; two ordinary repetitions, one 360-angle run per target and one per negative test. No production source changed.
