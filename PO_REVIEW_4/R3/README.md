# Round 4 R3 · A 1 μm change in step height

**Raising the step by 1 μm changed checked PO by up to 12.016 dB and the finest whole-body EFIE by at most 0.0032 dB across both prisms, while smoothing the joint removed all eight change errors over 3 dB per bounce setting with little gain in absolute accuracy.**

[All levels and signed errors](levels.csv) · [All 1 μm changes](changes.csv) · [Height sweep](profiles.csv) · [Absolute counts](levels_summary.csv) · [Change counts](changes_summary.csv) · [Absolute counts by depth](levels_depth.csv) · [Change counts by depth](changes_depth.csv)

## What changed

* **Implementation defect.** At fixed shape, adding 1.11 GHz to the input can change stock PO at the frequency being scored by 12.017 dB. [Round 3 CheckedJoints](../../PO_REVIEW_3/R5/trial.py) holds this difference below 0.000001 dB. This test is separate from the proposed Round 4 R1 cutoff search.
* **Method limit.** With the scored frequency alone, stock and CheckedJoints coincide to 10⁻⁹ dB. Both switch a step edge off or on as the physical height crosses one wavelength rung's cutoff. At B the effective top rim goes from 20.459 to 119 mm, at D from 6.435 to 71 mm. The weighted low-step lift stays zero. A single closed solid without a joint still jumps by 11.728 dB on B and 4.338 dB on D with one bounce. [Its separate small-step logic](../../GRIM_Backend/po/calculation/small_roundings.py#L422-L445) also has a hard cutoff.
* **Trial.** Use a continuous edge weight on the two-solid joint. It removes the large jumps in this test. At B, 0° HH, it leaves both absolute levels about 8.18 dB low. Keep the two geometry changes as regression tests and study the weight on both paths before considering adoption. A joint-only change would leave a large sensitivity to how the same metal is divided into solids.

![One-bounce height sweeps at the largest CheckedJoints jumps for B and D. Crosses show only the two full-wave heights.](transition.png)

## Test and numerical reference

[Geometry](cases.py) · [Whole-body solves](solve.py) · [PO solves](po.py) · [Weighting trial](taper.py) · [Analysis](score.py)

Codex built these tests and the [external full-wave solver](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell) outside GRIM. The application under review is `c7edff98ee165cc1e925faa015015b7656e497e1`. The reference is numerical. There are no measurements here.

Start with two closed PEC prisms spanning x from −a to 0 and from 0 to b, y from 0 to w and z from 0 to h on the left or h + step on the right. Scale x linearly from 1 at y = 0 to the listed factor at y = w. PO gets 24 triangles with the second prism's face diagonals flipped. B repeats [Round 3](../../PO_REVIEW_3/R5/evidence/jump.csv). D is a new held-out prism with opposite taper, different aspect ratio, frequency and elevation. The transition width was fixed before scoring D. The two physical heights are the cutoff and cutoff + 0.001 mm. The cutoff is 0.1 times the longer of the two wavelength interpolation rungs. Azimuth runs from 0° through 350° by 10°, +x toward +y, with elevation above the waterline. VV and HH are scored separately.

| Case | a / b / w / h in mm | x scale | GHz | Elevation | Cutoff in mm | Full-wave triangles, coarse to fine | Fine median / maximum edge in mm |
|---|---:|---:|---:|---:|---:|---:|---:|
| B | 274 / 156 / 119 / 81 | 0.69 | 1.8 | 47° | 17.677670 | 948 / 2,024 / 3,440 | 11.18 / 21.70 |
| D | 97 / 84 / 71 / 40 | 1.15 | 3.5 | 27° | 8.838835 | 1,012 / 2,080 / 3,316 | 5.71 / 8.84 |

The one-solid PO control uses a conforming 28-triangle exterior. The reference subdivides that exterior, preserving every plane, with the same connectivity at both heights on each grid. Only the exposed vertical step remains at x = 0. The two interior contact faces disappear. Each grid must recover the original area less 2wh, both the original and analytical volume, Euler characteristic two, and two opposite traversals of every edge. The solver uses the entire connected surface with no contact decision, truncation or symmetry reduction.

