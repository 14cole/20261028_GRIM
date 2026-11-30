# Independent reconstruction of the frontier-review survey

The outcome counts in the handoff reproduce, including the wrong publication on the conductor gap. The prior Codex polygon prototype missed translation reuse in two of Claude's fixtures. Its reported timings measure the actual implementation with those missed hits. They underrepresent the potential of an implementation with a verified shape lookup. A second source of optimism goes in the opposite direction for the Nyström figures: its map and monolithic reference share local quadrature, off-surface TE constraints and polygon panels. Independent Galerkin controls accompany the replay.

## Connected problem

I independently opened each 180-element complex TE and TM array, without importing Claude’s scoring code. Every difference below uses the maximum complex difference divided by the comparison field’s channel peak, and no phase fit. All three held-body frequencies reproduced. The worst disagreement among the three independent Galerkin *meshes* at f* was 1.29e−6 TE and 6.21e−7 TM. On each of the three frequencies the Standard and 1e−3 policies returned fields within 1e−3. The scaled 1e−4 policy refused at all three frequencies. These are a posteriori comparisons on the fixed fixtures.

The 14 reported one-dimension pairs contain no wrong within-target mesh agreement at either target. One detail matters: on the ungraded λ/5 → λ/8 transition the fine TE difference was 1.494e−4 with a 1.652e−4 change. This row is above 1e−4, so the language that all errors were far below 1e−4 is too strong. The change would correctly refuse there. On the all-dimension controller's 0.4 mm PEC case, I find 2.28567e−4 TE and 2.68161e−6 TM change, with 1.26286e−3 and 8.42276e−8 fine errors. The coarse TE error was 1.03601e−3. At the 1e−3 target the 0.5 safety factor fails. These values come directly from the saved arrays.

The 34 re-run corner fields match the archive to ≤4.14e−14 of peak except for two near-mode fields (≤3.33e−12) and two exact-mode fields (9.45e−4 and 1.83e−3). These last two levels reproduce the very large instability, while their fields vary numerically. The complete per-polarization comparisons are in results/recomputed.json.

I also formed an independent area finite-element problem for the first three Dirichlet eigenvalues inside only the *outer* boundary. I recovered the oriented outer edges from held.geo and triangulated a star from the polygon centre with 12, 24, 48 and 96 divisions per fan side. Conforming linear triangles, consistent mass, projected homogeneous boundary conditions and shift-invert sparse symmetric eigensolves did not depend on the Nyström operators. The 55,296-triangle first frequency was 4.348036 GHz. Two successive quadratic-in-spacing extrapolations gave 4.347749 and **4.347647 GHz**, versus Claude's **4.347602 GHz**. The next two extrapolated modes were 5.38476 and 6.76272 GHz. A separate rectangle with analytic modes checked units, boundary conditions and ordering. This supports calling f* the fundamental to the indicated precision. It is an artificial-contour air eigenfrequency; its existence does not imply a resonance of the full lossy coated scattering problem.

## Separated problem

For each candidate and target I computed the first accepted rung and scored the *published* arrays against the finest archived reference. I required reference spread ≤0.2×target, and error plus spread ≤target in both channels to count a correct result, following Claude's plan. The two map scorers actually use different denominators in their successive-resolution checks. The Claude local-map job normalizes by the finer channel's peak; the previous Codex map scorer uses the coarser channel's peak. Using both denominators yielded identical accepted levels on these inputs.

| Across the six cases, overlap excluded | 1e−3 correct / wrong / refused | 1e−4 correct / wrong / refused |
|---|---:|---:|
| Shipping Automatic, scaled six-limit policy | 6 / 0 / 0 | 0 / 0 / 6 |
| Claude's maps | 5 / 0 / 1 | 5 / 0 / 1 |
| Previous Codex maps on Claude's ladder | 5 / 0 / 1 | 0 / 0 / 6 |

