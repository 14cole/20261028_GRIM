# R5 · Layers on spheres and seams on unequal rims

**The finite-layer GHOST calculation agreed with the concentric-sphere series within 0.089 dB on 12 cases, while replacing the layers by their scalar impedance at normal incidence missed four by over 3 dB.**

[Exact series](series.csv) · [Sphere cuts](sphere_levels.csv) · [Scalar boundary check](ibc_levels.csv) · [Polygon cuts](polygon_levels.csv) · [Connected exterior](union_levels.csv) · [Round comparison](cylinder_levels.csv) · [Totals](totals.csv) · [By case](cases.csv) · [By frequency and polarization](cuts.csv) · [Depth](depth.csv) · [Cost](cost.csv)

I tested [GHOST 0d8c8204](https://github.com/14cole/20261028_GRIM/tree/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST) and the [153e3a44 PO submission](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) in separate exports. Codex built the sphere series, polygon controls and trials outside GRIM. The full-wave wall comparison uses the submitted GHOST solver directly. The PO tab's round-body option was not used to generate these references. No measurements or commercial materials enter this study.

All bodies have their revolution or extrusion axis along +x. Azimuth runs from +x toward +y in 5° steps, 0° through 355°, at 0° elevation from the waterline. VV is perpendicular to this plane. HH lies in it. For the axisymmetric solver the aspect is the smaller of azimuth and 360° minus azimuth. Its meridional channel therefore supplies HH, its other channel VV. The 37 solved aspects expand to 72 azimuths by symmetry. The PO calls evaluate every direction. Level is 10 log₁₀(4π |F|²) in dBsm with F in meters. Signed change subtracts the named control. Depth uses its sampled azimuth peak at fixed case, frequency and polarization. A miss exceeds 3 dB in magnitude before rounding, including weak returns.

## 1. Two layers against a radial calculation

[Series solver](series.py) · [Model definitions](geometry.py) · [GHOST runner](bor.py)

The core is a perfectly conducting sphere of radius 15 mm. The two-layer cases add 2 mm of the first material, then 1 mm of the second. The single layer is 3 mm thick. D has relative permittivity 3.2 − 0.09i and permeability 1. M has 5.6 − 1.2i and 1.7 − 0.36i. Air has both values equal to one. These are synthetic frequency samples with the exp(+iωt) convention. The tests cover a dielectric under a magnetic coating, the reverse order, a concentric air gap under a magnetic coating and a single magnetic layer. This is a check of complete shells. A coated fastener, a local pocket and partial coverage still need their own independent references.

For spherical order n, integrate the radial equation u″ = [n(n+1)/x² − εμ]u from the core to the outside in the coordinate x = k₀r. The tangential electric and magnetic fields enforce continuity of (u, u′/μ) for TE and (v, v′/ε) for TM. Start at the conductor with (0, 1) and (1, 0), respectively. At the outside, normalized impedances are iμu/u′ and −iv′/(εv). Match to regular and outgoing second-kind Riccati functions and sum the alternating backscatter series through n = 36. A second evaluation uses the two Riccati basis functions in each layer instead of direct integration. The range across both paths and a 24-term truncation is under 5 × 10⁻¹³ dB. The free-space coating recovers the bare core. Both calculations share the exterior sum. This check measures numerical sensitivity only.

Removing the n(n+1) term in each layer gives the input impedance of that stack as a flat slab at normal incidence. TE and TM then agree. The scalar column uses that one complex value for every spherical order on the 18 mm radius outer surface, solved by the same series. No material properties are inferred from the impedance.

| Stack and azimuth plot | Scalar minus layer at 3 / 6 / 10 GHz, dB | Largest absolute GHOST error, 32 chords per interface, dB |
|---|---:|---:|
| [D then M](layers_DM.png) | +0.667 / +1.263 / −3.322 | 0.089 |
| [M then D](layers_MD.png) | +0.498 / −3.072 / −0.911 | 0.011 |
| [Air then M](layers_airM.png) | +1.996 / +7.250 / −1.060 | 0.053 |
| [M](layers_single.png) | +0.373 / −3.581 / −0.425 | 0.024 |

A sphere has the same true return in every direction and polarization. The 1,728 reported levels represent **12 distinct physical conditions**, each repeated 144 times. The scalar model missed 576, all at 0 dB depth. Both GHOST meshes missed zero. The 16 and 32 equally spaced meridian chords on every interface give 48 and 96 elements for two layers, 32 and 64 for one layer. The largest absolute discrepancy fell from 0.4394 to 0.08881 dB. All 1,728 absolute discrepancies decreased. This supports retaining layer data on these test bodies. The exact scalar series isolates the approximation even when the boundary problem itself is solved accurately.

| Case · GHz · az / el / pol | Series dBsm | Scalar dBsm (Δ dB) | GHOST 16 dBsm (Δ dB) | GHOST 32 dBsm (Δ dB) | Depth / series range, dB |
|---|---:|---:|---:|---:|---:|
| Air then M · 6 · 0° / 0° VV | −31.903 | −24.652 (+7.250) | −32.106 (−0.203) | −31.951 (−0.048) | 0 / <10⁻¹² |
| D then M · 10 · 165° / 0° HH | −30.974 | −34.297 (−3.322) | −30.535 (+0.439) | −30.885 (+0.089) | 0 / <10⁻¹² |

The 12 runs took 74.48 → 130.11 CPU seconds, 109.23 → 348.06 elapsed seconds and 136.4 → 196.8 MiB peak as the mesh doubled. The finer mesh added 55.63 CPU seconds for no additional 3 dB passes. Process peaks are cumulative within each run sequence. These are solver costs. They cannot predict the time to add layer data to a PO implementation.

## 2. Surface impedance before testing the joints

[Z1 cuts](ibc_Z1.png) · [Z2 cuts](ibc_Z2.png) · [Direct boundary calls](surface.py)

The next study assigns local surface impedance, with no assumed thickness. To check that path independently, I solved an 18 mm radius sphere with each of the same two values, Z1 = 0.76 − 0.23i and Z2 = 0.14 + 0.34i in free-space units. Multiply by 376.730313668 Ω. The series uses those impedances directly. At 3, 6 and 10 GHz, the 40-chord GHOST mesh missed zero of 864 repeated levels. Worst case at 10 GHz, 135°/0° HH, Z2, series −35.059 dBsm, GHOST −34.992 dBsm (+0.067 dB), 0 dB down. The 24 and 36 order series differed by less than 10⁻¹² dB. The six solves took 19.16 CPU seconds, 47.06 elapsed seconds and 149.1 MiB peak.

## 3. What counts as the same shape?

[Coaxial pieces](seams.py) · [Dimensions and skins](axes.py) · [PO experiment](wall.py) · [Connected mesh construction](union.py) · [Joint lengths](lengths.csv) · [Materials on edge pieces](pieces.csv)

Three closed solids represent an ideal cylinder from x = −95 to +115 mm. A disk of width w is centered at x = 0. Its neighbors end at ±w/2. Each solid has a single impedance, including on its end caps. Each case uses one bounce to isolate the seam effects, with 3, 6 and 10 GHz evaluated together. The lower frequencies on this short body exercise the limit of PO. B and C were chosen before inspecting the A fields and kept separate during evaluation.

| Case | Radius / w, mm | Front / disk / rear | Regular sides, front / disk / rear | Mixed input triangles |
|---|---:|---|---:|---:|
| A | 35 / 0.3 | PEC / Z1 / Z2 | 18 / 25 / 15 | 232 |
| B | 31 / 0.9 | Z2 / Z1 / PEC | 20 / 27 / 17 | 256 |
| C | 22 / 0.5 | Z1 / PEC / Z2 | 24 / 31 / 21 | 304 |

The regular polygon control has n sides throughout, with n taken from the front section. A connected mesh has 8n triangles. The equal-rim assembly has 12n, including separate internal caps whose fans meet at different centers. In the split assembly, each disk side has a collinear midpoint, giving 16n triangles overall. Both retain exactly the same exterior. The turned disk has n sides rotated by 0.41 of a sector. The mixed assembly uses n, n+7 and n−3 sides, turned by 0, 0.24 and 0.10 of their own sectors. The fine variant replaces n by 2n in that rule.

Turning the disk or changing the number of sides **changes the actual exterior**. There are small shelves on the two circular joints. Three controls keep the conclusions separate.

1. The regular polygon tests sensitivity to representing the same intended cylinder by different meshes. Its reproducibility check uses the split assembly.
2. The exact union of the mixed polygons tests consistency for truly identical exteriors. Between successive vertex rays I found every radial crossing of adjacent polygons. Cutting all three walls on the resulting rays and closing only the exposed shelves gives one connected exterior. Each shelf takes the coating of the solid that projects farther. Both diagonals are evaluated. Every edge has exactly two opposite directed uses, Euler characteristic is two, and signed volume agrees with the sum of the three original volumes to relative tolerance 2 × 10⁻⁹.
3. GHOST tests the intended smooth cylinder with zero-height material boundaries. The two meridian densities are 10 and 16 panels per wavelength before local refinement. The finer solution is nominal. Its reference differs geometrically from either polygon.

The trial keeps all original triangles, end rims and illumination of the mixed body. It removes the two sets of transverse edge pieces within 10 mm of the disk center. One control stops there. The other inserts the two material seams from a connected 96-sided cylinder, including the visibility flags of that ideal convex surface. The geometry and materials of the two seams are supplied, so this is a diagnostic for known circular joints. It does not infer seams on arbitrary input.

## 4. Which joint comparisons fail?

**The same unequal-rim exterior in separate solids and in one connected mesh differs by over 3 dB in 167 of 1,296 looks, including 161 of the 1,288 where changing the connected mesh diagonals moves the result at most 0.5 dB.** This establishes dependence on representation. It cannot tell us which solution is closer to the field on the polygon. The third control below addresses physical accuracy only for the intended smooth shape.

| Case | Equal and unequal rims | Trial seams | Connected control | Material pairs only | Round full wave | Other trials against full wave |
|---|---|---|---|---|---|---|
| A | [Inputs](mesh_A.png) | [Trials](trial_A.png) | [Union](union_A.png) | [Pairs](pairs_A.png) | [Main](full_A.png) | [Other](other_A.png) |
| B | [Inputs](mesh_B.png) | [Trials](trial_B.png) | [Union](union_B.png) | [Pairs](pairs_B.png) | [Main](full_B.png) | [Other](other_B.png) |
| C | [Inputs](mesh_C.png) | [Trials](trial_C.png) | [Union](union_C.png) | [Pairs](pairs_C.png) | [Main](full_C.png) | [Other](other_C.png) |

**Regular polygon.** Matched and split results differed from the connected regular body by at most 1.5 × 10⁻¹³ dB. The turned disk had zero misses, maximum 2.271 dB. Unequal rims missed six, all on A. Finer unequal rims gained four passes and lost six. Inserting the round seams reduced median absolute difference from 0.103 to 0.071 dB but gained zero passes, lost two and increased absolute error on 532 looks. Removing both seams missed 90. These controls include a change of geometry.

**Same exterior.** The connected A, B and C meshes have 1,356, 1,496 and 1,812 triangles. Reversing diagonals alone never moved a look by 3 dB, with a maximum of 1.908 dB. Among the 1,288 screened looks, separate solids missed 12/426 on A, 12/432 on B and 137/430 on C. Round seams lost two passes on A, gained two on B and one on C. Over all 1,296 looks they gained three passes and lost four. Removing the seams missed 216. The misses by depth for unequal rims and round seams are below. [Depth by polarization](depth.csv) includes the trials and the screened counts.

| Depth from control peak, dB | Looks | Unequal rims over 3 dB | Round seams over 3 dB |
|---|---:|---:|---:|
| 0 to <10 | 333 | 5 | 5 |
| 10 to <20 | 514 | 80 | 79 |
| 20 to <30 | 383 | 65 | 63 |
| 30 to <40 | 60 | 13 | 15 |
| 40 to <50 | 4 | 2 | 4 |
| 50 to <60 | 2 | 2 | 2 |

| Control · case · GHz · az / el / pol | Control dBsm | Separate dBsm (Δ dB) | Round seams dBsm (Δ dB) | Depth / control spread, dB |
|---|---:|---:|---:|---:|
| Regular · A · 10 · 95° / 0° VV | −38.263 | −30.550 (+7.713) | −30.408 (+7.855) | 31.841 / <10⁻¹² |
| Union · C · 3 · 55° / 0° VV | −38.559 | −61.368 (−22.810) | −59.860 (−21.301) | 18.292 / 0.007 |

**Material assignment.** On A, the edge list uses a PEC/Z2 pair even though the 0.3 mm Z1 disk separates those solids. It occurs on both sides, with weighted lengths of 17.018 and 50.332 mm, or 7.78% and 23.00% of one front perimeter, at each frequency. The corresponding total lengths across all pairs are 104.27% and 111.40%. Weights include the frequency-specific edge shares. These are effective diffraction lengths, so they may exceed the physical perimeter. The PEC/Z2 pair cannot represent a literal contact here.

I changed only the material labels on those transverse edge pieces to the two neighbors at that axial station. On A at 10 GHz, 15°/0° HH, the result moved from −48.785 to −45.148 dBsm, a +3.637 dB change. The connected result was −49.839 dBsm, 43.603 dB down, with 0.703 dB diagonal spread. This largest movement fails the screen. Across screened union looks, correcting labels alone lost four passes and gained none. B and C were unchanged.

C shows why checking total seam length or correcting label pairs alone is insufficient. On separate pieces the expected pair accounts for 100.3% and 98.8% of the front perimeter at the two joints. On the connected mesh the corresponding values are 1.6% and 0.7%. Most of the latter edge weight lies on the same material on both sides, at the tiny shelf corners. The separate and connected meshes thus represent the two transitions differently. The discrepancy also includes changes in visibility and tessellation. This experiment cannot attribute the entire field change to the seam term.

## 5. Which change helps on round bodies?

**Keep the unequal-rim cases as regression tests and hold the proposed changes.** Against the ideal smooth body, assigning the right two labels lost six passes overall. Replacing both seams with ideal rings lost five. Removing both seams gained six in total but lost eight on A and increased the worst error by 4.15 dB. No change gained passes consistently on all three bodies.

GHOST used 54–124 and 69–181 meridian panels including the end caps. In [the full cuts](cylinder_levels.csv) the median absolute difference between the two meshes was 0.0093 dB, maximum 0.639 dB. Four of 1,296 looks exceeded 0.5 dB, all VV at 6 GHz. The separate solids missed 438 against the fine mesh and 439 against the coarse mesh, with 437 misses common to both. The two meshes measure discretization sensitivity. Neither tests a shared error in the treatment of a discontinuous coating or establishes an absolute uncertainty bound. The sphere checks establish the two individual boundary conditions. The mixed wall has no independent analytic solution here.

| Case · GHz · az / el / pol | Fine GHOST dBsm | Separate dBsm (Δ dB) | Union dBsm (Δ dB) | Round seams dBsm (Δ dB) | Depth / mesh spread, dB |
|---|---:|---:|---:|---:|---:|
| A · 10 · 95° / 0° VV | −40.250 | −30.550 (+9.700) | −30.789 (+9.461) | −30.408 (+9.843) | 34.019 / 0.026 |
| A · 10 · 15° / 0° HH | −36.125 | −48.785 (−12.660) | −49.839 (−13.715) | −46.176 (−10.051) | 29.856 / 0.029 |
| C · 3 · 55° / 0° VV | −32.446 | −61.368 (−28.922) | −38.559 (−6.113) | −59.860 (−27.414) | 10.911 / 0.017 |

The next table keeps all levels at or below 0.5 dB mesh spread. Passes gained and lost compare against the separate unequal rims on the same look. Worse counts any increase in absolute error over 0.000001 dB, including changes within the tolerance. Timings cover all three bodies, frequencies and angles, including mesh creation for PO. They use one worker on a shared host. Each method is a separate run with peak process memory measured across its cases. Small timing differences need replication.

| PO treatment | Misses / 1,292 | Passes gained / lost | Worse | B + C misses / 862 | CPU / elapsed s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Unequal rims | 434 | 0 / 0 | 0 | 308 | 5.37 / 13.00 | 148.2 |
| Labels only | 440 | 4 / 10 | 231 | 308 | 5.07 / 13.07 | 151.7 |
| Round seams | 439 | 7 / 12 | 664 | 309 | 4.70 / 12.17 | 153.2 |
| No seams | 428 | 66 / 60 | 577 | 294 | 4.33 / 11.26 | 151.1 |
| Finer unequal rims | 438 | 21 / 25 | 616 | 314 | 8.16 / 26.88 | 186.9 |
| Connected mixed exterior | 482 | 76 / 124 | 644 | 352 | 22.80 / 79.78 | 410.3 |
| Connected regular body | 442 | 13 / 21 | 615 | 316 | 0.85 / 2.20 | 97.4 |

GHOST used 66.22 + 72.49 CPU seconds and 200.00 + 207.94 elapsed seconds, peak 1,092.4 MiB across the two meshes. The fine mesh alone added about 67.12 CPU seconds to the cost of separate solids if used in their place. These costs apply to the short axisymmetric walls.

| Screened depth, dB | Looks | Separate misses | Round seam misses | Connected mixed misses |
|---|---:|---:|---:|---:|
| 0 to <10 | 416 | 121 | 122 | 125 |
| 10 to <20 | 420 | 119 | 118 | 137 |
| 20 to <30 | 374 | 144 | 148 | 166 |
| 30 to <40 | 76 | 44 | 45 | 48 |
| 40 to <50 | 6 | 6 | 6 | 6 |

For the separate pieces VV missed 117/216, 61/212 and 67/216 at 3, 6 and 10 GHz. HH missed 95/216, 50/216 and 44/216. Even a connected regular body missed 442 screened looks. A substantial field error remains in the absence of a mismatched joint. These tests cover one bounce on small, flat-ended cylinders. They give no estimate of accuracy on a full-size vehicle.

**Next test.** Enforce the same material transition when the same shallow shelf is meshed as a single exterior or as two touching solids. Check both the pair and the weighted edge length, then compare with full wave on the actual polygon before treating either representation as the physical control.

## Reproduce

From the root of the review branch, run `bash PO_REVIEW_8/R5/run.sh` on Linux. It exports the two pinned sources into temporary directories, writes fresh data and plots here, and runs the audit. The full run uses the review Python environment including NumPy, SciPy, pandas, Matplotlib and the solver dependencies. Use `python -B PO_REVIEW_8/R5/check.py` for an offline check with NumPy and pandas. It reconstructs the levels, signed changes, depth, screening, weighted lengths and count tables from the saved amplitudes and reference records. [Summary code](summarize.py) · [Plot code](figures.py) · [Audit](check.py) · [Runner](run.sh)
