# What geometry-based placement buys on two new drawings

**Native fixed P3 reached a useful accuracy–cost tradeoff on an unequal pair of conductors with a skew gap.** At a measured 1e−5 complex-field target the complete rule job took 2.59 s / 162 MiB and used 310 panels. A uniform 180-PPW job also met that target against both references, narrowly in TE, at 6.96 s / 353 MiB and 690 panels. This is a 2.69× fixed-solve speed ratio on one geometry. On a separate stepped dielectric, ordinary Automatic and a coarse uniform P3 solve both reached 1e−4 faster than the rule. Four collinear primitives per original side made the rule substantially more expensive on both objects with no change in the physical drawing.

## Inputs, metric and references

The dielectric is a nine-sided, reentrant cross-section in air at 5.4 GHz, with relative permittivity 3.15−0.16i and permeability 1.18−0.055i. The 4.8 GHz slot consists of a PEC quadrilateral and an unequal PEC pentagon. Their facing boundaries start 0.55 mm apart and diverge. The fixtures and initial comparison plan were specified before scoring. Every solution contains TE and TM complex fields over 180 monostatic incidences at 0–358° by 2°. For each polarization we take the maximum absolute complex difference and divide by that reference's own peak. Each accuracy classification requires both polarizations against **both** references.

The boundary reference is shipping P3 at nine local panels per wavelength and eleven endpoint layers, cross-checked with eight PPW and twelve layers. It shares the candidate's boundary-integral family. The independent reference uses a conforming triangular quartic FEM and an outgoing cylindrical-wave exterior, at nineteen PPW and thirteen endpoint layers, cross-checked at fifteen PPW/eleven layers. Between the fine volume and boundary references the discrepancies were 2.23e−7 TE / 9.40e−8 TM on the step and 1.39e−6 / 8.85e−7 on the slot. Their last respective volume refinement moved the slot result by 2.82e−6 / 1.30e−6. Differences close to these values should be read as agreement at the reference floor. [Protocol](PLAN.md) · [Literal fixtures](fixtures.py) · [All reference steps and scores](summary.json)

## Cost at comparable field accuracy

For uniform fixed P3, PPW controls the maximum panel length in the shorter adjacent local wavelength. The rule uses five local panels per wavelength, eight dyadic endpoint layers, projections of nearby vertices onto opposing edges and facing-panel bisections. Both fixed methods solve the full native Galerkin systems with discrete quality checking. They publish fixed-mesh fields. The subsequent field scores are offline measurements. Only Automatic ran the mesh search and shipping mesh-change certification.

| Natural drawing and method | Panels | Largest system | TE / TM discrepancy vs quartic FEM | TE / TM discrepancy vs fine boundary | Wall / worker peak |
|---|---:|---:|---|---|---|
| Step, shipping Standard Automatic | 250 | 500 | 4.26e−5 / 7.14e−5 | 4.28e−5 / 7.15e−5 | 1.85 s / 116 MiB |
| Step, uniform P3 at 12 PPW | 112 | 672 | 2.24e−5 / 2.57e−5 | 2.23e−5 / 2.58e−5 | 1.65 s / 124 MiB |
| Step, rule P3 | 219 | 1,314 | 2.72e−7 / 3.11e−7 | 1.48e−7 / 2.60e−7 | 3.46 s / 174 MiB |
| Slot, Standard Automatic | — | — | refused | refused | 1.44 s / 112 MiB |
| Slot, uniform P3 at 100 PPW | 403 | 1,209 | 4.59e−5 / 4.28e−6 | 4.66e−5 / 3.45e−6 | 3.32 s / 199 MiB |
| Slot, uniform P3 at 180 PPW | 690 | 2,070 | **8.81e−6 / 1.60e−6** | **9.50e−6 / 8.13e−7** | **6.96 s / 353 MiB** |
| Slot, uniform P3 at 270 PPW | 1,009 | 3,027 | 3.74e−6 / 1.29e−6 | 4.41e−6 / 4.29e−7 | 9.70 s / 613 MiB |
| Slot, rule P3 | 310 | 930 | **1.97e−6 / 8.98e−7** | **1.53e−6 / 1.55e−8** | **2.59 s / 162 MiB** |

For the step, both the 12-PPW and Automatic results meet 1e−4 yet miss 1e−5. At 1e−5 uniform P3 at 48 PPW also succeeds on 386 panels, with worst discrepancy 2.33e−6 across both references. Its single 18.18 s measurement was in the initial, more contended campaign. On the slot, uniform 100 PPW meets 1e−4 but misses 1e−5. The 180-PPW row is the first tested uniform density to meet 1e−5 against both solvers. Its 9.50e−6 TE discrepancy is close to the threshold relative to the reference spread, so this classification cannot promise an exact physical error below 1e−5. The rule and uniform 270 PPW were farther inside the measured target.