Two fresh independent processes ran Claude's unmodified map driver from 8cb6a60 with a single BLAS thread. Repeated-three published level 1 at 1e−3, while near exhausted the ladder. At every saved rung, all TE/TM complex fields reproduced within 2.16e−15 of peak. Outputs for every attempted level are in results/fresh/.

Claude's tight map results agree against the reported references. Both local and monolithic implementations use the same source boundary operators, Gauss meshes, combined-field TM equation and TE interior-point least squares. For cluster7, the tight local map differs from monolithic Nyström *at the same local order/depth* by only 6.39e−9 TE and 1.13e−8 TM at 5 GHz, and by 2.61e−8 and 1.63e−8 at 10 GHz. Similarity to the same mesh confirms translations and coupling but cannot resolve shared spatial or formulation error. The reported high-resolution monolithic comparison and native Galerkin controls are therefore more meaningful than agreement alone. No 1e−4 production field guarantee is established.

## Repeat lookup and measured costs

In the previous Codex prototype a local map is keyed on exact bytes of the centered floating-point vertices, properties and material table. Translating nominally identical shapes can change the last bit when subtracting the new centre. The saved `local_diagnostics` record three maps at every level for rep3 and five for mix5, versus the intended one and three. Claude's implementation rounds centered points to 12 decimal places and gets the intended counts on these fixtures. Neither implementation reuses a map across rotations. The two overlap rectangles are in fact congruent and have the same orientation; eligibility is rejected before any map is built.

I ran a small research alternative. Within the current job, require the same vertex order, electrical properties and materials. Try offsets recovered from corresponding vertices. Reuse only if adding one offset to *every* original world-space vertex reconstructs all submitted coordinates exactly under binary64 addition. Choosing an exemplar only by encounter order initially missed copies when the bodies were listed in reverse order. The final research rule examines lower-magnitude world coordinates first with deterministic tie-breaking. It recovers the known translations at all six orderings of rep3 and all 120 orderings of mix5, with identical membership on the timed fixtures. It rejects a one-ULP vertex perturbation, a material change, a changed boundary type, opposite winding, rotation and a cyclically reordered vertex list. The 12-decimal key merges the one-ULP perturbation in our control; its physical effect was not measured. The forward-floating check is also a representational rule; it cannot infer sub-ULP geometry, translate dispersion tables by physical equivalence, or establish production tolerances for extreme global offsets.

| Fresh single-thread case | Previous → experimental map builds | Numerical CPU time, previous → experimental | Max complex difference from archived fields |
|---|---:|---:|---:|
| rep3, through both accepted levels | 3 → 1 at each level | 2.97 → 1.27 s | 3.37e−15 |
| mix5, L12 and 24 local subdivisions only | 5 → 3 | 2.88 → 2.27 s | 3.84e−15 |

Reported numerical CPU starts after the study imports; the complete process wall and sampled RSS are retained separately. The six jobs ran on one pinned core while other studies shared the host quota. The two rep3 fresh wall sums were 9.20 → 4.33 s. For the single mix5 rung observed wall increased from 5.40 s to 8.97 s despite lower CPU. These observations diagnose redundant local work. They cannot establish a paired uncontended speed ratio against shipping. This alternative changes the research lookup only.

Other cost and reproducibility details:

