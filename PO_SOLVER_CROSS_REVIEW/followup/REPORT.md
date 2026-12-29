# PO SOLVER CROSS REVIEW (Codex) · Follow-up experiments

**Reviewed source** [14cole/20261028_GRIM at 91c53fe8c1774ec8b623cfed70f16566618f332d](https://github.com/14cole/20261028_GRIM/tree/91c53fe8c1774ec8b623cfed70f16566618f332d). All experiments and prototypes are external. No GRIM files were changed.

1. **The supplied rocket misses the 3 dB objective even near the peak.** At 1 GHz and zero elevation, PO exceeded 3 dB on 489 of 718 screened VV/HH samples and PO plus GHOST on 418. Within 10 dB of peak the counts were 46 and 36 out of 126.
2. **A model change can appear convincing in both methods and still be wrong.** At 3 GHz, moving a side pocket produced an estimated +6.02 or +6.35 dB at 100°/15° HH. The full-wave calculation gave −0.40 dB. For tail changes the hybrid performed better, with substantial uncertainty in the second reference check.
3. **Two code corrections have strong numerical evidence.** Preserving each frequency's own ray split decisions eliminated 60 differences over 3 dB across 1,056 sweep comparisons. Handling exact zero impedance as metal eliminated six co-polar misses on the rocket. Neither result establishes absolute accuracy.

**Scope and omissions.** These are new numerical experiments plus identified prior calibration fields from the [earlier handoff](https://github.com/14cole/20261028_GRIM/tree/5b99786311f4ebde3b1c8f2c1b414ff75a97ec61/PO_SOLVER_CROSS_REVIEW). No measured RCS, independent commercial solver, actual inlet duct, operating engine, plume, finite coated vehicle full-wave solution or full-size 5–10 GHz absolute benchmark was available here. A blind pocket is an opening with a specified conducting termination. A through-duct, lossy termination and radiating exhaust require separate controls. Wing data in the sweep comparison come from the previous investigation. This follow-up did not repeat the prior UI, storage, cancellation or method-document review. It does not certify any solver for an entire frequency band.

[Open the per-look viewer](maxwell/Look_review.html) · [Calculation and replay guide](maxwell/README.md) · [Paired file tool](compare/README.md)

## How to read the results

The 3 dB threshold applies to each individual sample including weak levels. Signed error is estimate minus reference. Positive indicates overprediction. A sample is one direction, frequency and polarization. Tables below count VV and HH. Every VH result is retained in the download. For a change, the second model minus the first is compared with the reference change. Watch both its sign and its magnitude.

Codex implemented a 3D electric field integral equation (EFIE) for closed perfect conductors, then a magnetic field integral equation (MFIE) and their equal combination (CFIE). All were checked against a separately implemented exact sphere series. The numerical formulations share basis and some integration routines. All comparisons with GHOST treat it as part of the system under test. The independent calculation uses the supplied surface reader for the example, with its own checks on the extracted surface.

The primary reference check admits a sample when the last EFIE mesh change is ≤0.5 dB. For changes between two targets, both endpoint levels and their difference must meet the check. This is an observed numerical movement. It does **not** bound remaining error. Stronger screens are reported separately. Unsettled rows and nulls stay in all primary tables. No counts from overlapping grids are added together.

### F1 · The example misses across the full azimuth cut

**High · wrong numbers against a numerical reference · confirmed discrepancies.** The mechanism cannot be assigned to a single programming error. Relevant source in `GRIM_Backend/po/calculation/mesh_estimate.py` includes lines 746–944, 1103–1237, 1491–1516 and 1519–1646 and `round_body.py` from 735. Call the pinned entry point twice with round_body off and on. The exact calls are in `maxwell/rocket.py`, `water.py` and `runpo.py`. Run `bash run.sh "$GRIM_ROOT" "$OUT"` in maxwell using a new output directory. The same command reproduces F1–F4 and F8.

| Bare model | GHz | Co-polar samples passing / tried | PO misses | Hybrid misses | Median / worst final reference movement, dB |
|---|---:|---:|---:|---:|---:|
| rocket.exo, azimuths 0°–359°, elevation 0° | 1 | 718 / 720 | 489 | 418 | 0.044 / 1.070 |
| rocket.exo, 18 azimuths × 4 elevations | 1 | 144 / 144 | 85 | 72 | 0.048 / 0.331 |
| Same example grid | 3 | 96 / 144 | 34 | 33 | 0.262 / 12.080 |
| Four fins | 5 | 133 / 144 | 42 | 35 | 0.089 / 1.075 |
| Same fins with recessed tail | 5 | 135 / 144 | 63 | 33 | 0.075 / 2.374 |

At the waterline 427 of 489 PO misses and 328 of 418 hybrid misses were low. Median absolute errors were 4.92 and 3.43 dB. The 90th percentiles were 14.47 and 8.23 dB. Requiring the error to exceed 3 dB plus the last reference movement still leaves 482 and 408. Requiring **both** successive reference changes ≤0.5 dB leaves 469 and 398 misses among 694. Only 20° and 160° VV failed the primary check. Without screening there were 491 and 420 misses in 720. VH passed the primary screen in 46 of 360 cases, with 42 misses in each mode. None passed both refinement checks. Do not interpret those weak VH levels as well resolved.

| GHz | Az / el, channel | Method | Reference dBsm | Result dBsm | Error dB | Depth below sampled reference peak dB | Last movement dB |
|---|---|---|---:|---:|---:|---:|---:|
| 1 | 177 / 0 HH | PO, waterline | +2.779 | +5.945 | +3.167 | 1.760 | 0.014 |
| 1 | 178 / 0 HH | Hybrid, waterline | +2.265 | +5.484 | +3.219 | 2.275 | 0.032 |
| 1 | 155 / 0 VV | PO, waterline | −14.410 | −42.386 | −27.976 | 18.949 | 0.005 |
| 1 | 301 / 0 HH | Hybrid, waterline | −29.688 | −11.346 | +18.342 | 34.227 | 0.027 |
| 1 | 270 / 30 VV | Hybrid, example | −24.417 | −9.403 | +15.014 | 29.881 | 0.020 |
| 3 | 75 / 30 HH | PO, example | −18.479 | −33.844 | −15.365 | 28.355 | 0.332 |
| 5 | 125 / 60 HH | Hybrid, four fins | −22.198 | −43.503 | −21.305 | 26.072 | 0.188 |

Depth varies with the grid. The same 155°/0° reference is 19.875 dB below the broader example grid's peak. See [waterline](maxwell/waterline.csv), [all mesh and method comparisons](maxwell/levels.csv), [by depth](maxwell/by_depth.csv) and [by channel](maxwell/channel.csv). The viewer shows individual points, levels and differences.

**Action.** Keep the fast estimate for identifying cases to investigate. For a closed conducting candidate, check the complete shape at the critical looks and frequencies with an independently refined field solution before selecting it. The round-body substitution changes one part of the total field. No evidence here proves it restores the missing current coupling around attachments. A full-wave route needs safeguards for open geometry, memory and resonance.

### F2 · Reference quality depends strongly on the mesh and the equation

**High · limit of the alternative method · confirmed.** These checks concern the external reference, primarily `maxwell/combined.py`, `magnetic.cpp`, `resonance.py`, `rocket.py` and `diagnostic.py`. The exact sphere reference is independent of the three surface-equation solutions. Re-evaluation at high precision changed the double-precision reference by at most 2.19 × 10⁻¹⁴ dB.

| Method | Worst sphere error at 1 / 3 / 5 GHz on 1,280 triangles, dB | Worst near resonance, 320 triangles, dB | Misses / 672 | Maximum estimated matrix condition number near resonance |
|---|---|---:|---:|---:|
| EFIE | 0.022 / 0.162 / 0.093 | 0.525 | 0 | 11,021 |
| MFIE | 0.022 / 0.182 / 0.136 | 14.888 | 48 | 1,662 |
| CFIE | 0.025 / 0.159 / 0.237 | 0.714 | 0 | 39.7 |

At 2.649654 GHz, 0°/60° VV, MFIE gave −37.041 dBsm versus the exact −22.153 dBsm at zero depth. CFIE improved conditioning substantially for this test. The smallest condition number did not correspond to the smallest field error. On the 3 GHz four-fin body, 42 of 136 screened co-polar MFIE results differed from the finer EFIE by over 3 dB. CFIE differed by at most 1.742 dB in that subset. These comparisons use n=3 against n=4. Requiring each formulation to refine and both to agree within 0.5 dB retained 75 of 144 samples. Against CFIE, PO missed 19 and hybrid missed 15. At 1 GHz, they missed 86 and 67 of 140 retained on the four-fin body.

On the 1 GHz rocket grid, the finer combined-equation check retained 107 of 144 co-polar samples, up from 82 on the coarser pair of CFIE meshes. PO missed 52 and hybrid missed 43 against the fine CFIE on these 107. At 155°/0° VV the CFIE result was −14.653 dBsm, only 0.243 dB from EFIE. Both show a PO miss greater than 27 dB. At 280°/15° VV the finest CFIE and EFIE still differed by 3.397 dB. That look fails the combined check.

For the supplied 1 GHz rocket, solving EFIE on the original 3,664 triangles instead of the 10,000-triangle mesh changed every co-polar result by at most 1.201 dB on the 72-direction grid. At 3 GHz the same shortcut missed 49 of the 96 screened samples compared with the 14,712-triangle calculation. The geometry was fixed throughout. The maximum successive movements at 3 GHz were 35.49, 15.50 and 12.08 dB. Increasing quadrature on 10,000 triangles alone moved five levels by over 3 dB. Requiring pairwise agreement within 0.5 dB between both final meshes and the higher-order run retained 86 samples, of which PO missed 27 and hybrid missed 25. Requiring both recent mesh changes to pass retained 70, with 26 and 25 misses. The remaining 3 GHz directions need further work.

**Action.** Keep the electric calculation, combined calculation, condition estimates and reciprocity checks together. A well-conditioned system can still resolve currents poorly. Reject unsupported reference levels and retain the diagnostics. Denser reference currents cost time and memory. Refining only a PO mesh cannot be assumed to remedy the physical differences. See [refinement](maxwell/refinement_summary.csv), [sphere controls](maxwell/sphere_summary.csv) and [reciprocity](maxwell/reciprocity.csv).

### F3 · A good direction of change can hide a poor magnitude

**High · limit of the methods · confirmed for the listed pairs.** The relevant production path and reproduction are the same as F1, with fixture generation in `models.py`. `agreement.py`, `deep_checks.py` and `pair_check.py` compare signed levels without interpolation. At 5 GHz, adding a conducting blind recess to the four-fin body yielded the correct direction in all 24 screened changes greater than 3 dB for the hybrid, with errors above 3 dB in five of those 24. PO reversed six of 24. Across all 126 admitted changes, PO missed 27 and hybrid seven.

At 5 GHz, 210°/15° VV, the reference fell from −26.055 to −30.833 dBsm, depths 29.93 and 34.70 dB. The hybrid fell from −26.352 to −40.511. The predicted −14.159 dB change overshot the reference −4.778 dB by 9.381 dB. The final paired EFIE change was 0.055 dB. At 3 GHz, 240°/60° HH, the reference rose by 4.557 dB from −34.273 to −29.717 dBsm, depths 34.10 and 29.61 dB. The hybrid predicted −2.263 dB and PO +5.872 dB. The check was close to the cutoff at 0.492 dB.

**The second equation narrows that claim.** Requiring both refinements and agreement on both endpoints and the change admitted 40 of 144 paired samples on the coarser CFIE comparison and 71 on the finer one. Only seven of the original 24 changes larger than 3 dB survived the finer check. All seven were increases. The hybrid got all seven signs right, while PO reversed two. Across the 71, the hybrid missed one change by over 3 dB and PO missed seven. At 210°/30° VV, the combined result rose by 2.851 dB, from −22.691 to −19.840 dBsm, depths 26.55 and 23.69 dB. The hybrid predicted −0.361 dB, giving −3.212 dB error. The maximum reference discrepancy was 0.378 dB. The 210°/15° VV example above fails this stricter check despite the fine reference *changes* agreeing within 0.018 dB. Its endpoint levels disagree by as much as 1.064 dB. Do not extrapolate the seven signs to reductions or other openings.

Across seven pairs there were 886 admitted co-polar model changes. PO and hybrid agreed within 0.5 dB on 590. Both missed by more than 3 dB on 15 of those 590. In the side-pocket example at 3 GHz, 100°/15° HH, the reference moved from −21.031 to −21.435 dBsm, depths 20.89 and 21.29 dB, with 0.092 dB residual. PO predicted −36.474 to −30.458 and hybrid −30.310 to −23.959 dBsm. Of nine screened changes larger than 3 dB from relocating the pocket at 3 GHz, PO reversed two and hybrid reversed three.

**Action.** Keep the two input fields, their difference, the reference changes and the mesh checks together. Treat disagreement as grounds for investigation. Agreement alone cannot validate a comparison because the methods share the attachment treatment. See [every paired look](maxwell/agreement.csv), [paired summary](maxwell/paired_summary.csv) and [the independent combined-equation check](maxwell/five_alt.csv).

### F4 · Faster reruns of related full-wave models have a memory cost

**Medium · speed · confirmed prototype.** `maxwell/family.py`, `partial.py` and `part.cpp` implement this experiment outside the application. No PO speedup is claimed. The variants are four fins, forward pocket, aft pocket, tail recess, and forward pocket plus recess. Run the supplied script, or run `python family.py 1` and `python family.py 2` after compiling in the external run directory.

For a fixed frequency, compare the exact coordinates, order, local vertex index and signs of both supporting triangles of every basis function. Partition the reciprocal EFIE matrix into unchanged A, cross block C and variant D. Factor A once. With illumination blocks V and W, form S = D − Cᵀ A⁻¹ C and R = W − Cᵀ A⁻¹ V. The tested response is proportional to Vᵀ A⁻¹ V + Rᵀ S⁻¹ R. This retains interactions with the modified geometry. It assumes a complex symmetric electric formulation. Applying the same transpose shortcut to MFIE or CFIE would be unjustified.

| Fixed frequency | Shared unknowns / range | Fresh CPU s | Reuse CPU s | Speedup | Maximum observed process RSS after fresh / reuse |
|---|---:|---:|---:|---:|---:|
| 1 GHz, n=1 | 862 / 912–1,074 | 10.39 | 5.02 | 2.07× | 73 / 130 MiB |
| 3 GHz, n=2 | 3,476 / 3,648–4,296 | 131.62 | 56.82 | 2.32× | 359 / 848 MiB |

These are five-model totals, with a forward and reverse trial order at 1 GHz and one pass at 3 GHz. Memory is the Linux process high-water mark, including previous trials. This is an algebraic equivalence test at the indicated resolutions. No absolute accuracy claim follows from the benchmark. At 3 GHz, the first model alone was slower with reuse, 24.74 versus 19.70 CPU s. The savings came from subsequent models.

The maximum complex difference was 1.56 × 10⁻¹⁵ m, and the largest co-polar change was 1.17 × 10⁻¹² dB. All 12 changes above 3 dB in 3,240 trial outputs occurred in VH at depths of at least 303.52 dB. At 3 GHz, 270°/0° VH on four fins the level changed from −303.69 to −294.79 dBsm, with 6.97 × 10⁻¹⁶ m complex difference. See [all differences](maxwell/family_levels.csv) and [all 12 exceedances](maxwell/family_levels_over3.csv).

**Action.** Reserve reuse for a series with sufficient unchanged supports, a fixed kernel and enough memory. Rebuild on frequency, material, normalization, mesh-support or operator changes. Recompute illuminations on a changed look grid. Check conditioning of both blocks and fall back to a fresh solve on a singular partition. Enforce a memory budget. These dense systems still scale poorly to larger electrical sizes.

### F5 · A high frequency changes paths at other frequencies

**High · wrong numbers · confirmed.** At `mesh_estimate.py` lines 795–846, the split test at line 831 uses a group maximum. At identical input frequency, the same path can land on another face when its parent splits. At 7 GHz, 270°/20° VH bare, the single result was −80.917 dBsm, depth 98.58 dB. The batch gave −56.491. Of 60 errors above 3 dB, four were co-polar and 56 VH, including overlap between schedules. The reference is the stock same-frequency field path run separately, with an exact expected grouping difference of zero.

[Experiment, code locations and risks](sweep/REPORT.md) · [All affected looks](sweep/over3.csv). Run `bash run.sh "$GRIM_ROOT"` in a writable copy of sweep. The prototype carries each frequency's own active subset through the tube tree. Two schedules both produced zero differences above 3 dB and at most 1.43 × 10⁻¹³ dB difference. It ran 3.47–5.45× faster than independent singles while costing 5–58% more CPU than the original batch. A fused C phase calculation recovered speed on bare cases. It had one 3.024 dB discrepancy at 8 GHz, 270°/0° VH coated, 363.46 dB down. Keep per-frequency diagnostics and cap working memory. Tests used at most 16 columns. Recheck edge interpolation, cancellation and deep unfinished paths before integrating.

### F6 · Rotation and subdivision fixes fail on a different diagonal

**High · wrong numbers · confirmed.** See [all transformations, angles, reproduction and code locations](integrity/REPORT.md) and [per-look results](integrity/looks.csv). The relevant portions of `mesh_estimate.py` include 429–446, 574–659, 746–765 and 1011–1101. Run `bash run.sh "$GRIM_ROOT"` in a writable copy of integrity. With the radar and polarization rotated too, the answer should be invariant up to a known translation phase. Rigid changes and exact planar subdivisions have zero physical level difference.

Across 378 example samples per transformation, a 33° turn, translation, reordering, midpoint subdivision, irregular subdivision and a compound motion produced 66, 21, 6, 89, 99 and 81 differences above 3 dB. A deterministic internal frame and recognition of those two exact subdivision patterns reduced each count to zero. The prototype shifted 11 original channels by over 3 dB. On an irregular split at 5 GHz, 60°/0° VV the stock result changed from −57.26 to −37.13 dBsm, 74.93 dB down initially.

Flipping 1,082 internal diagonals without changing the boundary produced 52 misses originally, 54 with this prototype and 38 after planar retriangulation. The retriangulation increased the worst co-polar shift to 13.12 dB. Choosing one symmetry frame also introduced a 0.511 dB jump. Combining equivalent frames smoothly reduced this to 0.000904 dB at the tested offset but doubled evaluations near the tie. Do not integrate this geometry rewrite unchanged. Require preserved seams, holes, thin details, stable illumination sampling and continuity tests. Keep mesh-frame user coordinates unchanged.

### F7 · Coating code, input sampling and the material model have distinct failures

**High · wrong numbers and method limits · confirmed in specified controls.** See [coating report C1–C3](coat/REPORT.md) for exact layers, mesh, equations, precision and code locations. Run `sh run.sh "$GRIM_ROOT"` in a working copy of coat. Relevant code is `coated_skin.py` lines 14–87, `mesh_estimate.py` lines 910–934, 1120–1129 and 1197–1237 and GHOST `twod/geometry.py` lines 158–170.

- **Exact zero.** A mixed table with perfect-metal rows should match bare metal on those rows. At 10 GHz, 90°/0° VV and HH the example returned −37.227 versus −23.845 dBsm bare, depth 41.51 dB. Handling literal zeros through facets, currents, edges and bounces eliminated six of 144 co-polar and three near-null VH misses. Nonzero rows stayed bitwise identical. Scope the fix to the tested uniform setting pending mixed-block and hybrid checks.
- **Sampling.** Four impedance knots gave −1.756 versus +6.626 dBsm at 6 GHz, 0°/90° HH on the metal-backed plate, depth 4.32 dB. With 257 knots the maximum error was 0.00735 dB against exact normal rows. Nine knots were worse than four in the worst case. Evaluate the input at requested frequencies where possible.
- **Missing angular information.** Two distinct synthetic stacks with identical normal-incidence data differed by 12.656 dB in the independent oblique aperture calculation at 8 GHz, 0°/15° HH. The predicted levels were −37.683 and −50.339 dBsm, depths 47.59 and 60.25 dB. GRIM gave −45.936 for both. A known-stack facet prototype matched the independent traveling-wave boundary solution times the analytic aperture integral to 7.31 × 10⁻¹⁶ m with 39% extra CPU on the small tilted fixture. This requires actual layer or angular data. It excludes finite-body diffraction and repeated coated reflections.

### F8 · A paired run comparator for cross-examination

**Medium · workflow · confirmed prototype behavior.** [Instructions](compare/README.md) · [Example comparison](compare/demo/comparison.csv) · [Input manifest](compare/demo/inputs.json). The script reads the current response fields and provenance produced by `mesh_estimate.py` lines 1519–1669 and 1711–1748. It never writes to the application or either input. In compare, run `python test.py` and the exact example in its README. The bundled four-fin and cup pair covers 216 samples at 5 GHz. Reordering did not change the comparison. Twelve missing cells remained explicit. Mesh digest, duplicate azimuth, solver-mode, reversed check pair and preexisting output failures were caught.

The tool reports B minus A and an optional second pair. Its depths use one shared peak across inputs to simplify comparison. It cannot authenticate a supplied result, infer missing material data or tell whether the estimated sign is physically correct. It reads entire arrays. Use trusted files and preserve the mesh, solver revision and material inputs with each study.

## Implementation order

1. Correct per-frequency path selection and literal zero handling first. Require complex invariance tests in addition to level checks, and retain failures at numerical zeros.
2. Keep the geometry prototypes as regression tests. The alternate-diagonal and symmetry-boundary cases rule out adopting them wholesale.
3. Use the paired comparison on matching inputs. Keep unsettled cases visible and check attachment changes against a separately refined solution where the decision depends on a few dB.
4. Evaluate the full-wave path on closed conducting models with conditioning, quadrature, mesh and formulation checks. Reuse blocks only after establishing equivalence on the actual family. Obtain separate references or measured data for open ducts, real engine terminations and coated vehicles before extending those conclusions.

## Verify the package

Run `python -B replay.py` at the extracted root. See [the detailed guide](maxwell/README.md) for dependencies and fresh numerical runs. The original numerical data, source, HTML viewer, comparison example, configuration-specific reports and build scripts are included. CPU times come from a shared four-CPU environment and are indicative. All prototype changes were confined to the experimental harnesses.