Wall time covers launching a fresh Python process, geometry generation and parsing, both solves, quality checks and writing the complete field arrays. Memory is the Linux worker's peak RSS. For the comparable-cost table the rule, step Automatic and step uniform-12, and slot uniform-100 values are medians from the later interleaved pair per method. Slot Automatic uses two baseline refusals. The uniform 180- and 270-PPW costs are one run each. An unknown user's required density would have to be selected in advance or found through additional solves. The quoted fixed-solve ratio leaves those search or validation costs unpriced. All runs used one numerical thread and other studies could run concurrently on the host. [Cost series](comparable.sh)

## Which mesh operations mattered?

For the stepped dielectric, corner-only, projections-only, bisection-only and full-rule geometries and returned fields were byte-identical at the tested 5-PPW/eight-layer settings. Corner grading supplied the entire effect.

For the slot, retaining just corner grading gave 247 panels and **1.97e−2** TE discrepancy against either reference. Enabling projections, with facing bisections off, gave 282 panels and **1.20e−5 TE** against FEM, 1.15e−5 against the boundary reference. Enabling bisections, with projections off, gave 287 panels and **1.40e−6 TE** against FEM, 1.65e−6 against the boundary reference. Full rule with both mechanisms gave 310 panels and the fields in the table. Bisection alone supported the measured 1e−5 target here. Ranking the bisection-only and full solutions by their final few parts per million goes beyond the agreement of the references. [Ablation](ablate.sh) · [Placement variants](place_modes.py)

## Physically identical collinear redraws

Splitting each side into four equal collinear primitives preserves material boundaries, corners, scale and angles. Claude's rule treats all supplied vertices as candidate grading and projection points. On the step the resulting fixed mesh grew from **219 to 651 panels** and from 1,314 to 3,906 unknowns. Initial-series median wall and peak worker RSS grew from 3.12 s / 174 MiB to 15.50 s / 634 MiB. On the slot the counts grew from **310 to 753 panels**, with median cost moving from 3.12 s / 163 MiB to 9.34 s / 405 MiB. Both finer meshes stayed within 1e−5 against both references. There was no corresponding physical change requiring this extra work to reach the tested target.

A construction control removed only the induced collinear vertices within each unchanged material chain before placement. On both drawings the resulting source coordinates exactly recovered the originals, the serialized fixed geometries had identical bytes and all returned fields matched bit for bit. This control does not justify removing a junction, a thin coating endpoint, a physical side assignment or a genuine shallow bend. Standard Automatic on the redrawn slot published with a TE discrepancy of about **1.30%** against both references. It refused the natural drawing. With the tighter six-limit, 1e−3 research mesh-change policy, shipping refused both slot drawings. A Standard publication is a mesh-change decision under that mode's policy. The observed TE discrepancy is not itself a violation of a promised absolute field-error bound.

## Claude’s probe-free ladder

I ran the air-contour guard and the same (6,6), (8,10), (10,14) ladder on the same natural drawings. On the stepped dielectric the guard was 0.0317. Both target policies accepted level (8,10) after a 3.51e−7 TE / 6.01e−8 TM change. That field differed from fine FEM by 2.22e−7 / 9.51e−8 and from fine native P3 by 4.98e−9 / 7.39e−9. The worker took 101.1 s through export and peaked at 863 MiB. On the slot the guard was 0.00412, below the 0.01 cutoff, and refused both policies before any field level at 8.72 s / 174 MiB. The native 310-panel rule produced the accurate field in the table. These experiments support using the alternative solver as a cross-check away from its refusal regions. [Ladder driver](multi_job.py)

## Reproduction and decision

Set GRIM_ROOT to shipping main at `394f782` and SURVEY to Claude's survey-rebuttal folder at `8a05f68`, alongside the requisite older Claude audit directories. Use the release Python environment for shipping and multi.py and the FEM environment for the separate volumetric solves. Run from this study directory. Use a separate writable extraction to regenerate the jobs. The main driver skips previously completed host receipts. Early diagnostic failures caused by an import-name collision are preserved under results/driver-errors and excluded from solver decisions.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python run.py
bash ablate.sh
bash strict.sh
bash comparable.sh
python multi_job.py step
python multi_job.py slot
# In the FEM environment, on the literal inputs from run.py
bash volume_run.sh
python score.py
```

The rule is a promising optional research mesh for an exposed slot demanding tighter accuracy. The two drawings establish neither universally faster arbitrary-geometry solves nor a field certificate. No Windows or physical 32 GB desktop results were acquired.