- Claude's tree monitor samples summed resident sets of the worker and descendants every 20 ms from just before interpreter launch through worker exit. It excludes the external monitor, can double-count shared pages across simultaneously resident processes, and can miss short peaks. `local_s` in tmap includes assembling, solving both local polarizations and integrating moments; the public table label “local assembly” covers more than assembly.
- The reported previous Codex peak memory always takes the largest of all three rungs, even if the second rung published. Charging through publication gives **121.67 MiB vs the reported 123.32** on rep3 and **122.85 MiB vs 134.80** on cluster7 at 5 GHz, both at 1e−3. Time charging through publication works. On deterministic overlapping-disk refusals the external Codex run script launches all three rungs; a production eligibility check could stop earlier. The separately timed grouping row describes selecting the monolithic group; if attempted after a failed map ladder the earlier attempt must also be charged.
- The supplied `run_t2_mine.sh` does not launch the fallback (10,14) cluster reference after the (12,16) worker is killed, and `run_t1_ctrl.sh` does not invoke the later twin coarse/fine jobs. The exact missing commands are in the original .tree.json records, including `python cx_ref_ghost.py 5 4 1 results/t1c/twin_coarse`, `python cx_ref_ghost.py 8 8 2 results/t1c/twin_fine`, and `python t2_job.py mono cluster7 10 10 14 results/t2/mono_cluster7_10_10_14` (similarly at 5 GHz). The shell drivers skip any existing tree record, including a failed run; use fresh output paths when testing repair. The 13,638 MiB in the 10 GHz killed-worker record is 13.32 GiB; the original survey's conclusion that the run exceeded the available job memory still has direct support from the failed process and cgroup context. A SIGKILL alone does not determine its cause.

## Separate native Galerkin checks

I rebuilt all six separated cases with independent P2 and P3 boundary meshes on the exact polygons. Each of 18 fresh jobs used the production native dense path, fixed input edge segments, its quality and condition gates, and 180 complex monostatic angles in both channels. The three meshes used P2 at 12 panels per wavelength and seven corner layers, P3 at 10 and eight layers, and P3 at 16 and eleven layers. Their corner ratios were 0.55, 0.50 and 0.54. The fine P3 fields are the comparison below. Columns give the larger of the two polarization differences, divided by the fine P3 peak in each polarization. P2 and P3 spreads include different mesh density and basis degree and are empirical.

| Case | Coarse P2 to fine P3 | Coarse P3 to fine P3 | Survey monolithic Nyström to fine P3 | Claude maps at 1e−4 to fine P3 |
|---|---:|---:|---:|---:|
| rep3 / 5 GHz | 1.21e-05 | 8.51e-07 | 1.22e-07 | 8.47e-07 |
| uniq3 / 5 GHz | 4.63e-05 | 3.86e-06 | 6.35e-07 | 7.88e-07 |
| mix5 / 5 GHz | 3.1e-05 | 2.74e-06 | 4.83e-07 | 5.98e-07 |
| near / 5 GHz | 1.15e-05 | 6.7e-07 | 8.79e-08 | refused |
| cluster7 / 5 GHz | 9.58e-05 | 9.93e-06 | 2.28e-06 | 2.83e-06 |
| cluster7 / 10 GHz | 5.81e-05 | 6.36e-06 | 1.5e-06 | 1.82e-06 |

All six shipping fields at 1e−3 remain within that target. All five tight-returning local-map fields remain within 1e−4 of our independently constructed fine P3 results. The near pair again has no tight return. The lower-resolution P2 control is coarser still; on some cases its difference exceeds the study's optional 0.2×target limit for calling a single-code reference sufficient. We give the actual spreads and independent-operator differences. These fields strengthen the six-fixture numerical finding and establish no general error bound.

## Reproduction

From this directory use the archived Claude checkout preserving its audit directory layout, production main at 394f782, and the extracted previous discretization-frontier study.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python score.py "$SURVEY" --prior "$PREVIOUS_STUDY"
python fresh_jobs.py "$SURVEY" "$GRIM_ROOT"
python identity_jobs.py "$SURVEY" "$PREVIOUS_STUDY/multipole" "$GRIM_ROOT"
python mode.py "$SURVEY/inputs/held.geo"
python verify.py
python verify_cluster.py "$SURVEY" "$GRIM_ROOT"
python verify_cluster.py "$SURVEY" "$GRIM_ROOT" --score
```

Here SURVEY is audits/claude-2026-11-30/frontier-review at 8cb6a60. The fresh production computations use Linux, the shipped native operators and a single compute thread. Windows and a physical 32 GB desktop were untested. All tests were for engineering fixtures and the small clusters described here.
