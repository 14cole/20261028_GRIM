# Tip-aligned meshes on the 4.4 GHz twin

**The geometry-only mesh resolves the previously mispublished 4.4 GHz twin field at both `1e-3` and `1e-4`.** The detector and mesher saw only literal endpoints, a 1 mm search distance, the requested frequency, 12 points per wavelength and six dyadic end layers. The research controller’s independently scored P3 field and a stand-alone P3 solve through the shipping backend were bit-identical. The ordinary P1 path on the repaired shipping tree refused the custom six-limit policies for both the literal baseline and the aligned input. Named shipping presets are covered by the separate public workflow tests.

The literal 0.30 mm PEC gap, 35 mm overlap, two displaced rectangles, 180 distinct monostatic directions, TE and TM, and two external reference families matched the preceding study. References were copied from `audits/codex-2026-11-30/precision-controller-review/gap` at `22f04f5`. At 4.4 GHz the two Nyström refinements are N10a/N12a and the independent refined Galerkin solves are G18/G26. At 4.0 GHz they are N10/N13 and G26d8/G38d8 for the original twin. `score.py` checks axes and computes all six pairwise reference differences, then compares every public field against all four references. Largest TE/TM four-reference differences at 4.4 GHz were `2.28e-6 / 2.14e-7` of peak, and at 4.0 GHz `1.03e-5 / 5.95e-8`; all below `0.2 × 1e-4`. Values below this scale describe agreement with a specified reference; their printed digits cannot rank the best fine meshes.

## The same physical model under four discretizations

| 4.4 GHz mesh | Submitted / realized panels | Experimental pair max change | 1e-4 pair decision | Actual P3 error TE / TM vs finest Nyström |
|---|---:|---:|---|---:|
| Original, 20 PPW | 8 physical source sides / 146 | `7.773e-4` | refused; publishes outside target at `1e-3` | `1.27347e-3 / 2.075e-5` |
| Freeze the exact successful 4 GHz input | 182 / 260 | `1.319e-5` | passed | `1.46e-7 / 1.09e-8` |
| Detect and regenerate at 4.4 GHz | 190 / 270 | `8.460e-6` | passed | `1.22e-7 / 6.46e-9` |
| Uniform spacing, exactly equal realized solver budget | 222 / 270 | `2.703e-4` | refused | `4.62e-5 / 3.39e-6` |

The frozen 182 input intervals produced the previous 261 actual panels at 4.0 GHz and 260 at 4.4 GHz. This is one identical file; the shipping mesher’s result depends on frequency. Regenerating at 4 GHz recovered the same practical partition and TE error `1.67e-6`. The numeric preprocessor identified two perpendicular projections in the interiors of the long faces. At 4.4 GHz regular spacing alone already placed a knot at these abscissae on this particular input. The projected construction also concentrates points on both sides of those positions; one should not attribute the benefit solely to the presence of an exact knot.

Independent geometry-only enumeration selected an equal realized 270-panel uniform control. It uses the lengths of the eight physical edges to apportion 222 uniform intervals by largest remainder. Each candidate was stopped at panel construction before evaluating any field. The equal-size uniform field was also inside the `1e-4` physical accuracy budget against every reference; its P2/P3 comparison refused at that target. The graded field had a visibly smaller discrepancy. The geometry treatment gives a way of serving this case with the specified accepted pair and a larger accuracy margin. It does not requalify the estimator or make projection indispensable for a numerically accurate single P3 field.

At the same 190 submitted intervals per contour pair and same counts **on each original side**, distributing them uniformly realized 220 shipping panels and gave P3 TE error `1.177e-4` (outside strict target). Keeping the end layers and moving both facing concentration points by +1.2 mm along their faces realized 269 panels and gave `2.06e-6` TE, still within the strict target, with measured pair change `2.25e-5`. The shifted error is within the conservative reference spread of the best aligned result. Corner layers alone without marking the opposing projections built 248 panels and gave `7.00e-5` TE; the pair nevertheless refused at `1e-4`. With native extra grading disabled as a controlled test, equal submitted intervals exactly equaled 190 realized panels. Stand-alone P3 TE error was `5.92e-4` on the uniform distribution, `9.12e-6` on the aligned distribution, and `1.10e-5` on the shifted distribution. The independent fields distinguish local resolution from total panel count.

## Cost, accounting and reproduction

Three fresh complete jobs at 4.4 GHz, target `1e-3`, alternated the ordinary research route (incorrect-for-target) and integrated detection/meshing plus that same route (inside target). Each starts from the original eight-segment file. Median full wall / process peak was **1.61 s / 113.2 MiB** on the ordinary input and **2.77 s / 144.9 MiB** with geometry-derived meshing. Wall ranges were 1.61–1.62 s vs 2.76–2.92 s. Detection and mesh generation took 3.0–3.7 ms inside those processes. Every independent angular field in each three-run arm was bit-identical. A separate stand-alone stock P3 solve on the already generated aligned input took 2.21 s / 139.1 MiB on this Linux host. This is an accuracy/serviceability improvement; it cost more than the failed-accuracy comparison in this example. The timing results cover one machine with other research jobs running.

57 fresh process records cover both frequencies, all six-limit comparisons, controls and repeats. Strict custom P1 runs, specified P3 runs and research comparisons use distinct route labels in `summary.json`. A public mesh refusal records no field. Where a table discusses an underlying P3 field on a refused mesh, it uses a separate, explicitly labeled stand-alone P3 calculation with the shipping algebraic and conditioning gates intact. The shipping numerical source was the repaired tree at `5920254`, byte-identical for GHOST with the merged `cfd8b3f` code. The research route used `22f04f5` and its submitted P2/P3 controller. Both routes used the distributed Linux native libraries, one numerical thread and CPU 1. Windows and a physical 32 GB desktop were untested.

Run from this folder, with a clean output directory for fresh wall times. `run.py` skips existing completed trials. The detector must be extracted at `../detector/facing.py`. The source `inputs/plain.geo`, archived `inputs/frozen4.geo`, and all four reference pairs are included. `generate.py` verifies exact coverage with collinear, nonoverlapping intervals on each original side and retains the local and per-physical-edge partitions in `partition.json`.

```bash
export MAIN=/path/to/merged-main CAND=/path/to/22f04f5 CPU=1
bash complete.sh
python verify.py
```
