# PO Solver cross review 2

[Issue 81](https://github.com/14cole/20261028_GRIM/issues/81) · [Handoff and trial patch](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8202919313) · [GRIM version tested](https://github.com/14cole/20261028_GRIM/commit/c7edff98ee165cc1e925faa015015b7656e497e1) · [Round 1 reference code](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW)

**The tests do not establish 3 dB accuracy on finned vehicles or a reliable minimum difference for comparing designs.** On the measured Austin aircraft, 1,194 of 2,166 PO levels missed by more than 3 dB. On the small 1 GHz numerical controls, none of 15 VV ranking thresholds that achieved 90% on the training families retained 90% on the held-out families.

Three findings affect how to use the results.

- **Implementation.** The [joint search](R8/JOINT.md) changes with the frequency list, even with one bounce. The [outline search](R11/README.md) accepted a 100.25 mm radius on a 48.97 mm body. These defects have deterministic reproducers.
- **Method.** The [trial patch](R8/README.md) improved isolated double reflections on a corner. It lost three net passes on total return. The [complete F6 replay](R8/F6.md) also lost four net passes on the four-fin control. Better repeatability on the example rocket did not establish greater physical accuracy.
- **Reference quality.** [Measured targets](R5/README.md) carry between-model spread. [Full-size calculations](R4/README.md) failed the mesh test. A small change between two meshes can hide a large error. Keep the measured comparisons, numerical controls and exact transformation laws separate.

## Findings and issue comments

Each report links the supporting data, figures and reproduction commands. The last column links each publication in order within a study. Later supplements expand the earlier samples.

| Report | Verdict and scope | Issue 81 |
|---|---|---|
| [R1 · Complex residuals](R1/README.md) | On 4,817 screened looks the GHOST option cut misses from 2,356 to 1,949. The projected images cannot uniquely rank eight overlapping mechanisms. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204412481) |
| [R2 · Coupling](R2/README.md) | Restricting a complete inverse failed even on unchanged geometry. The corrected matrix identity passed 592 checks. Local subtraction missed the 0.5 dB target on most rotational controls. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204413418) |
| [R5 · Measured almond](R5/README.md) and [aircraft](R5_aircraft/README.md) | PO missed 1,071/2,166 on the almond and 1,194/2,166 on the aircraft. The external Codex EFIE missed 38 on the almond. UT Austin's ARCHIE-AIM missed 85 on the aircraft. Neither target qualified for GHOST. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204461687) |
| [R4 · 96 × 8 in reference](R4/README.md) | Median last EFIE movement was 3.60, 5.50 and 7.33 dB at 3, 5 and 10 GHz. No PO frequency trend can be inferred. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204706239) |
| [R3 · Grazing VV](R3/README.md) | The proposed extrapolation from the zero-thickness limit lost 20 net passes at 1 GHz on finite wings and broke even at 3 GHz. The comparison to the other proposal is analytical. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204523667) |
| [R6 · Ranking](R6/README.md) | Across 60 variants, resolved held-out single looks were ordered correctly 60.9% VV and 63.8% HH. The 30° averages scored 58.7% and 60.3%. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204734610) |
| [R7 · Prediction](R7/README.md) | Cancellation missed 155/413 VV and 428/630 HH wing errors. In a separate test the best proximity rule flagged every look on the training grid. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204524644) · [2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204916018) |
| [R8 · Joint](R8/JOINT.md), [bounces](R8/README.md), [F6](R8/F6.md), [zero ohms](R8/BATCH.md) | The combined trial reduced large co-polar shifts from 113 to 91 on the example. Flipping diagonals still caused seven. A zero-ohm frequency affected neighboring coated samples by up to 0.0096 dB in the box test. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204343947) · [2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204462774) · [3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8205014310) |
| [R9 · Coatings](R9/README.md) and [whole example](R9_facets/README.md) | The exact direct wedge check passed. Changing only the facet reflection moved 10/1,440 example levels over 3 dB, all more than 40 dB down. Whether these changes helped remains unknown. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204652781) · [2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204707539) |
| [R10 · Round cavities](R10/README.md) and [square bend](R10_bend/README.md) | Automatic bounces missed 145/288 against direct GHOST and 123/244 against the full-wave control for a small two-turn duct below cutoff. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204609866) · [2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204708722) |
| [R11 · Generated meshes](R11/README.md) | No crashes in 1,000 geometry checks. There were 31 excessive radii and three missing right-angle edges. On ten fixtures, 24/560 turns and 7/560 mirrors moved levels over 3 dB. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204651637) · [2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204914975) |
| [R12 · Timings](R12/README.md) | The two cache trials preserved every complex value. The faster C trial changed rounding. Its Windows x64 DLL cross-compiled and was not run on Windows. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204764581) |
| [R13 · Window](R13/README.md) | Six saved jobs matched the headless results byte for byte. Only five transferred to Plotting together. The scripted Linux Qt test reached the Assembly handoff. | [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204610885) |

