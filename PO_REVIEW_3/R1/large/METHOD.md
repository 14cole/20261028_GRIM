# Full-size PEC reference · Geometry, equations and memory

The [Round 2 experiment](../../../PO_REVIEW_2/R4/README.md) used three full-wave grids. Even its last two 3 GHz levels differed by 3.60 dB at the median. Here we preserve the same faceted geometry, antenna directions, PO results and Radar Cross Section normalization. We rebuild the full-wave mesh, store the [packed matrix](VALIDATION.md) and use a second equation at 3 GHz. Codex built the reference solver outside GRIM. No measurement is available for this vehicle.

## Geometry and levels

Start with the 3,664-triangle bare [example](../../../GRIM_Backend/po/example/README.md), transform inches to meters, scale along +y by 96/60 and transversely by 8/6. Nominal length 96 in, cylinder diameter 8 in, four fins. Azimuth runs from +x toward +y over 0° to 355° by 5°, elevation above the waterline 0° or 15°. The nose is at azimuth 90°. Each frequency has 288 samples including VV and HH. The unchanged GRIM c7edff98 PO result uses automatic bounces on the 3,664 triangles with a separate call per frequency. [The saved fields and generating script](../../../PO_REVIEW_2/R4/check.py) are in Round 2.

[The reference mesh builder](vehicle.py) samples axial strips in the regular region. In the irregular end regions it samples shared edges consistently, adds interior points in each original panel and retriangulates locally. It replicates one quadrant with exact quarter turns. The regular strips preserve the original quadrilateral faces. The area and signed volume checks, opposite edge traversals and rotational connectivity tests must pass before any solve. This refines the current approximation on the scaled example. It does not smooth the original facets.

| Nominal spacing | Triangles | Current unknowns | Unknowns per mode | Median / maximum edge |
|---|---:|---:|---:|---:|
| 21 mm | 17,168 | 25,752 | 6,438 | 20.59 / 35.97 mm |
| 15 mm | 24,776 | 37,164 | 9,291 | 15.60 / 25.93 mm |
| 11 mm | 36,928 | 55,392 | 13,848 | 11.39 / 20.08 mm |

The electric-field integral equation (EFIE) and equal-weight combined-field integral equation (CFIE) share geometry, first-order surface-current basis functions, the electric operator and field projection. Each solution is independent of PO. All four signed sector modes are retained. The original lower-level kernels are [pinned here](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). Near singularities use the original static subtraction. The dynamic integration rule is shared between mesh sizes. Coarse panels, quadrature, near-null amplification and the common surface can all give correlated errors. The condition estimates describe linear solves only.

Use 10 log₁₀(4π|F|²) in dBsm. At each frequency take the finest available EFIE as comparator. Positive signed difference means PO predicts more. Depth is below the peak of that EFIE cut over azimuth for the same elevation and polarization. Keep all weak samples. The plots show PO and all numerical levels, then PO minus EFIE over all azimuths. Dots use the indicated numerical screen.

At 3 GHz the main screen tests the range over the last two meshes and both equations, just as in [R1](../README.md). Also report all meshes. At 5 and 10 GHz the range covers all available EFIE meshes only. A small range at the higher frequencies is insufficient for the two-equation screen. A difference over 3 dB is counted strictly. The additional column `outside_all_3` requires the PO level to lie over 3 dB outside the entire screened range, including its nearest endpoint. `inside_all_3` means within 3 dB of every included calculation. Shared errors can survive either test. No screen is a confidence interval.

## Memory limit of this implementation

For n unknowns per quarter, there are 4n Rao–Wilton–Glisson (RWG) unknowns on 8n/3 triangles. The present in-memory code simultaneously holds the four packed sector matrices, one double-complex LU block and three double-complex arrays of 288 right-hand sides (the projection, transformed loads and solution). Its live bytes for just these arrays are

```
EFIE    16 n(n+1) + 16 n² + 3 × 16 × 4n × 288
CFIE    32 n²     + 16 n² + 3 × 16 × 4n × 288
```

Ignoring the operating system, libraries, mesh, work arrays and overhead gives **upper ceilings**, never guaranteed fits. With all these arrays resident, 32 GiB cannot exceed 85,104 triangles for EFIE or 69,824 for CFIE. At 64 GiB the ceilings are 121,288 and 99,368. Blocking right-hand sides or using disk-backed matrices would change the calculation. These are specific to this implementation. The actual host has 16 GiB and four shared CPU cores.

For a concrete scale check, consider a grid with every edge at most λ/10. This is an example resolution goal, with no claim that it suffices for a given error or is always necessary. Even equilateral triangles can cover at most √3 (λ/10)² / 4 each. The scaled surface area is 1.9124514 m². Rounding the resulting minimum up to match fourfold connectivity gives these **lower bounds** for that grid.

| GHz | Minimum triangles | EFIE GiB | CFIE GiB |
|---|---:|---:|---:|
| 3 | 44,232 | 9.05 | 13.15 |
| 5 | 122,856 | 65.63 | 97.26 |
| 10 | 491,416 | 1,021.56 | 1,527.60 |

A file-backed sector array can release clean pages during factorization. It does not reduce the dimension or cubic cost of the dense LU. These estimates explain the remaining obstacle at high frequency without extrapolating a measured accuracy limit from a smaller mesh.

[Area and storage](storage.csv) · [Ceilings](ceiling.csv) · Recalculate with `python -B PO_REVIEW_3/R1/large/capacity.py`.
