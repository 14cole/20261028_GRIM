# Independent review of GHOST 2D PR #53 (contact ordering and adaptive compression weighting)

Reviewed: PR #53, branch `ghost-2d/contact-compression`, head `8c9a8199`, against main `a73f6702`.
Host: Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. Windows and macOS were not run here.
Nothing outside this audit folder was changed. Behaviour-changing experiments (other thresholds, other weights, fault
injection, a prototype ordering) are in-memory patches inside `scripts/hx.py`; the product code was run as committed.

## 1. Verdicts

| Item | Verdict |
|---|---|
| PR #53 overall | **APPROVE WITH CONDITIONS** - safe to merge as an opt-in experiment; the default must stay `standard` |
| Contact ordering | **Keep opt-in. Not ready to be the default.** Large, real benefit for one class of geometry; can double the inverse rank on another |
| Adaptive weighting | **Keep opt-in for now; reasonable candidate for the default** after a Windows soak. Mathematically a strict tightening, small cost |
| Default mode vs main | Bit-identical on everything compared |

Conditions:

1. The default stays `standard`. Contact ordering must not become the default until finding H2 is fixed.
2. The documentation should say that the contact rule only acts when the gap lies along a coordinate axis at the median
   cut (finding M1), and that it can raise the inverse rank on stacked or layered bodies (H2).
3. The accuracy claim "6 of 6 pass" should be reworded: the field threshold of 1e-10 is at the noise level of the
   comparison and is failed by `both` on other geometries (M3). Backward error is the meaningful criterion.

## 2. Findings by severity

### Critical
None.

### High

**H1 (pre-existing on main, not caused by this PR). Near-contact gap aligned with the median cut: inverse rank grows with
problem size, the memory forecast is exceeded, and the solve fails outright at about 22k unknowns.**
`bridge60` scaled in panel count and frequency together, 1 thread, 72 angles:

| Unknowns | standard (= main) | both |
|---|---|---|
| 4,473 | 36 s, 370 MiB, inverse rank 460 | 30 s, 280 MiB, rank 97 |
| 10,993 | 132 s, 1,229 MiB (forecast 1,150), rank 1,074 | 78 s, 620 MiB, rank 107 |
| 15,343 | 243 s, 2,112 MiB (forecast 1,769), rank 1,481 | 119 s, 908 MiB, rank 113 |
| 21,873 | **fails**: `HierarchicalCapacityRejected: Off-diagonal rank exceeds 2048`, no dense retry fits | 194 s, 1,253 MiB, rank 120 |
| 30,579 | **fails** the same way | 276 s, 1,896 MiB, rank 126 |

With 4 threads at 15,343 unknowns: standard 201 s and 2,347 MiB (33 % above its forecast), both 69 s and 1,116 MiB.
The same body rotated by 20 degrees solves on the standard ordering at 21,873 unknowns in 176 s with rank 131, so the
failure is an artefact of the top-level cut running along the gap, not of the physics. The contact rule removes it.
This is the strongest argument for the feature: it is a robustness fix for a main-branch failure, not only a speed-up.

**H2 (new, contact mode only). The rule also fires where the cut merely crosses several finely meshed surfaces, and then
doubles the inverse rank.** Four stacked dielectric slabs with 0.6 mm gaps (`gen.py slabs count=4`), 1 GHz:

| Unknowns | standard: rank, inverse MB, factor s, total s | contact: rank, inverse MB, factor s, total s |
|---|---|---|
| 3,552 | 143, 121, -, 19 | 222, 132, -, 19 |
| 7,012 | 184, 300, 6.6, 43 | 361, 331, 8.1, 45 |
| 14,192 | 312, 802, 20, 120 | 639, 890, 28, 132 |
| 28,248 | 556, 2,236, 73, 379 | **1,169**, 2,563, 122, 446 |

The rank under contact ordering is consistently about twice the standard rank and grows at the same rate, so the
contact mode reaches the 2,048 cap at roughly half the problem size: the rule can cause the very failure it cures.
Cause: the test "at least 64 and 6 % of unknowns within 2 % of the span on each side, with neighbours on the other
side" is also satisfied by the two halves of one continuous surface on either side of the cut. With eight faces
crossing the cut there are enough such points. Nothing in the rule checks that the close pairs extend *along* the cut.
With an 8 mm gap between the same slabs the rule does not fire and nothing changes.

### Medium