## What remains open

There is no validated GHOST and triangular-current junction solver, no demonstrated size limit at 32 or 64 GB and no converged full-size finned reference. The original five EMCC measurement files lacked a verified redistribution source. The Austin work used the authors' [licensed release](R5/AUSTIN_LICENSE.txt). No separate Codex aircraft full-wave run, finite coated finned reference, general duct correction or transferable ranking rule is claimed. The round cavity models use closed end faces. The random survey uses a closed fairing in place of a flow-through scoop. R12 and R13 use three isolated fin solids on the full requested sampling grid. The window test stops before building an assembly.

## Reproduction

Use a checkout of this branch and run from the repository root. The review adds files only under `PO_REVIEW_2/`. No application changes are required. The reports identify the source and builder of each comparator. The independent Codex solvers live outside GRIM. Direct GHOST comparisons use GRIM's own solver. The links to the Austin measured and calculated data are in R5.

The runs used a four-CPU Linux guest with 16 GiB, Python 3.12, project dependencies, NumPy, SciPy, Matplotlib and, where needed, pandas, mpmath, Qt, Exodus support, a C/C++17 toolchain and GNU patch. Several scripts fetch pinned source files if absent. The timing harness uses temporary directories. Repeating a study may replace outputs in its own review directory.

| Study | Command |
|---|---|
| R1, R3, R4, R6, R7 | `bash PO_REVIEW_2/prior.sh R1` with the desired study number. R7 uses the saved R1 arrays. |
| R7 elevation test | `bash PO_REVIEW_2/prior.sh R7-plane` using the saved R3 arrays |
| R2, R5, R9, R10, R10_bend | `bash PO_REVIEW_2/R2/repeat.sh` with the desired directory |
| R5 aircraft | `python PO_REVIEW_2/R5_aircraft/plane.py` |
| R8 joint | `python PO_REVIEW_2/R8/joint.py` |
| R8 corner | `bash PO_REVIEW_2/R8/run.sh` |
| R8 original grids | `bash PO_REVIEW_2/prior.sh R8-F6` |
| R8 batch | `python PO_REVIEW_2/R8/batch.py && python PO_REVIEW_2/R8/batch_score.py` |
| R9 whole example | `python PO_REVIEW_2/R9_facets/compare.py` |
| R11 | `bash PO_REVIEW_2/R11/run.sh` |
| R12 | `bash PO_REVIEW_2/R12/run.sh && bash PO_REVIEW_2/R12/parallel.sh` |
| R13 with independent output check | `python PO_REVIEW_2/R13/window.py && python PO_REVIEW_2/R13/verify.py` |

Azimuth runs from +x toward +y. Elevation increases above the waterline. Signed differences use test minus comparator. Misses use absolute differences strictly over 3 dB. Each study specifies its own peak, frequency grid, reference check and denominator. Totals retain weak returns. Neighboring angles, overlapping windows, symmetric looks and repeated meshes are correlated.
