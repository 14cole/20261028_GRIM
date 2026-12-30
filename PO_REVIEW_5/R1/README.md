# R1 · Whole-conductor reference for fins with thickness

**Both boundary equations agreed to within 0.5 dB across both meshes and the n = 3 diagonal reversal at 2,380 of 2,592 samples. Testing the electric equation alone would keep all 2,592.**

[Signed levels and spreads](levels.csv) · [By geometry and polarization](summary.csv) · [By depth](depth.csv) · [Root currents](root_current.csv) · [Timing and conditioning](costs.csv) · [Independent checks](controls.csv)

| Target | 3 GHz | 5 GHz | Triangles, n = 3 / 4 | RWG unknowns, n = 3 / 4 |
|---|---|---|---:|---:|
| One rectangular fin | [VV and HH](one_3.png) | [VV and HH](one_5.png) | 2,280 / 4,064 | 3,420 / 6,096 |
| Two swept wings | [VV and HH](pair_3.png) | [VV and HH](pair_5.png) | 2,664 / 4,704 | 3,996 / 7,056 |
| Four swept fins | [VV and HH](four_3.png) | [VV and HH](four_5.png) | 2,600 / 4,704 | 3,900 / 7,056 |

Codex built this external reference using the [earlier external RWG solver](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). All body and fin panels enter the same closed-surface system, without a GHOST expansion, PO fields, or a contact search. The solver is outside GRIM. The target revision is `c7edff98ee165cc1e925faa015015b7656e497e1`. No measurements enter this study.

## Geometry and junction

[Geometry and root indexing](geometry.py) · [Whole-surface solves](solve.py) · [Analysis](score.py)

The perfect electric conductor is a flat-ended cylinder along z from −30 to +30 mm, radius 20 mm. Each solid fin subtends ±7.5° at the root. Its side faces are parallel with 5.221 mm separation. The top and bottom vary linearly along each extrusion. The tip is a plane at the specified span beyond the root chord. Dimensions are in mm.

| Case | Azimuth of each fin | Span | Root z | Tip z |
|---|---|---:|---:|---:|
| one | 0° | 20 | −10 to 10 | −10 to 10 |
| pair | 30°, 210° | 30 | −10 to 10 | −19 to −5 |
| four | 0°, 90°, 180°, 270° | 15 | −20 to 0 | −21 to −9 |

Each mesh uses 12n cylinder sides, 6n axial intervals, 2n radial intervals on each flat end and 2n axial intervals at the root. Each n = 3 or 4 root spans two angular intervals. The remaining angles divide the exposed cylinder equally in each sector. The buried strip disappears in its entirety. Its perimeter is shared by the outer cylinder and the two side faces and two end faces of the fin. There are 16 root edges per blade on n = 3 and 20 on n = 4. Reversing the diagonals changes the split in every quadrilateral. At n = 4 the largest triangle edge is 3.93 mm on the pair and 4.01 mm on the four-fin shape.

The mesh check requires an outward-oriented, closed surface, Euler characteristic two, positive volume, two opposite traversals of each edge and the same interface from two independent incidence counts. The volume is also checked against the polygonal cylinder plus the integrated radial extrusion at the root. Across all 30 jobs, the relative difference in volume stays below 2.2 × 10⁻¹³. On each pair of neighboring panels the unit-flux Rao–Wilton–Glisson (RWG) current enters one panel and exits the other. There are no half edges or extra conductors at the root. The root data give integrated current leaving the fin on each shared edge.

## Screening rule

Use 72 azimuths from 0° through 355° by 5° from +x toward +y. Elevations 0°, 15° and 35° increase upward from the waterline. Each geometry at each frequency has 432 co-polar samples, VV and HH. Symmetry repeats are included and are correlated. For complex amplitude F in meters, the level in dBsm is 10 log₁₀(4π |F|²). Depth is below the nominal azimuth peak for the same target, frequency, elevation and polarization.

The nominal field is the finer electric field integral equation (EFIE) solution on n = 4 with standard diagonals. Each grid also has an equal-weight combined field integral equation (CFIE) solution. In the **primary screen**, keep a sample if the level range across both equations on n = 3, n = 3 reversed and n = 4 is ≤0.5 dB. The **additional check** uses both equations on n = 4 reversed, after fixing the original rule. The plots shade the six-solution interval and mark failed samples. Deltas are test minus nominal. A 3 dB miss in this study means at least one of the five primary alternatives differs from nominal by strictly more than 3 dB. The separate `span_over3` count includes any pair of the six. The spread measures sensitivity to the tested choices. Shared geometry, basis and integration errors remain possible. Absolute uncertainty is unknown.

## Where the reference changes

| Shape · GHz | Screened VV / 216 | Screened HH / 216 | Over 3 dB VV / HH | Largest primary spread, dB |
|---|---:|---:|---:|---:|
| One · 3 | 209 | 195 | 0 / 4 | 3.657 |
| One · 5 | 170 | 206 | 0 / 0 | 2.182 |
| Pair · 3 | 216 | 198 | 0 / 4 | 3.452 |
| Pair · 5 | 182 | 208 | 0 / 0 | 1.436 |
| Four · 3 | 216 | 216 | 0 / 0 | 0.258 |
| Four · 5 | 180 | 184 | 0 / 0 | 1.108 |