**M1. The contact rule only acts for gaps along a coordinate axis.** Rotation sweep of `bridge60` and `bodies600` in
contact mode: the rule fires at 0 and 90 degrees and at no other angle tested (5, 10, 20, 30, 45, 60, 75). This is not
harmful - once rotated, the standard ordering is not pathological (ranks 90 to 131) - but Codex's `tilted60` keeps rank
158 where a looser fraction (2 %) or a longer reach (5 %) gives 92. Parallel slabs rotated by 7.3 and 45 degrees, a
17 degree wedge gap, curved concentric faces and a curved shell hugging a body: no trigger, no change.

**M2. The thresholds sit on cliffs.** In-memory re-implementation with parameters (the default setting reproduces the
built-in results exactly):

| Case | default 512 / 2 % / 64 / 6 % | variation | inverse rank |
|---|---|---|---|
| bridge600 | 229 | fraction 2 % | 114 |
| bridge600 | 229 | reach 5 % | 102 |
| tilted60 | 158 | fraction 2 % or reach 5 % | 92 to 93 |
| bodies600 | 98 | fraction 12 % or reach 0.5 % | 287 (rule off) |
| bridge60 | 97 | minimum cluster 2,048 | 246 |
| r_slab0 | 84 | reach 1 % or minimum cluster 1,024 | 107 (rule off) |

A factor of two in any one threshold moves the inverse rank by a factor of two to three on these cases.

**M3. The field-agreement threshold of 1e-10 is at the noise level of the comparison.** Field error against dense LU on
the identical mesh, relative to the dense peak: `r_slab0` standard 6.3e-11 but both 1.27e-10; `slab7` standard
1.37e-10; four slabs contact 2.96e-10; `hug` contact 1.02e-10; coated egg (condition 2.7e6) standard 7.6e-10 and both
3.6e-10; at 11k unknowns all modes sit at 6e-11 to 8.5e-11. These errors follow the condition number times the backward
error (the dense reference itself is only good to about condition times 1e-16), not the compression mode. "6 of 6 pass"
is true for Codex's six cases and not a property of the method.

**M4 (pre-existing). The compressed solve is not reproducible run to run on some inputs.** The curved near-contact case
(`r_hug.geo`, 5,104 unknowns) in standard mode, four identical runs: 27, 27, 53 and 79 s, with one or two
factorizations per polarisation chosen differently each time; an earlier pair of runs gave all-row backward errors of
2.2e-14 and 2.8e-12 for the same input and the same ordering. The validation rows are drawn from `secrets.randbits`,
so acceptance of the first operator is a random event. In weighted mode all four runs took 27 to 28 s with one
factorization. `bridge60` and `bodies600` were bit-identical between runs and between 1 and 4 threads.

**M5 (pre-existing, unchanged by the PR). Sampled validation cannot see an isolated wrong coefficient.** Section 6.

### Low

* L1. Weighting does not give row-relative accuracy; it narrows the gap. Worst relative row error of the operator on
  `bodies100mm`: 9.9e-10 standard, 1.1e-10 weighted, 1.7e-12 with full equilibration (`weight=1,1,1e6`) at +3 % storage.
* L2. `GHOST_HMATRIX_EXPERIMENT` is read inside `ClusterTree`, so an invalid value is only reported when the H-matrix
  path is taken. Dense and tiled solves ignore a typo silently (by code reading; the H-matrix path raises as intended).
* L3. In contact mode the middle child is contiguous but the other child is two disjoint outer parts whose bounding box
  encloses the first. Kernel evaluations rise by up to 20 % on `bodies600` (7.0 M to 8.4 M) and operator storage by up
  to 7 %; this is small beside the inverse saving but is the price of the construction.
* L4. Contact mode makes the memory forecast very conservative (forecast 2,301 MiB, used 1,253 MiB at 22k).

## 3. Adaptive weighting: mathematics

* The extra multiplier is `clip(0.5*sqrt(max/local), 1, 8)`, computed from the largest scaled near-field coefficient of
  each row and column. It is never below one.
* Every truncation and acceptance test in both fitting paths (direct SVD tail, cross-approximation probe residual,
  recompression tail) is an absolute bound in the scaled units. With weights of at least one, a fit that satisfies the
  bound in the more heavily weighted units also satisfies it in the original units. **There is no hidden relaxation of
  any existing criterion**, for strong rows as well as weak ones.
* The weights are divided out of the factors afterwards, and validation uses the original scales. Measured: the
  sampled and all-row operator errors in the original units are equal or smaller in weighted mode in every case.
