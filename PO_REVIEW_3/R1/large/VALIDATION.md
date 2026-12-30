# R1 · Packing the full-wave matrix

**The largest level change from packing was 0.000046 dB on 888 same-mesh comparisons, with a 61% reduction in peak resident memory on the 14,712-triangle example.**

The comparator here is the previous implementation of each equation on the identical mesh. Codex built both solvers outside GRIM. The expected change before roundoff is zero. This benchmark checks the arithmetic. [The measurement comparison](../README.md) addresses a separate source of uncertainty.

The [electric-field calculation](pack.cpp) stores the upper triangle of each sector after ordering signed Rao–Wilton–Glisson functions by axial position. Transposing a sector changes its rotation sign. Fourier blocks for modes 1 and 3 of a fourfold mesh are ordinary transposes, so one factorization serves both. The [combined-field calculation](combined.cpp) forms both panel integrals together and retains the complete sector rows and all four solves because its magnetic operator lacks that symmetry. Both accumulate the interactions in complex double precision and store them in complex single precision. [One Fourier block at a time](packed.py) is expanded, factored and solved in double precision. Memory still scales quadratically and factorization cubically with mesh size.

| Control | Equation | Triangles | GHz | Samples | Largest absolute change, dB |
|---|---|---:|---:|---:|---:|
| Four fins | Electric | 5,472 | [1](check_four_1.png), [3](check_four_3.png) | 240 | <0.000007 |
| Swept wings | Electric | 5,616 | [1](check_wing_1.png), [3](check_wing_3.png) | 240 | <0.000011 |
| Four fins | Combined | 5,472 | [1](check_cf_four_1.png) | 120 | <0.000007 |
| 96 × 8 in example | Electric | 14,712 | [3](check_old_3.png) | 288 | <0.000046 |

VV and HH, elevations 0° and 15°. Azimuths span 0° to 348° by 12° on the two small controls and 0° to 355° by 5° on the larger one. At 3 GHz, 315°/15° VV on the larger example, the original gave −21.080817 dBsm at 36.262 dB down, packed −21.080863 (−0.0000453 dB). Maximum absolute change in complex amplitude over the controls was 5.39 × 10⁻⁷ m. Against zero expected change, counts over 3 dB were 0/235, 0/405, 0/169 and 0/79 in successive 10 dB depth bins below the original peak on each cut. No sample over 40 dB down. No sample gained or lost at 3 dB against this comparator.

Peak resident size on the large control fell from [3,652 MiB](../../../PO_REVIEW_2/R4/README.md) to 1,421 MiB. Times were 214.8 s with one worker including compilation and 66.4 s with three excluding compilation, under differing load. The timings do not isolate a speedup from packing. The combined-field run lacks a similarly sized memory control. Quantization can be more consequential on other meshes, especially near a null or an ill-conditioned solve.

[All levels and costs](checks.csv) · [Counts by depth](check_depth.csv) · [Scoring](validate.py)

From the repository root on Linux with g++ and the R1 dependencies, run `bash PO_REVIEW_3/R1/large/run.sh validation`. This uses the stored original R1 and Round 2 control results and rebuilds the packed solves with three workers by default. The recorded worker counts range from one to three. To analyze saved results only run `python -B PO_REVIEW_3/R1/large/validate.py`.