Of 1,296 samples per polarization, 1,173 VV and 1,207 HH pass. The 3 dB disagreements occur at 3 GHz in HH. Both coarse CFIE meshes disagree with nominal by more than 3 dB at these eight looks. With the nominal n = 4 mesh, switching only the equation changes the levels by up to 2.362 dB. The EFIE spread alone understates the sensitivity to discretization choices.

| Depth below peak | Samples | Range ≤0.5 dB | Difference >3 dB |
|---|---:|---:|---:|
| 0 to <10 dB | 2,323 | 2,187 | 0 |
| 10 to <20 dB | 239 | 189 | 2 |
| 20 to <30 dB | 30 | 4 | 6 |

The examples below use reversed n = 3 CFIE minus nominal n = 4 EFIE. The range includes all six primary solutions.

| Shape · GHz | Az / el / pol | CFIE dBsm | EFIE dBsm | Δ dB | Depth dB | Range dB |
|---|---|---:|---:|---:|---:|---:|
| One · 3 | 105° / 15° HH | −43.916 | −40.286 | −3.631 | 19.458 | 3.657 |
| One · 5 | 310° / 15° VV | −44.473 | −42.774 | −1.699 | 20.093 | 2.182 |
| Pair · 3 | 105° / 15° HH | −42.028 | −45.117 | +3.088 | 27.176 | 3.452 |
| Pair · 5 | 70° / 35° VV | −47.427 | −48.431 | +1.005 | 25.888 | 1.436 |
| Four · 3 | 135° / 0° HH | −17.780 | −17.526 | −0.254 | 0.000 | 0.258 |
| Four · 5 | 180° / 0° HH | −26.971 | −25.865 | −1.106 | 7.449 | 1.108 |

![One fin, 3 GHz, VV and HH over azimuth](one_3.png)

The complex current near the root changes more than the co-polar field. The relative L2 norm of CFIE minus EFIE, using the EFIE norm as denominator, ranges from 1.33% to 2.38% for field and from 8.70% to 9.74% for integrated individual root-edge coefficients. Each comparison uses all 432 samples on one n = 4 target and frequency. These are diagnostic differences between two numerical formulations. The true current error remains unknown.

Adding both equations on the reversed n = 4 grid would retain 2,378 samples. Two additional one-fin looks at 5 GHz exceed a range of 0.5 dB, one in each polarization. Among the original 2,380 accepted looks, the largest eight-way spread reaches 0.543 dB. Neither extra solution differs from nominal by over 3 dB on any look. The original six-way gate stays fixed.

## Numerical controls

The one-fin solve uses a full dense matrix. The pair and four-fin cases use two and four rotation sectors respectively. Every mesh is checked for a bijection under rotation, with mapped triangle connectivity. The solver retains every cyclic order. Signed edge orbits account for the direction of each RWG, including at the sector seams. The [dense checks](controls.csv) solve the same n = 2 target both ways at 3 GHz and compare reconstructed currents as well as the fields. A separate n = 2 single-fin check increases the triangle quadrature from 3 to 7 points in the far region, from 7 to 16 at nearby pairs and from 64 to 196 on the singular terms. These checks supplement the main comparison.

At 3 GHz the dense and cyclic solutions agree within 2.8 × 10⁻¹³ dB on the pair and four-fin cases. Per equation and target, the relative L2 differences stay below 2.1 × 10⁻¹⁵ for co-polar fields and 1.2 × 10⁻¹⁴ for root currents. Finer quadrature on the one-fin pilot changes levels by up to 0.00167 dB in EFIE and 0.3053 dB in CFIE. It changes the complex root coefficients by 0.00482% and 0.239% in relative L2 norm. No control pair changes by more than 3 dB.

## Reproduction and resources

Run `bash PO_REVIEW_5/R1/run.sh` from the root of the review checkout under Linux with Git, g++, Python, NumPy, SciPy, Matplotlib 3.7+ and pandas. The [Round 3 helper](../../PO_REVIEW_3/R1/prepare.sh) verifies the GRIM source tree, obtains the external kernels by pinned commit if needed and builds them in scratch space. The script regenerates all 30 solutions, including the supplemental checks. Rebuild tables and plots from the saved arrays with `python -B PO_REVIEW_5/R1/score.py`.

Each file `ref_<case>_<n>_<GHz>[_flip|_dense|_fine].npz` contains complex `amp` with axes equation (EFIE, CFIE), azimuth, elevation and polarization (VV, HH). `root` inserts a root-edge axis after equation. Its coefficients absorb the common i k η normalization and are positive outward from the fin. `root_xyz` stores the ordered endpoint pairs in meters. An observer captures the solver's inverse transform without changing its returned values. The `cross` array contains both cross-polar fields, excluded from the counts. `diag` stores electric equation weight, total RWGs, operator CPU seconds, cumulative CPU seconds, reciprocal condition estimate, current RMS norm and largest cross-polar reciprocity discrepancy in meters.

All 30 jobs together took 693.34 CPU seconds and 1,049.63 seconds summed over job wall times. Some jobs ran concurrently. On the shared four-core Linux host, each process used one solver thread. The six nominal n = 4 jobs, each including both equations, used 19.42–72.19 CPU seconds and 23.10–156.75 wall seconds per job. Peak resident process memory was 2,672 MiB for the single fin, 1,823 MiB for the pair and 1,032 MiB for the four-fin case. Symmetry accounts for the lower cost of the larger meshes. Timings include mesh construction, all excitations, both factorizations and current extraction, excluding interpreter startup and file I/O. They represent shared-host runs and do not isolate just the EFIE cost.