* Rank selection: far-field ranks rise by 1 to 5, operator storage by 0 to 4 %, kernel evaluations by -2 to +6 %.
  Time is within run-to-run noise.
* It is a no-op for PEC and impedance bodies (identical results to the last digit), because all rows have the same
  strength. It acts on dielectric, magnetic and coated bodies.
* The square root and the cap of 8 are heuristic. Alternatives measured against dense LU (`tables` and
  `raw/wt_*.json`): full equilibration gives the best row-relative accuracy at +3 % storage on the two-body cases but
  +9 % storage, +36 % kernel evaluations and +22 % time on the cambered foil. The PR's choice is a defensible low-cost
  compromise. A more principled version would weight by the full row norm (already available from the norm pass) with
  a larger cap; I would treat that as a follow-up, not a condition.

Effect on Codex's equilibrated backward error (limit 1e-12): `bodies100mm` 1.65e-12 to 2.1e-13, `bodies600` 1.54e-12 to
1.7e-13, thin slab 2.15e-12 to 2.9e-14, two separate bodies 1.08e-12 to 1.8e-13, `bodies600` at 10,780 unknowns
1.23e-12 to 1.8e-13, coated egg 1.21e-12 to 1.4e-13. Every "miss" on main is a weak row approximated to an absolute
rather than a row-relative tolerance (row-norm range about 7,000 on `bodies100mm`); the effect on the far field is of
order 1e-11 of the peak and has no physical significance.

## 4. Verification of Codex's claims

| Claim | Result |
|---|---|
| main fails 3 of 6 thresholds: 1.65e-12, 1.54e-12, field 1.80e-10 | Reproduced to the digit |
| contact 4 of 6, weighted 6 of 6, both 6 of 6 | Reproduced |
| worst combined 3.51e-13 and 1.65e-11 | Reproduced (3.51e-13, 1.64e-11) |
| inverse rank bridge60 460 to 97, bodies600 287 to 98 | Reproduced exactly |
| bridge60 48.19 to 39.70 s, 361 to 272 MiB | 36.0 to 29.9 s (-17 %), 370 to 280 MiB (-24 %) |
| bodies600 26.25 to 25.24 s, 366 to 328 MiB | 19.9 to 19.4 s (-3 %), 374 to 336 MiB (-10 %) |
| bodies100mm weighted 23.45 to 23.72 s, 290 to 292 MiB | 16.5 to 16.4 s, 298 to 300 MiB |
| foil2 27.62 to 26.13 s, 321 to 327 MiB | 19.2 to 18.2 s, 329 to 335 MiB |
| 87 tests | 87 pass on Linux in default mode and with the variable set to `both`; Windows CI run 49069515658 is green for the head |

Timings are medians of three fresh-process rounds in rotated order with nothing else running (`tables/timing_small.md`).
My machine is faster in absolute terms; the ratios agree.

## 5. Accuracy against dense LU on identical meshes

All four modes plus main, six stress cases, 72 angles: `tables/accuracy_six_cases.md`. Further: 15 contact-robustness
geometries (`tables/contact_robustness.md`), 14 formulation cases (`tables/em_breadth.md`), two cases at about 11k
unknowns (`tables/accuracy_11k.md`), bistatic (`tables/bistatic.md`).

Coverage: PEC, impedance, lossy dielectric, lossy magnetic, coated, two-body PEC, comb, multiscale, resistive sheet
alone, sheet on PEC, sheet on dielectric, mixed bodies, cards joining two dielectrics, a free tapered card beside a
dielectric face, permittivity 12 next to lossy magnetic material, P1, P2 and P3, monostatic and bistatic.

Across all of these and all modes: all-row physical backward error at most 5.5e-13 except the one unlucky standard-tree
run in M4 (2.8e-12); far field within 7.6e-10 of the dense peak (worst is the coated egg at condition 2.7e6, standard
mode). No mode produces a physically meaningful difference: 1e-9 of the peak is about 1e-8 dB. Reciprocity, energy and
invariance are inherited from agreement with dense LU at this level and were not tested separately.

## 6. Validation weakness and fault injection

Synthetic Hankel kernel on two curves, 3,072 unknowns, product code unmodified, 16 trials per row (`scripts/fault.py`):