Each solve uses double precision, RWG basis functions and direct dense factorization of the electric field integral equation (EFIE) and the equal-weight combined field integral equation (CFIE). The primary reference is the finest EFIE. Across the middle and fine grids with both equations, the median per-level range is 0.290 dB for B and 0.169 dB for D. The maxima are 2.799 and 22.449 dB. A screened level has range ≤0.5 dB. A screened change requires both endpoints to pass. The formulations share basis, geometry, quadrature and operators, so the range is a sensitivity check. Absolute error remains unknown, as illustrated by the [Round 3 measurement test](../../PO_REVIEW_3/R1).

Across **all three** grids and both equations the largest absolute 1 μm responses are 0.00308 dB on B and 0.08798 dB on D. The latter comes from the middle CFIE at 150° HH, 41.26 dB down in the fine EFIE. The six responses there span 0.09247 dB. At the two illustrated jumps the ranges are 0.000141 and 0.000181 dB. Correlated errors can cancel in a change.

## Levels and changes

Signed error is PO minus finest EFIE in dB. A change is the higher step minus the cutoff at fixed look. Its error is the PO change minus the EFIE change. A miss is an absolute error strictly over 3 dB. Depth is below the finest EFIE peak over sampled azimuths for that geometry, frequency, elevation and polarization. Change depth uses the starting cut. The two heights give two levels per look and one change. Bounce settings repeat the same references.

| One bounce | Offset μm | EFIE dBsm | Depth dB | Four-solution range dB | Stock and checked dBsm | Error dB | Taper dBsm | Error dB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B 0° HH | 0 | −30.789182 | 19.626 | 0.473 | −46.146 | −15.357 | −38.975 | −8.186 |
| B 0° HH | 1 | −30.789306 | 19.626 | 0.473 | −34.130 | −3.341 | −38.966 | −8.177 |
| D 160° HH | 0 | −32.969997 | 21.943 | 0.432 | −34.720 | −1.750 | −32.285 | +0.685 |
| D 160° HH | 1 | −32.970352 | 21.943 | 0.432 | −30.377 | +2.593 | −32.277 | +0.693 |

| Case | Bounces | Change misses, checked → taper | Level misses, checked → taper | Screened level misses, checked → taper | Screened gained / lost | Screened with larger absolute error |
|---|---|---:|---:|---:|---:|---:|
| B | One | 6 → 0 of 72 | 51 → 52 of 144 | 31 → 32 of 112 | 1 / 2 | 53 |
| D | One | 2 → 0 of 72 | 46 → 44 of 144 | 39 → 38 of 134 | 1 / 0 | 64 |
| B | Auto | 6 → 0 of 72 | 49 → 48 of 144 | 32 → 30 of 112 | 3 / 1 | 55 |
| D | Auto | 2 → 0 of 72 | 39 → 36 of 144 | 32 → 30 of 134 | 3 / 1 | 65 |

Each bounce setting has seven HH and one VV change misses, including four screened HH changes. Of screened levels, only 1 gain and 1 loss with one bounce and 5 gains and 1 loss with automatic bounces hold against **each** of the four comparison solutions. At D 170° HH, automatic bounces, +1 μm, the reference is −23.995 dBsm at 12.968 dB down with a 0.154 dB range. Checked gives −26.561 (−2.566 dB), taper −28.082 (−4.087 dB). These shapes were chosen at a known transition. The counts cannot estimate how often this happens on other parts.

| Depth in dB, lower end included | All levels per setting | One bounce misses, checked → taper | Auto misses, checked → taper |
|---|---:|---:|---:|
| 0 to 10 | 96 | 24 → 24 | 20 → 18 |
| 10 to 20 | 146 | 47 → 48 | 45 → 44 |
| 20 to 30 | 34 | 18 → 16 | 15 → 14 |
| 30 to 40 | 10 | 6 → 6 | 6 → 6 |
| 40 to 50 | 2 | 2 → 2 | 2 → 2 |

The curves show all levels, signed errors and the change. Dots on error curves mark the four-solution screen. Shading spans ±3 dB.

