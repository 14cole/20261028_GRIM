# R5 · Connect finite fins on a taper to two round sections

**With the same coupling rule on a four-fin body and an asymmetric two-fin body, all 1,091 screened looks matched nominal whole-body EFIE within 0.5 dB and 1,075 stayed within 0.5 dB of all six whole-body solutions.**

[Dimensions, equations and controls](geometry.md) · [Every level and signed difference](levels.csv) · [By polarization](summary.csv) · [Depth](depth.csv) · [Totals](totals.csv) · [Root currents and costs](diagnostics.csv) · [Application costs](timing.csv)

## Comparison

These are two new 240 × 48 mm perfect conductors with tangent ogives and swept, finite-thickness fins on a tapered tail. The geometry and root slope differ from Round 5. The second model has unequal, offset fins with no rotation symmetry. Both use the Round 5 method with distinct radii at the two coupling circles. No fitting to the second model. [R7](../R7) treats full size.

Codex built both the coupled solver and the whole-surface reference outside GRIM. The coupled trial keeps the fins and one extra wall row at each end of the root on triangles and uses GHOST modes −32 to +32 elsewhere. The nominal reference solves the whole connected exterior with triangular current elements. At each of 3 and 5 GHz the samples cover 0° to 355° by 5° at −60°, 0° and +60° elevation, VV and HH. The six reference levels come from two equations on three meshes. A range at most 0.5 dB qualifies a look for the screened set. This is a numerical sensitivity test. Shared kernels, polygonal geometry and discretization can leave a common error. There is no measured uncertainty bound.

| Body · GHz | Whole / band triangles | Look count screened / all | Over 3 dB, screened PO / option / root blocked / coupled | Largest screened coupled error, dB | Levels and signed errors over azimuth |
|---|---:|---:|---:|---:|---|
| Quad · 3 | 5,248 / 2,688 | 256 / 432 | 136 / 48 / 144 / 0 | 0.124 | [Mesh](mixed_quad_3.png) · [Root](root_quad_3.png) · [Tab](tab_quad_3.png) |
| Quad · 5 | 5,248 / 2,688 | 260 / 432 | 24 / 44 / 84 / 0 | 0.101 | [Mesh](mixed_quad_5.png) · [Root](root_quad_5.png) · [Tab](tab_quad_5.png) |
| Offset · 3 | 4,408 / 1,848 | 341 / 432 | 195 / 86 / 75 / 0 | 0.153 | [Mesh](mixed_offset_3.png) · [Root](root_offset_3.png) · [Tab](tab_offset_3.png) |
| Offset · 5 | 4,408 / 1,848 | 234 / 432 | 44 / 37 / 37 / 0 | 0.342 | [Mesh](mixed_offset_5.png) · [Root](root_offset_5.png) · [Tab](tab_offset_5.png) |

On the screened set, the shipped GHOST option gained 225 looks within 3 dB and lost 41 relative to PO, reducing misses from 399 to 215. On quad at 5 GHz, VV alone went from 0 to 20 misses in 132 screened looks. Coupling gained all 399 without a new miss, though six absolute errors increased. Across all 1,728 looks, PO missed 877, the option 645, the blocked root 600 and coupling zero against nominal. Six coupled differences exceeded 0.5 dB. Against the most distant of the six references, 25 coupled differences exceeded 3 dB, all outside the screen.

| Depth below nominal cut peak | All | PO misses | Option misses | Blocked misses | Coupled misses | Screened |
|---|---:|---:|---:|---:|---:|---:|
| 0 to <10 dB | 1,649 | 829 | 579 | 543 | 0 | 1,075 |
| 10 to <20 dB | 75 | 44 | 62 | 53 | 0 | 16 |
| 20 to <30 dB | 4 | 4 | 4 | 4 | 0 | 0 |

Only 16 screened looks were more than 10 dB down. The evidence for deep minima is limited. Levels below are dBsm. Differences subtract nominal. The range is the full spread of reference levels.

| Body · GHz · az / el / pol | Nominal | Coupled (Δ dB) | Blocked | PO | Option | Depth / range, dB |
|---|---:|---:|---:|---:|---:|---:|
| Quad · 3 · 0° / −60° VV | −19.426 | −19.405 (+0.020) | −22.253 | −27.006 | −18.059 | 0.360 / 0.437 |
| Offset · 5 · 175° / +60° HH | −48.023 | −47.681 (+0.342) | −37.400 | −43.185 | −34.454 | 13.067 / 0.395 |
| Offset · 5 · 355° / +60° HH | −63.914 | −62.395 (+1.518) | −40.399 | −45.323 | −33.741 | 28.958 / 11.990 |

## What the control establishes

Constraining current through the physical root to zero leaves mutual fields and both modal interfaces active. Removing the constraint brought all 340 screened misses back within 3 dB. In six other screened cases the absolute difference increased. Direct deletion of constrained rows on a small mesh checks the projection to a relative 1.70 × 10⁻¹⁴. In the saved mixed arrays, `root_zero` is this control. The separate `blocked` array interrupts the artificial interfaces and is excluded from the table.

Moving from order 16 to 32 changed screened levels by at most 0.028 dB. Changing the band from n = 3 to 4 moved them by up to 0.620 dB and removed six errors over 0.5 dB. Root-current relative L2 differences against whole-body EFIE on the four nominal runs were 0.63–6.46%. Whole-body CFIE itself differed from EFIE there by 9.65–12.75%. Agreement in return does not establish pointwise current accuracy. The largest estimated condition numbers were 125,098 for the reduced system and about 1.03 million for a body block, with relative solve residual below 1.1 × 10⁻¹⁴.

## Cost and reproduction

| Jobs, both shapes at both frequencies | CPU seconds | Elapsed seconds | Maximum process MiB |
|---|---:|---:|---:|
| Submitted PO | 17.72 | 27.60 | 144 |
| Submitted option | 38.51 | 63.40 | 290 |
| External coupled, n = 4 with controls | 305.81 | 732.59 | 1,660 |
| Whole reference, n = 4 with both equations | 232.17 | 430.23 | 3,108 |

The unpartitioned coupling jobs include intermediate orders and both interruption experiments. The nominal whole jobs solve both equations and use four sectors on quad. These workloads quantify review costs. [R6](../R6) compares like work with and without sector reduction. Elapsed times reflect changing host load.

From the review checkout run `bash PO_REVIEW_6/R5/run.sh` on Linux with Git, g++, the GRIM and GHOST Python requirements, SciPy, pandas and Matplotlib 3.7+. Use `python -B PO_REVIEW_6/R5/score.py` for the archived-field comparison alone.