| Fault added to the true matrix | standard | weighted |
|---|---|---|
| one isolated far coefficient, 1e-2 | accepted with the error in 13 of 16; found by the fit in 3 | identical |
| one isolated far coefficient, 1e-6 | 13 of 16 accepted with the error | identical |
| one isolated far coefficient, 1e-9 | 9 of 16 accepted with the error | identical |
| one whole row of a far block, 1e-4 or 1e-9 | fit captured it 16 of 16 | identical |
| smooth rank-one term over one block, 1e-6 or 1e-9 | 16 of 16 | identical |
| far block scaled by 1 + 1e-6 | 16 of 16 | identical |

* Codex's observation is confirmed and is **pre-existing**: it is the same on main, and weighting does not change it.
  Validation rows never rejected anything in these trials; structured faults were simply fitted correctly.
* False acceptance of an isolated wrong coefficient is close to certain: it is seen only if its row is one of the
  roughly one-per-leaf validation rows, about 1 to 2 % per build.
* Sensitivity on a real operator (`bridge60`, coefficient changed inside the fit, `raw/spike_*.json`): an isolated
  error of 1e-2 moves the far field by 1e-5 to 1e-4 of the peak; 1e-6 moves it by 1e-9 to 1e-8. Nothing in the solver's
  own gates reacts.
* Any check that reads fewer than all coefficients cannot guarantee detection of a single wrong entry. Random probe
  vectors per block need every coefficient of the block and cost as much as dense assembly. What is cheap: add the same
  number of exact random **columns** to the validation (a few tenths of a second at these sizes). That turns any fault
  confined to one row into a certain detection and costs nothing in accuracy. An isolated entry stays undetectable; the
  protection there is that far-field kernel entries are smooth by construction and near-singular entries live in the
  exact near blocks.

## 7. Large-scale scaling (the 1-thread series; `tables/scaling_1thread.md`)

Ordinary geometry (`bodies100mm`, rule does not fire, so `both` = weighting only):

| Unknowns | standard s / MiB | both s / MiB | inverse rank |
|---|---|---|---|
| 10,780 | 49 / 695 | 47 / 701 | 77 |
| 15,068 | 71 / 1,080 | 70 / 1,088 | 81 |
| 21,500 | 127 / 1,422 | 131 / 1,422 | 84 |
| 30,076 | 202 / 2,250 | 209 / 2,271 | 87 |

No regression from weighting at any size (within 3.5 %, memory within 1 %).

Near-contact without a card (`bodies600`, 0.6 mm gap):

| Unknowns | standard s / MiB / rank | both s / MiB / rank |
|---|---|---|
| 10,780 | 77 / 1,101 / 617 | 59 / 807 / 105 |
| 21,500 | 196 / 2,294 / 640 | 151 / 1,671 / 113 |
| 30,076 | 290 / 3,477 / 638 | 247 / 2,601 / 116 |

Near-contact with a card across a 60 micron gap (`bridge60`): table under H1. Far-field differences between modes at
these sizes are 1e-10 to 5e-10 of the peak. Dense audits at about 11k unknowns: all-row backward error at most 2.7e-13
in both modes. No dense fallbacks, no GMRES columns and one factorization per polarisation in every large run.

There is no large-scale regression of the earlier admissibility kind for the geometries where the rule fires
correctly. The large-scale risk is H2.

## 8. Regression and production safety

* Default mode against main: far fields bit-identical (`bodies600`, `bridge60`), and all metrics of the six audits
  identical to the last printed digit.
* Dense solve with the variable set to `both`: bit-identical to main. Tiled and dense-hierarchical backends call
  `spatial_order` without the flag (code reading) and the full test suite passes with `both`.
* Operator, inverse and forecast trees come from the same flag; the factor raises if the permutations differ.
* `both` twice: bit-identical. `both` with 1 and 4 threads: bit-identical.
* Invalid value: `ValueError` on the H-matrix path (see L2).
* Weighted workspace forecast (+16 bytes per unknown): measured peak rises by 0.3 to 2 %.

## 9. Recommended corrections

1. (H2) Before the contact rule can be a default: require the close pairs to extend along the cut. For example, bin
   the strip along the secondary coordinate in bins of one reach and require occupied bins covering most of a length of
   many reaches; eight isolated face crossings fail that test, a facing gap passes it. Add the stacked-slab case to the
   benchmark geometries with an assertion that the inverse rank does not rise.
2. (H1) Independently of this PR, make main fail more gracefully or warn: the forecast is exceeded by up to 33 % before
   the capacity rejection. At minimum document that a gap along the median cut is the trigger and that contact mode or
   a small rotation of the geometry avoids it.