![B one bounce, both polarizations](B_one.png)
![D one bounce, both polarizations](D_one.png)
![B automatic bounces, both polarizations](B_auto.png)
![D automatic bounces, both polarizations](D_auto.png)

## How the trial works

At each rung with joint reach R, use the computed distance d to contact on each adjacent face. Set t = clamp((1.05 − d/R) / 0.10, 0, 1) and w = t²(3 − 2t). An uncovered side has w = 0. The unchanged edge gets the fraction (1 − w₁)(1 − w₂). The edge that turns over the first side gets w₁(1 − w₂), and symmetrically for the second. The low-step calculation receives w times the corresponding distance before taking the maximum. This latter choice remains untested for nonzero lift. The trial weights contributions to the complex field in a single PO run.

A control solves the same input twice with only the joint reach multiplied by 0.94 and 1.06, respectively. For the step/rung under test these give the retained and suppressed limits in the transition interval. Blend the two **complex fields** with weights 1 − w and w using the nominal step as d. The largest difference from the single-pass levels was 0.0018 dB on B and 0.0006 dB on D. The numerical contact distance can differ slightly from nominal height. This result need not extend to interacting edges. The one-bounce sweep spans ±6% in 0.5% increments plus ±1 μm. Across neighboring heights the maximum jumps after weighting were 2.4285 dB on B and 0.4752 dB on D. Only the two heights at 0 and +1 μm have full-wave comparisons. At those two heights the largest change errors after weighting were 0.00844 dB for one bounce and 0.04840 dB for automatic bounces.

The simpler weighting trial (`unstable` in [timing.csv](timing.csv)) extends the contact search by 5% and bisects to a bracket width of 10⁻¹⁰ m. Grouping still changed D by up to 0.00008752 dB. For the reported taper, extend to the next doubling probe and discard contact distances beyond 1.05 times the maximum reach. That gives the same search bracket when a lower frequency is added to these cases. At both heights and both bounce settings the change on adding 1.11 GHz exceeded 3 dB on 16 of 576 stock levels and zero with either CheckedJoints or the reported taper. Maximum absolute batch differences were 12.017 dB, 2.2 × 10⁻¹⁴ dB or less, and zero, respectively. Fixed doubling probes can still miss a short contact between probes. D also served to debug that numerical grouping problem. No reference levels were used to select a transition width.

## Cost and repeat

[Reference resource log](fullwave_cost.csv) · [All PO calls and effective rim lengths](po_cost.csv) · [Timing check](timing.py)

The 12 full-wave systems, each solved with both equations, used 214.8 CPU seconds and 248.2 elapsed seconds in total. Peak process memory reached 1,790 MiB. The height sweeps used 54 one-bounce cuts per method, each with 36 azimuths and both polarizations. Their total CPU times were 11.34 s for stock, 12.70 s for CheckedJoints, 14.43 s for weighting and 25.57 s for the two limit solves together. Weighting cost 1.72 s more than CheckedJoints over these 54 cuts, or 32 ms per cut. Elapsed totals were 17.97, 19.10, 23.47 and 40.87 s.

A separate run used a fresh Linux process per method, both shapes, both heights and both bounce settings. The eight individual cuts used 3.60 / 3.56 / 3.73 CPU seconds for stock / checked / weighted, 4.74 / 7.34 / 5.27 elapsed seconds, with peak process memory of 106.4 / 107.2 / 106.9 MiB. Each process also ran the corresponding grouped checks, included in peak memory and excluded from those time sums. Memory differences below 1 MiB are inconclusive. The host was shared. All runs use one worker and include mesh construction in PO timing. Full-wave timing covers both operators and solves, excluding mesh generation, compilation and plotting.

From the review repository root on Linux with the GRIM Python dependencies, NumPy, SciPy, pandas, Matplotlib, Git and g++, run

```bash
bash PO_REVIEW_4/R3/run.sh
```

The script checks the GRIM backend and GHOST against the pinned version, obtains the external kernels by commit if needed and compiles them in a temporary directory. It writes only review outputs. The saved NPZ files contain the complex responses. To reconstruct the tables and figures from them, run `python -B PO_REVIEW_4/R3/score.py`.