3. (M1/M2) Either accept the axis-aligned scope and document it, or replace the fixed 6 % fraction by a criterion on
   the length of the facing region. A prototype that picks, at each large split, the axis-aligned cut with the fewest
   close pairs (`hx.py cut=512,.02`) gave rotation-independent ranks (bridge60 126, tilted60 124, bridge600 192, four
   slabs 158) but inflated operator storage up to 3.5 times because the clusters become elongated. It is recorded as a
   negative result; Codex's construction is better for the cases it recognises.
4. (M3) Report backward error as the acceptance metric; report field agreement as information with the condition number.
5. (M4) Use a recorded, reproducible seed for the validation rows by default.
6. (M5) Add exact random columns to the sampled validation.
7. (L2) Validate the variable once at option parsing.

## 10. Should each optimisation become the default?

* **Adaptive weighting: remain opt-in in this PR; promote to default in a follow-up** once it has run on Windows across
  the regression set. It never loosens anything, costs a few per cent of storage, removes every equilibrated
  backward-error miss I found on main, and removed the random refits on the curved near-contact case.
* **Contact ordering: remain opt-in. Do not make it the default and do not remove it.** It is the only thing that
  solves the axis-aligned near-contact bridge above about 20k unknowns, but as written it doubles the inverse rank of
  layered structures. Fix H2 first.

## 11. Limitations

* Linux only. Windows results come from the hosted CI run, which I did not re-run.
* Single-thread timings; one 4-thread check at 15k unknowns. Large-scale runs were single runs, two streams at a time.
* Above 11k unknowns there is no dense reference; accuracy there is the solver's sampled backward error plus
  cross-mode field differences.
* The solver's own nondeterminism (M4) means single-run figures for the standard mode can vary.
* Not tested: nested bodies, graded meshes, more than 31k unknowns, P2/P3 with the contact rule firing, the tiled
  backend in isolation, GPU paths, 3D.
* The real-operator fault injection changes a coefficient inside the fit; it measures sensitivity, not detection.
  Detection was measured on the synthetic kernel.

## 12. Reproduction

`PR53` and `MAIN` are detached worktrees of `8c9a8199` and `a73f6702`; `G` is this folder's `geo`, plus the PR's five
benchmark geometries copied next to them. All runs with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`.

```
# H1  main fails at 22k unknowns; contact mode solves it
python scripts/scale.py G/bridge60.geo G/bridge60_x5.geo 5
python scripts/hx.py PR53/tools/GHOST G/bridge60_x5.geo 5 meters compressed out.json exp=standard
python scripts/hx.py PR53/tools/GHOST G/bridge60_x5.geo 5 meters compressed out.json exp=both
# H2  contact rule doubles the inverse rank of stacked slabs
python scripts/gen.py slabs G/r_slab4g.geo h=2.2e-4 count=4
python scripts/hx.py PR53/tools/GHOST G/r_slab4g.geo 1 meters compressed out.json exp=standard step=30
python scripts/hx.py PR53/tools/GHOST G/r_slab4g.geo 1 meters compressed out.json exp=contact step=30
# M1  rotation
python scripts/rot.py G/bridge60.geo G/rot.geo 5
python scripts/hx.py PR53/tools/GHOST G/rot.geo 1 meters compressed out.json exp=contact step=30
# M2  thresholds (minimum cluster, reach, count, fraction)
python scripts/hx.py PR53/tools/GHOST G/bridge600.geo 1 meters compressed out.json exp=contact contact=512,.02,64,.02 step=30
# M3  accuracy against dense on the same mesh
python scripts/hx.py PR53/tools/GHOST G/r_slab0.geo 1 meters audit out.json exp=both step=30
# M4  repeat four times and compare seconds and factorizations
python scripts/hx.py PR53/tools/GHOST G/r_hug.geo 1 meters compressed out.json exp=standard step=30
# M5  validation fault injection
python scripts/fault.py PR53/tools/GHOST out.json n=3072 trials=16 modes=standard,weighted
# six-case audit, timing rounds, scaling series
bash scripts/audit6.sh WORK "bridge60 bodies600 foil2 tilted60 bodies100mm bridge600"
bash scripts/time4.sh WORK 3
bash scripts/scale.sh WORK bridge60 "2.5:standard,both 3.5:standard,both 5:standard,both 7:standard,both"
```

Raw results: `raw/*.json` (one file per run; names give case and mode), `raw/fault.json`, tables in `tables/`.
Generated geometries: `geo/` holds ten of them; the rest are regenerated by the commands in `scripts/rob1.txt`.
