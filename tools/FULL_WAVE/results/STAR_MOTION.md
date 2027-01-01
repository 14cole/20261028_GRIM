# Normal motion on smooth asymmetric boundaries

The [independent references](STAR_REFERENCE.md) use no solver mesh or
surface currents. Test every requested channel against degree 20. The
script separately reproduces the degree 16 comparisons in each timing
record. These experiments never change the public solver result.

## Local geometry

Take an icosahedron, split each triangle into four and project each
vertex onto a sphere. After three or four levels (suffix), place each
vertex at its analytic surface radius. Run the production remesher
on this piecewise flat surface. The small meshes deliberately make
sensitivity to shape and field resolution visible.

* Field keeps the original complex amplitude.
* Facet applies the normal displacement from the solver quadrature
  site to its nearest input facet. Use [the jump](RADIUS.md) without
  the curvature term.
* Rawfit fits a quadratic patch on the hit face and its incident faces,
  using their distinct vertices once each. A distance search across a
  gap would use unrelated points. Use a frame along the face and scale
  lengths by the maximum distance from its centroid. Weight by
  1/√(0.06 + u² + v²) in the tangent plane and solve by SVD.
  Estimate the displacement to the tangent plane of this local graph
  and project it onto the solver normal.
* Patch also adds the trace-free curvature term of the impedance
  derivative. For height g in a tangent frame use the negative Hessian
  of g divided by √(1 + |∇g|²), projected on both sides into the
  fitted tangent plane, with the outward sign. PEC and transmission
  bodies give the same result as rawfit.
* Analytic uses displacement to the known surface along the radius,
  projected on the solver normal. Keep the estimated curvature. This
  is a control for the fit. It still has all errors in the solved currents.

## Errors by input and solver resolution

Main reaches −40 dB relative to the reference peak across all channels
for each shape. Weak continues to 1e−12 of that peak. Saved and added
count crossings of 3 dB versus the unmodified result. As a separate
experiment, warn if the complex change exceeds (1−10^(−3/20)) times
the updated amplitude. Silent counts errors over 3 dB without this
specific warning. False counts warned samples already within 1 dB.
No correction means this flag stays off. Complex is the maximum
absolute field error divided by peak across **both** bands and all
channels, including numerical zeros.

| Grid | Band | Method | Samples | ≤1 dB % | >3 | Saved | Added | Silent | False | Worst dB | Complex |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tiny4 | main | field | 2658 | 87.020 | 58 | 0 | 0 | 58 | 0 | 12.391 | 0.13256 |
| tiny4 | weak | field | 222 | 54.054 | 64 | 0 | 0 | 64 | 0 | 25.537 | 0.13256 |
| tiny4 | main | facet | 2658 | 99.172 | 0 | 58 | 0 | 0 | 130 | 1.9907 | 0.035803 |
| tiny4 | weak | facet | 222 | 68.468 | 30 | 40 | 6 | 2 | 42 | 14.55 | 0.035803 |
| tiny4 | main | rawfit | 2658 | 99.323 | 0 | 58 | 0 | 0 | 126 | 1.9007 | 0.028232 |
| tiny4 | weak | rawfit | 222 | 68.919 | 30 | 40 | 6 | 2 | 39 | 14.661 | 0.028232 |
| tiny4 | main | patch | 2658 | 99.172 | 0 | 58 | 0 | 0 | 122 | 1.9002 | 0.028462 |
| tiny4 | weak | patch | 222 | 69.820 | 32 | 38 | 6 | 2 | 39 | 14.54 | 0.028462 |
| tiny4 | main | analytic | 2658 | 99.172 | 0 | 58 | 0 | 0 | 122 | 1.8932 | 0.028465 |
| tiny4 | weak | analytic | 222 | 69.820 | 32 | 38 | 6 | 2 | 39 | 14.516 | 0.028465 |
| mid4 | main | field | 2658 | 99.925 | 0 | 0 | 0 | 0 | 0 | 1.0181 | 0.048732 |
| mid4 | weak | field | 222 | 91.892 | 4 | 0 | 0 | 4 | 0 | 9.1335 | 0.048732 |
| mid4 | main | facet | 2658 | 99.925 | 0 | 0 | 0 | 0 | 0 | 1.1635 | 0.049346 |
| mid4 | weak | facet | 222 | 90.991 | 6 | 0 | 2 | 0 | 2 | 13.349 | 0.049346 |
| mid4 | main | rawfit | 2658 | 99.925 | 0 | 0 | 0 | 0 | 0 | 1.0073 | 0.011937 |
| mid4 | weak | rawfit | 222 | 90.991 | 6 | 0 | 2 | 0 | 2 | 7.9625 | 0.011937 |
| mid4 | main | patch | 2658 | 99.925 | 0 | 0 | 0 | 0 | 0 | 1.0073 | 0.012028 |
| mid4 | weak | patch | 222 | 90.991 | 6 | 0 | 2 | 0 | 2 | 8.1222 | 0.012028 |
| mid4 | main | analytic | 2658 | 99.925 | 0 | 0 | 0 | 0 | 0 | 1.0075 | 0.012043 |
| mid4 | weak | analytic | 222 | 90.991 | 6 | 0 | 2 | 0 | 2 | 8.1393 | 0.012043 |
| tiny3 | main | field | 2658 | 70.053 | 101 | 0 | 0 | 101 | 0 | 14.343 | 0.2018 |
| tiny3 | weak | field | 222 | 47.748 | 68 | 0 | 0 | 68 | 0 | 25.466 | 0.2018 |
| tiny3 | main | facet | 2658 | 90.858 | 9 | 92 | 0 | 9 | 116 | 3.7443 | 0.20353 |
| tiny3 | weak | facet | 222 | 66.216 | 29 | 43 | 4 | 0 | 41 | 14.748 | 0.20353 |
| tiny3 | main | rawfit | 2658 | 97.291 | 0 | 101 | 0 | 0 | 235 | 2.2681 | 0.058321 |
| tiny3 | weak | rawfit | 222 | 70.270 | 22 | 48 | 2 | 0 | 46 | 15.095 | 0.058321 |
| tiny3 | main | patch | 2658 | 97.141 | 0 | 101 | 0 | 0 | 231 | 2.3526 | 0.058321 |
| tiny3 | weak | patch | 222 | 70.270 | 24 | 46 | 2 | 0 | 46 | 15.095 | 0.058321 |
| tiny3 | main | analytic | 2658 | 97.216 | 0 | 101 | 0 | 0 | 227 | 2.3232 | 0.055442 |
| tiny3 | weak | analytic | 222 | 69.369 | 24 | 46 | 2 | 0 | 46 | 15.209 | 0.055442 |
| mid3 | main | field | 2658 | 94.244 | 9 | 0 | 0 | 9 | 0 | 3.8557 | 0.21146 |
| mid3 | weak | field | 222 | 82.883 | 12 | 0 | 0 | 12 | 0 | 8.7346 | 0.21146 |
| mid3 | main | facet | 2658 | 94.131 | 9 | 0 | 0 | 9 | 0 | 3.9352 | 0.21526 |
| mid3 | weak | facet | 222 | 89.189 | 8 | 4 | 0 | 6 | 4 | 6.8671 | 0.21526 |
| mid3 | main | rawfit | 2658 | 99.473 | 0 | 9 | 0 | 0 | 91 | 1.3558 | 0.04936 |
| mid3 | weak | rawfit | 222 | 96.396 | 2 | 10 | 0 | 2 | 16 | 4.4534 | 0.04936 |
| mid3 | main | patch | 2658 | 99.473 | 0 | 9 | 0 | 0 | 91 | 1.3558 | 0.04936 |
| mid3 | weak | patch | 222 | 96.396 | 2 | 10 | 0 | 2 | 16 | 4.3965 | 0.04936 |
| mid3 | main | analytic | 2658 | 99.473 | 0 | 9 | 0 | 0 | 87 | 1.3449 | 0.049391 |
| mid3 | weak | analytic | 222 | 96.396 | 4 | 8 | 0 | 2 | 16 | 4.4559 | 0.049391 |
| standard4 | main | field | 2658 | 100.000 | 0 | 0 | 0 | 0 | 0 | 0.95737 | 0.05304 |
| standard4 | weak | field | 222 | 98.198 | 0 | 0 | 0 | 0 | 0 | 1.1457 | 0.05304 |
| standard4 | main | facet | 2658 | 100.000 | 0 | 0 | 0 | 0 | 0 | 0.97661 | 0.053655 |
| standard4 | weak | facet | 222 | 98.198 | 0 | 0 | 0 | 0 | 0 | 1.1113 | 0.053655 |
| standard4 | main | rawfit | 2658 | 100.000 | 0 | 0 | 0 | 0 | 0 | 0.21123 | 0.0071858 |
| standard4 | weak | rawfit | 222 | 99.099 | 0 | 0 | 0 | 0 | 0 | 1.2125 | 0.0071858 |
| standard4 | main | patch | 2658 | 100.000 | 0 | 0 | 0 | 0 | 0 | 0.21123 | 0.0071858 |
| standard4 | weak | patch | 222 | 99.099 | 0 | 0 | 0 | 0 | 0 | 1.2038 | 0.0071858 |
| standard4 | main | analytic | 2658 | 100.000 | 0 | 0 | 0 | 0 | 0 | 0.20593 | 0.0069588 |
| standard4 | weak | analytic | 222 | 99.099 | 0 | 0 | 0 | 0 | 0 | 1.1995 | 0.0069588 |

## Warnings on the unmodified field

Existing reconstructs the public geometry flag directly from the angular
fields and checks its count against the solver. Facet and patch flag
when their respective complex change exceeds (1−10^(−3/20)) times the
original amplitude. Either uses existing or patch. Good means within
1 dB. False means flagged and good. Silent means over 3 dB without this
flag. Quiet is the largest absolute error without a local flag. The
solver can also issue global alerts and supports two-grid checks.

| Grid | Band | Rule | Total | Good | >3 | Flagged | False | Silent | Quiet dB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| tiny4 | main | existing | 2658 | 2313 | 58 | 40 | 6 | 44 | 6.7283 |
| tiny4 | weak | existing | 222 | 120 | 64 | 84 | 34 | 32 | 25.537 |
| tiny4 | main | facet | 2658 | 2313 | 58 | 140 | 20 | 2 | 3.5289 |
| tiny4 | weak | facet | 222 | 120 | 64 | 100 | 14 | 2 | 3.3725 |
| tiny4 | main | patch | 2658 | 2313 | 58 | 148 | 20 | 2 | 3.5289 |
| tiny4 | weak | patch | 222 | 120 | 64 | 98 | 12 | 2 | 3.3725 |
| tiny4 | main | either | 2658 | 2313 | 58 | 158 | 22 | 0 | 2.5185 |
| tiny4 | weak | either | 222 | 120 | 64 | 130 | 36 | 0 | 2.9704 |
| mid4 | main | existing | 2658 | 2656 | 0 | 2 | 0 | 0 | 0.90425 |
| mid4 | weak | existing | 222 | 204 | 4 | 42 | 30 | 0 | 1.2911 |
| mid4 | main | facet | 2658 | 2656 | 0 | 0 | 0 | 0 | 1.0181 |
| mid4 | weak | facet | 222 | 204 | 4 | 12 | 2 | 0 | 1.2911 |
| mid4 | main | patch | 2658 | 2656 | 0 | 0 | 0 | 0 | 1.0181 |
| mid4 | weak | patch | 222 | 204 | 4 | 12 | 2 | 0 | 1.2911 |
| mid4 | main | either | 2658 | 2656 | 0 | 2 | 0 | 0 | 0.90425 |
| mid4 | weak | either | 222 | 204 | 4 | 44 | 32 | 0 | 1.2911 |
| tiny3 | main | existing | 2658 | 1862 | 101 | 70 | 8 | 65 | 6.8658 |
| tiny3 | weak | existing | 222 | 106 | 68 | 106 | 22 | 14 | 13.324 |
| tiny3 | main | facet | 2658 | 1862 | 101 | 182 | 28 | 11 | 3.7663 |
| tiny3 | weak | facet | 222 | 106 | 68 | 106 | 10 | 2 | 5.1772 |
| tiny3 | main | patch | 2658 | 1862 | 101 | 357 | 108 | 2 | 3.1548 |
| tiny3 | weak | patch | 222 | 106 | 68 | 110 | 10 | 2 | 5.1772 |
| tiny3 | main | either | 2658 | 1862 | 101 | 375 | 114 | 2 | 3.1548 |
| tiny3 | weak | either | 222 | 106 | 68 | 132 | 22 | 0 | 2.6816 |
| mid3 | main | existing | 2658 | 2505 | 9 | 4 | 4 | 9 | 3.8557 |
| mid3 | weak | existing | 222 | 184 | 12 | 36 | 22 | 2 | 6.2152 |
| mid3 | main | facet | 2658 | 2505 | 9 | 0 | 0 | 9 | 3.8557 |
| mid3 | weak | facet | 222 | 184 | 12 | 10 | 2 | 4 | 6.2152 |
| mid3 | main | patch | 2658 | 2505 | 9 | 148 | 66 | 0 | 2.2205 |
| mid3 | weak | patch | 222 | 184 | 12 | 22 | 2 | 2 | 6.2152 |
| mid3 | main | either | 2658 | 2505 | 9 | 152 | 70 | 0 | 2.2205 |
| mid3 | weak | either | 222 | 184 | 12 | 46 | 24 | 2 | 6.2152 |
| standard4 | main | existing | 2658 | 2658 | 0 | 0 | 0 | 0 | 0.95737 |
| standard4 | weak | existing | 222 | 218 | 0 | 12 | 8 | 0 | 0.90178 |
| standard4 | main | facet | 2658 | 2658 | 0 | 0 | 0 | 0 | 0.95737 |
| standard4 | weak | facet | 222 | 218 | 0 | 0 | 0 | 0 | 1.1457 |
| standard4 | main | patch | 2658 | 2658 | 0 | 0 | 0 | 0 | 0.95737 |
| standard4 | weak | patch | 222 | 218 | 0 | 0 | 0 | 0 | 1.1457 |
| standard4 | main | either | 2658 | 2658 | 0 | 0 | 0 | 0 | 0.95737 |
| standard4 | weak | either | 222 | 218 | 0 | 12 | 8 | 0 | 0.90178 |

## Cost and signed heights

Linux x64 on AMD EPYC 9V74 80-Core Processor. One low-priority worker per solve on a shared
four-core quota. Wall and CPU seconds cover remeshing, the linear
solve and all correction experiments including field export. Peak is
process RSS. Extra is elapsed time within the callback. Cos is the
smallest normal alignment with the patch. The last two columns give
the maximum difference in signed height from the analytic motion.

| Run | GHz | Unknowns | Wall s | CPU s | MiB | Extra s | Cos | Facet μm | Fit μm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| axes-tiny-4 | 1.27 | 258 | 1.828 | 1.487 | 83.3 | 0.257 | 0.9639 | 81.505 | 14.05 |
| twist-tiny-4 | 2.86 | 282 | 2.850 | 2.342 | 84.5 | 0.164 | 0.9672 | 74.122 | 13.003 |
| resin-tiny-4 | 1.33 | 564 | 3.699 | 3.114 | 96.9 | 0.148 | 0.9672 | 74.122 | 13.003 |
| magnet-tiny-4 | 2.04 | 912 | 6.724 | 5.603 | 119.3 | 0.322 | 0.9807 | 68.277 | 8.2775 |
| film-tiny-4 | 1.52 | 516 | 2.128 | 1.762 | 93.9 | 0.061 | 0.9639 | 81.505 | 14.05 |
| inductive-tiny-4 | 1.97 | 588 | 3.827 | 3.100 | 97.6 | 0.316 | 0.9672 | 69.727 | 11.512 |
| capacitive-tiny-4 | 1.24 | 1,104 | 6.753 | 5.582 | 129.2 | 0.378 | 0.9819 | 72.936 | 7.0169 |
| contrast-tiny-4 | 2.36 | 2,262 | 24.695 | 19.475 | 239.0 | 0.634 | 0.9908 | 69.632 | 3.057 |
| axes-mid-4 | 1.27 | 750 | 5.263 | 4.007 | 108.7 | 0.205 | 0.9879 | 80.488 | 5.487 |
| twist-mid-4 | 2.86 | 750 | 3.497 | 2.750 | 107.0 | 0.206 | 0.986 | 72.529 | 5.5982 |
| resin-mid-4 | 1.33 | 1,500 | 11.390 | 9.155 | 167.8 | 0.433 | 0.986 | 72.529 | 5.5982 |
| magnet-mid-4 | 2.04 | 1,506 | 14.662 | 11.810 | 169.0 | 0.603 | 0.9876 | 71.398 | 4.5411 |
| film-mid-4 | 1.52 | 1,500 | 15.425 | 7.280 | 166.8 | 0.359 | 0.9879 | 80.488 | 5.487 |
| inductive-mid-4 | 1.97 | 1,506 | 8.355 | 6.332 | 167.7 | 0.615 | 0.9876 | 71.398 | 4.5411 |
| capacitive-mid-4 | 1.24 | 1,854 | 14.120 | 11.171 | 205.7 | 0.392 | 0.9886 | 73.49 | 4.6371 |
| contrast-mid-4 | 2.36 | 3,966 | 48.810 | 34.816 | 575.3 | 1.813 | 0.9946 | 70.777 | 2.1637 |
| axes-tiny-3 | 1.27 | 264 | 1.103 | 0.882 | 80.6 | 0.068 | 0.964 | 317.94 | 20.528 |
| twist-tiny-3 | 2.86 | 255 | 2.051 | 1.657 | 80.7 | 0.095 | 0.9605 | 292.09 | 26.634 |
| resin-tiny-3 | 1.33 | 510 | 4.177 | 2.990 | 90.9 | 0.167 | 0.9605 | 292.09 | 26.634 |
| magnet-tiny-3 | 2.04 | 882 | 7.121 | 5.695 | 113.7 | 0.871 | 0.9798 | 284.88 | 14.936 |
| film-tiny-3 | 1.52 | 528 | 2.890 | 2.141 | 91.4 | 0.083 | 0.964 | 317.94 | 20.528 |
| inductive-tiny-3 | 1.97 | 504 | 1.420 | 1.088 | 90.4 | 0.114 | 0.9586 | 262.29 | 21.108 |
| capacitive-tiny-3 | 1.24 | 1,116 | 4.297 | 3.369 | 128.1 | 0.258 | 0.9822 | 292.26 | 18.117 |
| contrast-tiny-3 | 2.36 | 2,712 | 17.074 | 13.339 | 307.4 | 0.234 | 0.9902 | 276.74 | 17.529 |
| axes-mid-3 | 1.27 | 762 | 3.885 | 2.953 | 104.9 | 0.126 | 0.9883 | 317.41 | 14.488 |
| twist-mid-3 | 2.86 | 750 | 2.791 | 2.183 | 104.2 | 0.107 | 0.987 | 292.99 | 18.742 |
| resin-mid-3 | 1.33 | 1,500 | 7.213 | 5.802 | 164.3 | 0.176 | 0.987 | 292.99 | 18.742 |
| magnet-mid-3 | 2.04 | 1,584 | 10.619 | 8.601 | 173.1 | 0.321 | 0.9885 | 281.53 | 17.548 |
| film-mid-3 | 1.52 | 1,524 | 8.590 | 6.967 | 167.1 | 0.179 | 0.9883 | 317.41 | 14.488 |
| inductive-mid-3 | 1.97 | 1,584 | 5.128 | 3.879 | 173.3 | 0.289 | 0.9885 | 281.53 | 17.548 |
| capacitive-mid-3 | 1.24 | 1,764 | 6.803 | 5.377 | 192.3 | 0.183 | 0.9889 | 293.25 | 19.818 |
| contrast-mid-3 | 2.36 | 3,840 | 47.188 | 28.673 | 541.4 | 0.692 | 0.9955 | 278.81 | 16.447 |
| axes-standard-4 | 1.27 | 2,664 | 35.631 | 17.280 | 291.1 | 1.534 | 0.9962 | 80.156 | 1.7666 |
| twist-standard-4 | 2.86 | 2,685 | 20.158 | 15.877 | 294.0 | 0.503 | 0.9959 | 75.678 | 2.4739 |
| resin-standard-4 | 1.33 | 5,370 | 69.154 | 56.008 | 990.0 | 1.021 | 0.9959 | 75.678 | 2.4739 |
| magnet-standard-4 | 2.04 | 5,352 | 68.432 | 55.135 | 983.9 | 0.652 | 0.9961 | 71.492 | 2.3494 |
| film-standard-4 | 1.52 | 5,328 | 45.632 | 37.140 | 813.6 | 0.990 | 0.9962 | 80.156 | 1.7666 |
| inductive-standard-4 | 1.97 | 5,352 | 44.444 | 35.789 | 820.6 | 1.138 | 0.9961 | 71.492 | 2.3494 |
| capacitive-standard-4 | 1.24 | 5,370 | 60.515 | 35.105 | 824.7 | 0.966 | 0.9959 | 75.678 | 2.4739 |
| contrast-standard-4 | 2.36 | 5,352 | 81.200 | 59.553 | 983.5 | 0.868 | 0.9961 | 71.492 | 2.3494 |

## All runs

Leak measures maximum absolute field in meters below the numerical
zero threshold. [Every sample over 1 dB for any method](star_misses.csv)
includes all signed changes relative to the analytic boundary problem.

| Case | Estimate | Main | ≤1 dB % | >3 | Worst dB | Weak | >3 | Worst dB | Complex | Leak m |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| axes-tiny-4 | field | 320 | 98.125 | 0 | 1.4542 | 40 | 10 | 4.6715 | 0.031318 | 0 |
| axes-tiny-4 | facet | 320 | 100.000 | 0 | 0.12086 | 40 | 0 | 1.9946 | 0.0033535 | 0 |
| axes-tiny-4 | rawfit | 320 | 100.000 | 0 | 0.13014 | 40 | 0 | 2.0978 | 0.0018476 | 0 |
| axes-tiny-4 | patch | 320 | 100.000 | 0 | 0.13014 | 40 | 0 | 2.0978 | 0.0018476 | 0 |
| axes-tiny-4 | analytic | 320 | 100.000 | 0 | 0.12936 | 40 | 0 | 2.0652 | 0.0018364 | 0 |
| twist-tiny-4 | field | 332 | 73.795 | 22 | 12.391 | 28 | 24 | 25.537 | 0.074809 | 0 |
| twist-tiny-4 | facet | 332 | 98.795 | 0 | 1.4183 | 28 | 10 | 14.405 | 0.014485 | 0 |
| twist-tiny-4 | rawfit | 332 | 98.795 | 0 | 1.3004 | 28 | 10 | 13.906 | 0.0081559 | 0 |
| twist-tiny-4 | patch | 332 | 98.795 | 0 | 1.3004 | 28 | 10 | 13.906 | 0.0081559 | 0 |
| twist-tiny-4 | analytic | 332 | 98.795 | 0 | 1.3122 | 28 | 10 | 13.907 | 0.0081388 | 0 |
| resin-tiny-4 | field | 348 | 87.356 | 0 | 2.9119 | 12 | 2 | 6.868 | 0.072189 | 0 |
| resin-tiny-4 | facet | 348 | 100.000 | 0 | 0.95508 | 12 | 0 | 1.5538 | 0.013861 | 0 |
| resin-tiny-4 | rawfit | 348 | 100.000 | 0 | 0.87901 | 12 | 0 | 1.606 | 0.0046037 | 0 |
| resin-tiny-4 | patch | 348 | 100.000 | 0 | 0.87901 | 12 | 0 | 1.606 | 0.0046037 | 0 |
| resin-tiny-4 | analytic | 348 | 100.000 | 0 | 0.87631 | 12 | 0 | 1.6081 | 0.004581 | 0 |
| magnet-tiny-4 | field | 360 | 98.889 | 0 | 1.9008 | 0 | 0 | 0 | 0.035707 | 0 |
| magnet-tiny-4 | facet | 360 | 98.889 | 0 | 1.4435 | 0 | 0 | 0 | 0.019164 | 0 |
| magnet-tiny-4 | rawfit | 360 | 98.889 | 0 | 1.4301 | 0 | 0 | 0 | 0.01713 | 0 |
| magnet-tiny-4 | patch | 360 | 98.889 | 0 | 1.4301 | 0 | 0 | 0 | 0.01713 | 0 |
| magnet-tiny-4 | analytic | 360 | 98.889 | 0 | 1.4315 | 0 | 0 | 0 | 0.017117 | 0 |
| film-tiny-4 | field | 342 | 63.743 | 20 | 5.9923 | 18 | 14 | 17.04 | 0.13256 | 0 |
| film-tiny-4 | facet | 342 | 97.661 | 0 | 1.9907 | 18 | 12 | 14.55 | 0.02521 | 0 |
| film-tiny-4 | rawfit | 342 | 98.830 | 0 | 1.9007 | 18 | 12 | 14.661 | 0.017691 | 0 |
| film-tiny-4 | patch | 342 | 98.246 | 0 | 1.9002 | 18 | 14 | 14.54 | 0.018111 | 0 |
| film-tiny-4 | analytic | 342 | 98.246 | 0 | 1.8932 | 18 | 14 | 14.516 | 0.018102 | 0 |
| inductive-tiny-4 | field | 332 | 75.904 | 16 | 11.312 | 28 | 12 | 15.236 | 0.056905 | 0 |
| inductive-tiny-4 | facet | 332 | 98.193 | 0 | 1.9071 | 28 | 6 | 9.3458 | 0.031029 | 0 |
| inductive-tiny-4 | rawfit | 332 | 98.193 | 0 | 1.7483 | 28 | 6 | 8.5624 | 0.028232 | 0 |
| inductive-tiny-4 | patch | 332 | 97.590 | 0 | 1.811 | 28 | 6 | 8.5898 | 0.028462 | 0 |
| inductive-tiny-4 | analytic | 332 | 97.590 | 0 | 1.8104 | 28 | 6 | 8.5836 | 0.028465 | 0 |
| capacitive-tiny-4 | field | 268 | 100.000 | 0 | 0.37277 | 92 | 2 | 3.9083 | 0.0032138 | 0 |
| capacitive-tiny-4 | facet | 268 | 100.000 | 0 | 0.43115 | 92 | 2 | 3.3062 | 0.0022439 | 0 |
| capacitive-tiny-4 | rawfit | 268 | 100.000 | 0 | 0.3748 | 92 | 2 | 3.5222 | 0.0011575 | 0 |
| capacitive-tiny-4 | patch | 268 | 100.000 | 0 | 0.41964 | 92 | 2 | 3.5624 | 0.0011976 | 0 |
| capacitive-tiny-4 | analytic | 268 | 100.000 | 0 | 0.42048 | 92 | 2 | 3.5639 | 0.0011974 | 0 |
| contrast-tiny-4 | field | 356 | 100.000 | 0 | 0.62487 | 4 | 0 | 0.89145 | 0.035416 | 0 |
| contrast-tiny-4 | facet | 356 | 100.000 | 0 | 0.61607 | 4 | 0 | 0.52435 | 0.035803 | 0 |
| contrast-tiny-4 | rawfit | 356 | 100.000 | 0 | 0.61481 | 4 | 0 | 0.71329 | 0.026274 | 0 |
| contrast-tiny-4 | patch | 356 | 100.000 | 0 | 0.61481 | 4 | 0 | 0.71329 | 0.026274 | 0 |
| contrast-tiny-4 | analytic | 356 | 100.000 | 0 | 0.60912 | 4 | 0 | 0.70964 | 0.026022 | 0 |
| axes-mid-4 | field | 320 | 100.000 | 0 | 0.027783 | 40 | 0 | 0.20101 | 0.0022455 | 0 |
| axes-mid-4 | facet | 320 | 100.000 | 0 | 0.024843 | 40 | 0 | 0.38692 | 0.0020122 | 0 |
| axes-mid-4 | rawfit | 320 | 100.000 | 0 | 0.0068134 | 40 | 0 | 0.28229 | 0.00035229 | 0 |
| axes-mid-4 | patch | 320 | 100.000 | 0 | 0.0068134 | 40 | 0 | 0.28229 | 0.00035229 | 0 |
| axes-mid-4 | analytic | 320 | 100.000 | 0 | 0.006758 | 40 | 0 | 0.28554 | 0.00035597 | 0 |
| twist-mid-4 | field | 332 | 100.000 | 0 | 0.7467 | 28 | 2 | 9.1335 | 0.0098211 | 0 |
| twist-mid-4 | facet | 332 | 100.000 | 0 | 0.34551 | 28 | 2 | 3.6522 | 0.0090079 | 0 |
| twist-mid-4 | rawfit | 332 | 100.000 | 0 | 0.28074 | 28 | 2 | 6.8712 | 0.0022442 | 0 |
| twist-mid-4 | patch | 332 | 100.000 | 0 | 0.28074 | 28 | 2 | 6.8712 | 0.0022442 | 0 |
| twist-mid-4 | analytic | 332 | 100.000 | 0 | 0.27858 | 28 | 2 | 6.8108 | 0.0022721 | 0 |
| resin-mid-4 | field | 348 | 100.000 | 0 | 0.27893 | 12 | 0 | 0.34495 | 0.012387 | 0 |
| resin-mid-4 | facet | 348 | 100.000 | 0 | 0.21855 | 12 | 0 | 0.422 | 0.010609 | 0 |
| resin-mid-4 | rawfit | 348 | 100.000 | 0 | 0.16355 | 12 | 0 | 0.44935 | 0.00085388 | 0 |
| resin-mid-4 | patch | 348 | 100.000 | 0 | 0.16355 | 12 | 0 | 0.44935 | 0.00085388 | 0 |
| resin-mid-4 | analytic | 348 | 100.000 | 0 | 0.16285 | 12 | 0 | 0.44847 | 0.00088536 | 0 |
| magnet-mid-4 | field | 360 | 99.444 | 0 | 1.0181 | 0 | 0 | 0 | 0.015831 | 0 |
| magnet-mid-4 | facet | 360 | 99.444 | 0 | 1.1635 | 0 | 0 | 0 | 0.015251 | 0 |
| magnet-mid-4 | rawfit | 360 | 99.444 | 0 | 1.0073 | 0 | 0 | 0 | 0.0052318 | 0 |
| magnet-mid-4 | patch | 360 | 99.444 | 0 | 1.0073 | 0 | 0 | 0 | 0.0052318 | 0 |
| magnet-mid-4 | analytic | 360 | 99.444 | 0 | 1.0075 | 0 | 0 | 0 | 0.0052203 | 0 |
| film-mid-4 | field | 342 | 100.000 | 0 | 0.46335 | 18 | 0 | 0.64281 | 0.014063 | 0 |
| film-mid-4 | facet | 342 | 100.000 | 0 | 0.31421 | 18 | 0 | 1.8625 | 0.012629 | 0 |
| film-mid-4 | rawfit | 342 | 100.000 | 0 | 0.30205 | 18 | 0 | 1.4276 | 0.0048361 | 0 |
| film-mid-4 | patch | 342 | 100.000 | 0 | 0.31193 | 18 | 0 | 1.4793 | 0.0049793 | 0 |
| film-mid-4 | analytic | 342 | 100.000 | 0 | 0.31198 | 18 | 0 | 1.4935 | 0.0050035 | 0 |
| inductive-mid-4 | field | 332 | 100.000 | 0 | 0.84988 | 28 | 2 | 5.3666 | 0.014435 | 0 |
| inductive-mid-4 | facet | 332 | 100.000 | 0 | 0.67715 | 28 | 4 | 13.349 | 0.015204 | 0 |
| inductive-mid-4 | rawfit | 332 | 100.000 | 0 | 0.64288 | 28 | 4 | 7.9625 | 0.011937 | 0 |
| inductive-mid-4 | patch | 332 | 100.000 | 0 | 0.64888 | 28 | 4 | 8.1222 | 0.012028 | 0 |
| inductive-mid-4 | analytic | 332 | 100.000 | 0 | 0.64701 | 28 | 4 | 8.1393 | 0.012043 | 0 |
| capacitive-mid-4 | field | 268 | 100.000 | 0 | 0.24737 | 92 | 0 | 1.2049 | 0.00215 | 0 |
| capacitive-mid-4 | facet | 268 | 100.000 | 0 | 0.22564 | 92 | 0 | 1.9035 | 0.0019395 | 0 |
| capacitive-mid-4 | rawfit | 268 | 100.000 | 0 | 0.17103 | 92 | 0 | 1.9043 | 0.00066299 | 0 |
| capacitive-mid-4 | patch | 268 | 100.000 | 0 | 0.21808 | 92 | 0 | 2.0309 | 0.0006757 | 0 |
| capacitive-mid-4 | analytic | 268 | 100.000 | 0 | 0.21827 | 92 | 0 | 2.037 | 0.00067722 | 0 |
| contrast-mid-4 | field | 356 | 100.000 | 0 | 0.90425 | 4 | 0 | 0.75554 | 0.048732 | 0 |
| contrast-mid-4 | facet | 356 | 100.000 | 0 | 0.90169 | 4 | 0 | 0.7124 | 0.049346 | 0 |
| contrast-mid-4 | rawfit | 356 | 100.000 | 0 | 0.28801 | 4 | 0 | 0.23204 | 0.011677 | 0 |
| contrast-mid-4 | patch | 356 | 100.000 | 0 | 0.28801 | 4 | 0 | 0.23204 | 0.011677 | 0 |
| contrast-mid-4 | analytic | 356 | 100.000 | 0 | 0.28231 | 4 | 0 | 0.23053 | 0.011428 | 0 |
| axes-tiny-3 | field | 320 | 96.250 | 2 | 3.0949 | 40 | 12 | 10.686 | 0.03281 | 0 |
| axes-tiny-3 | facet | 320 | 100.000 | 0 | 0.13132 | 40 | 0 | 1.1697 | 0.0085878 | 0 |
| axes-tiny-3 | rawfit | 320 | 100.000 | 0 | 0.09669 | 40 | 0 | 1.2818 | 0.0019814 | 0 |
| axes-tiny-3 | patch | 320 | 100.000 | 0 | 0.09669 | 40 | 0 | 1.2818 | 0.0019814 | 0 |
| axes-tiny-3 | analytic | 320 | 100.000 | 0 | 0.099162 | 40 | 0 | 1.3498 | 0.0020147 | 0 |
| twist-tiny-3 | field | 332 | 73.494 | 34 | 13.109 | 28 | 22 | 25.466 | 0.14151 | 0 |
| twist-tiny-3 | facet | 332 | 90.964 | 0 | 2.2437 | 28 | 9 | 14.748 | 0.034287 | 0 |
| twist-tiny-3 | rawfit | 332 | 95.783 | 0 | 2.0834 | 28 | 10 | 15.095 | 0.0096704 | 0 |
| twist-tiny-3 | patch | 332 | 95.783 | 0 | 2.0834 | 28 | 10 | 15.095 | 0.0096704 | 0 |
| twist-tiny-3 | analytic | 332 | 96.386 | 0 | 2.0969 | 28 | 10 | 15.209 | 0.010081 | 0 |
| resin-tiny-3 | field | 348 | 6.322 | 0 | 2.3956 | 12 | 4 | 8.5624 | 0.14666 | 0 |
| resin-tiny-3 | facet | 348 | 95.977 | 0 | 1.4526 | 12 | 0 | 1.5766 | 0.045934 | 0 |
| resin-tiny-3 | rawfit | 348 | 98.851 | 0 | 1.3049 | 12 | 0 | 1.2249 | 0.010458 | 0 |
| resin-tiny-3 | patch | 348 | 98.851 | 0 | 1.3049 | 12 | 0 | 1.2249 | 0.010458 | 0 |
| resin-tiny-3 | analytic | 348 | 98.851 | 0 | 1.3031 | 12 | 0 | 1.2188 | 0.010547 | 0 |
| magnet-tiny-3 | field | 360 | 96.667 | 0 | 1.5929 | 0 | 0 | 0 | 0.082754 | 0 |
| magnet-tiny-3 | facet | 360 | 98.333 | 0 | 2.437 | 0 | 0 | 0 | 0.058633 | 0 |
| magnet-tiny-3 | rawfit | 360 | 98.333 | 0 | 1.6088 | 0 | 0 | 0 | 0.013333 | 0 |
| magnet-tiny-3 | patch | 360 | 98.333 | 0 | 1.6088 | 0 | 0 | 0 | 0.013333 | 0 |
| magnet-tiny-3 | analytic | 360 | 98.333 | 0 | 1.601 | 0 | 0 | 0 | 0.012973 | 0 |
| film-tiny-3 | field | 342 | 62.281 | 16 | 12.975 | 18 | 10 | 14.787 | 0.16173 | 0 |
| film-tiny-3 | facet | 342 | 96.491 | 0 | 2.979 | 18 | 10 | 10.866 | 0.050857 | 0 |
| film-tiny-3 | rawfit | 342 | 95.906 | 0 | 2.2681 | 18 | 6 | 11.819 | 0.018241 | 0 |
| film-tiny-3 | patch | 342 | 96.491 | 0 | 2.3526 | 18 | 8 | 12.208 | 0.018993 | 0 |
| film-tiny-3 | analytic | 342 | 96.491 | 0 | 2.3232 | 18 | 8 | 12.233 | 0.019422 | 0 |
| inductive-tiny-3 | field | 332 | 72.892 | 40 | 14.343 | 28 | 18 | 18.138 | 0.10135 | 0 |
| inductive-tiny-3 | facet | 332 | 87.952 | 0 | 2.5808 | 28 | 10 | 10.612 | 0.038835 | 0 |
| inductive-tiny-3 | rawfit | 332 | 91.566 | 0 | 2.0618 | 28 | 6 | 9.7808 | 0.026981 | 0 |
| inductive-tiny-3 | patch | 332 | 89.759 | 0 | 1.993 | 28 | 6 | 9.9972 | 0.026913 | 0 |
| inductive-tiny-3 | analytic | 332 | 89.759 | 0 | 2.0038 | 28 | 6 | 10.045 | 0.027147 | 0 |
| capacitive-tiny-3 | field | 268 | 100.000 | 0 | 0.6283 | 92 | 2 | 4.7212 | 0.0083 | 0 |
| capacitive-tiny-3 | facet | 268 | 100.000 | 0 | 0.39938 | 92 | 0 | 1.2053 | 0.007086 | 0 |
| capacitive-tiny-3 | rawfit | 268 | 100.000 | 0 | 0.4331 | 92 | 0 | 1.2031 | 0.0016804 | 0 |
| capacitive-tiny-3 | patch | 268 | 100.000 | 0 | 0.24373 | 92 | 0 | 1.2479 | 0.0015089 | 0 |
| capacitive-tiny-3 | analytic | 268 | 100.000 | 0 | 0.2374 | 92 | 0 | 1.2546 | 0.0014868 | 0 |
| contrast-tiny-3 | field | 356 | 60.955 | 9 | 3.7663 | 4 | 0 | 2.229 | 0.2018 | 0 |
| contrast-tiny-3 | facet | 356 | 60.393 | 9 | 3.7443 | 4 | 0 | 1.5874 | 0.20353 | 0 |
| contrast-tiny-3 | rawfit | 356 | 98.315 | 0 | 1.2229 | 4 | 0 | 1.7921 | 0.058321 | 0 |
| contrast-tiny-3 | patch | 356 | 98.315 | 0 | 1.2229 | 4 | 0 | 1.7921 | 0.058321 | 0 |
| contrast-tiny-3 | analytic | 356 | 98.315 | 0 | 1.2254 | 4 | 0 | 1.7514 | 0.055442 | 0 |
| axes-mid-3 | field | 320 | 100.000 | 0 | 0.1459 | 40 | 0 | 0.66757 | 0.0075267 | 0 |
| axes-mid-3 | facet | 320 | 100.000 | 0 | 0.096815 | 40 | 0 | 0.2886 | 0.007315 | 0 |
| axes-mid-3 | rawfit | 320 | 100.000 | 0 | 0.0052548 | 40 | 0 | 0.20104 | 0.00027029 | 0 |
| axes-mid-3 | patch | 320 | 100.000 | 0 | 0.0052548 | 40 | 0 | 0.20104 | 0.00027029 | 0 |
| axes-mid-3 | analytic | 320 | 100.000 | 0 | 0.0055837 | 40 | 0 | 0.2345 | 0.00031235 | 0 |
| twist-mid-3 | field | 332 | 99.398 | 0 | 1.0551 | 28 | 8 | 5.0563 | 0.028735 | 0 |
| twist-mid-3 | facet | 332 | 100.000 | 0 | 0.64271 | 28 | 4 | 4.5283 | 0.027091 | 0 |
| twist-mid-3 | rawfit | 332 | 100.000 | 0 | 0.25857 | 28 | 0 | 2.8523 | 0.0016492 | 0 |
| twist-mid-3 | patch | 332 | 100.000 | 0 | 0.25857 | 28 | 0 | 2.8523 | 0.0016492 | 0 |
| twist-mid-3 | analytic | 332 | 100.000 | 0 | 0.25406 | 28 | 2 | 3.2935 | 0.0018859 | 0 |
| resin-mid-3 | field | 348 | 100.000 | 0 | 0.68764 | 12 | 0 | 0.66171 | 0.041557 | 0 |
| resin-mid-3 | facet | 348 | 100.000 | 0 | 0.6163 | 12 | 0 | 0.65686 | 0.040774 | 0 |
| resin-mid-3 | rawfit | 348 | 100.000 | 0 | 0.18957 | 12 | 0 | 0.20635 | 0.0010287 | 0 |
| resin-mid-3 | patch | 348 | 100.000 | 0 | 0.18957 | 12 | 0 | 0.20635 | 0.0010287 | 0 |
| resin-mid-3 | analytic | 348 | 100.000 | 0 | 0.19574 | 12 | 0 | 0.20939 | 0.0011073 | 0 |
| magnet-mid-3 | field | 360 | 100.000 | 0 | 0.91133 | 0 | 0 | 0 | 0.055824 | 0 |
| magnet-mid-3 | facet | 360 | 100.000 | 0 | 0.90924 | 0 | 0 | 0 | 0.055489 | 0 |
| magnet-mid-3 | rawfit | 360 | 99.444 | 0 | 1.1599 | 0 | 0 | 0 | 0.0071205 | 0 |
| magnet-mid-3 | patch | 360 | 99.444 | 0 | 1.1599 | 0 | 0 | 0 | 0.0071205 | 0 |
| magnet-mid-3 | analytic | 360 | 99.444 | 0 | 1.164 | 0 | 0 | 0 | 0.0065208 | 0 |
| film-mid-3 | field | 342 | 100.000 | 0 | 0.72108 | 18 | 0 | 2.6054 | 0.039574 | 0 |
| film-mid-3 | facet | 342 | 100.000 | 0 | 0.63894 | 18 | 0 | 0.69011 | 0.038027 | 0 |
| film-mid-3 | rawfit | 342 | 100.000 | 0 | 0.30056 | 18 | 0 | 0.60037 | 0.0040894 | 0 |
| film-mid-3 | patch | 342 | 100.000 | 0 | 0.32563 | 18 | 0 | 0.57991 | 0.0042025 | 0 |
| film-mid-3 | analytic | 342 | 100.000 | 0 | 0.31535 | 18 | 0 | 0.62205 | 0.0046805 | 0 |
| inductive-mid-3 | field | 332 | 100.000 | 0 | 0.87307 | 28 | 4 | 8.7346 | 0.022384 | 0 |
| inductive-mid-3 | facet | 332 | 99.398 | 0 | 1.0825 | 28 | 4 | 6.8671 | 0.022742 | 0 |
| inductive-mid-3 | rawfit | 332 | 100.000 | 0 | 0.60847 | 28 | 2 | 4.4534 | 0.0099506 | 0 |
| inductive-mid-3 | patch | 332 | 100.000 | 0 | 0.60339 | 28 | 2 | 4.3965 | 0.010126 | 0 |
| inductive-mid-3 | analytic | 332 | 100.000 | 0 | 0.59966 | 28 | 2 | 4.4559 | 0.01032 | 0 |
| capacitive-mid-3 | field | 268 | 100.000 | 0 | 0.29649 | 92 | 0 | 0.77668 | 0.0071827 | 0 |
| capacitive-mid-3 | facet | 268 | 100.000 | 0 | 0.27882 | 92 | 0 | 0.67479 | 0.0070807 | 0 |
| capacitive-mid-3 | rawfit | 268 | 100.000 | 0 | 0.2169 | 92 | 0 | 0.51466 | 0.00079476 | 0 |
| capacitive-mid-3 | patch | 268 | 100.000 | 0 | 0.17803 | 92 | 0 | 0.91573 | 0.00092606 | 0 |
| capacitive-mid-3 | analytic | 268 | 100.000 | 0 | 0.18456 | 92 | 0 | 0.93453 | 0.00096096 | 0 |
| contrast-mid-3 | field | 356 | 57.584 | 9 | 3.8557 | 4 | 0 | 2.8467 | 0.21146 | 0 |
| contrast-mid-3 | facet | 356 | 56.742 | 9 | 3.9352 | 4 | 0 | 2.8854 | 0.21526 | 0 |
| contrast-mid-3 | rawfit | 356 | 96.629 | 0 | 1.3558 | 4 | 0 | 1.7777 | 0.04936 | 0 |
| contrast-mid-3 | patch | 356 | 96.629 | 0 | 1.3558 | 4 | 0 | 1.7777 | 0.04936 | 0 |
| contrast-mid-3 | analytic | 356 | 96.629 | 0 | 1.3449 | 4 | 0 | 1.7671 | 0.049391 | 0 |
| axes-standard-4 | field | 320 | 100.000 | 0 | 0.022028 | 40 | 0 | 0.059277 | 0.0018083 | 0 |
| axes-standard-4 | facet | 320 | 100.000 | 0 | 0.02241 | 40 | 0 | 0.043292 | 0.0018374 | 0 |
| axes-standard-4 | rawfit | 320 | 100.000 | 0 | 0.0010858 | 40 | 0 | 0.029973 | 5.0009e-05 | 0 |
| axes-standard-4 | patch | 320 | 100.000 | 0 | 0.0010858 | 40 | 0 | 0.029973 | 5.0009e-05 | 0 |
| axes-standard-4 | analytic | 320 | 100.000 | 0 | 0.0011071 | 40 | 0 | 0.028415 | 5.2079e-05 | 0 |
| twist-standard-4 | field | 332 | 100.000 | 0 | 0.14848 | 28 | 0 | 1.0338 | 0.0066393 | 0 |
| twist-standard-4 | facet | 332 | 100.000 | 0 | 0.16683 | 28 | 0 | 1.1113 | 0.0067421 | 0 |
| twist-standard-4 | rawfit | 332 | 100.000 | 0 | 0.028061 | 28 | 0 | 0.3234 | 0.00035795 | 0 |
| twist-standard-4 | patch | 332 | 100.000 | 0 | 0.028061 | 28 | 0 | 0.3234 | 0.00035795 | 0 |
| twist-standard-4 | analytic | 332 | 100.000 | 0 | 0.027125 | 28 | 0 | 0.34711 | 0.00037747 | 0 |
| resin-standard-4 | field | 348 | 100.000 | 0 | 0.1511 | 12 | 0 | 0.15391 | 0.01002 | 0 |
| resin-standard-4 | facet | 348 | 100.000 | 0 | 0.1417 | 12 | 0 | 0.1418 | 0.010175 | 0 |
| resin-standard-4 | rawfit | 348 | 100.000 | 0 | 0.025152 | 12 | 0 | 0.030265 | 7.3283e-05 | 0 |
| resin-standard-4 | patch | 348 | 100.000 | 0 | 0.025152 | 12 | 0 | 0.030265 | 7.3283e-05 | 0 |
| resin-standard-4 | analytic | 348 | 100.000 | 0 | 0.025426 | 12 | 0 | 0.030669 | 0.00010436 | 0 |
| magnet-standard-4 | field | 360 | 100.000 | 0 | 0.19163 | 0 | 0 | 0 | 0.014104 | 0 |
| magnet-standard-4 | facet | 360 | 100.000 | 0 | 0.19545 | 0 | 0 | 0 | 0.014301 | 0 |
| magnet-standard-4 | rawfit | 360 | 100.000 | 0 | 0.051756 | 0 | 0 | 0 | 0.00069957 | 0 |
| magnet-standard-4 | patch | 360 | 100.000 | 0 | 0.051756 | 0 | 0 | 0 | 0.00069957 | 0 |
| magnet-standard-4 | analytic | 360 | 100.000 | 0 | 0.052374 | 0 | 0 | 0 | 0.00064639 | 0 |
| film-standard-4 | field | 342 | 100.000 | 0 | 0.12848 | 18 | 0 | 1.1457 | 0.009543 | 0 |
| film-standard-4 | facet | 342 | 100.000 | 0 | 0.12067 | 18 | 0 | 1.0098 | 0.009518 | 0 |
| film-standard-4 | rawfit | 342 | 100.000 | 0 | 0.088634 | 18 | 0 | 1.2125 | 0.0011504 | 0 |
| film-standard-4 | patch | 342 | 100.000 | 0 | 0.085842 | 18 | 0 | 1.2038 | 0.0012054 | 0 |
| film-standard-4 | analytic | 342 | 100.000 | 0 | 0.086672 | 18 | 0 | 1.1995 | 0.0012344 | 0 |
| inductive-standard-4 | field | 332 | 100.000 | 0 | 0.23707 | 28 | 0 | 0.64998 | 0.0061427 | 0 |
| inductive-standard-4 | facet | 332 | 100.000 | 0 | 0.24762 | 28 | 0 | 0.81613 | 0.0061507 | 0 |
| inductive-standard-4 | rawfit | 332 | 100.000 | 0 | 0.11495 | 28 | 0 | 0.93155 | 0.0030348 | 0 |
| inductive-standard-4 | patch | 332 | 100.000 | 0 | 0.11745 | 28 | 0 | 0.90017 | 0.0030952 | 0 |
| inductive-standard-4 | analytic | 332 | 100.000 | 0 | 0.11766 | 28 | 0 | 0.89967 | 0.0031082 | 0 |
| capacitive-standard-4 | field | 268 | 100.000 | 0 | 0.074281 | 92 | 0 | 0.61395 | 0.001763 | 0 |
| capacitive-standard-4 | facet | 268 | 100.000 | 0 | 0.08158 | 92 | 0 | 0.5807 | 0.0017733 | 0 |
| capacitive-standard-4 | rawfit | 268 | 100.000 | 0 | 0.041386 | 92 | 0 | 0.5137 | 0.00022683 | 0 |
| capacitive-standard-4 | patch | 268 | 100.000 | 0 | 0.059289 | 92 | 0 | 0.53928 | 0.00021229 | 0 |
| capacitive-standard-4 | analytic | 268 | 100.000 | 0 | 0.059259 | 92 | 0 | 0.54135 | 0.00021569 | 0 |
| contrast-standard-4 | field | 356 | 100.000 | 0 | 0.95737 | 4 | 0 | 0.90178 | 0.05304 | 0 |
| contrast-standard-4 | facet | 356 | 100.000 | 0 | 0.97661 | 4 | 0 | 0.90638 | 0.053655 | 0 |
| contrast-standard-4 | rawfit | 356 | 100.000 | 0 | 0.21123 | 4 | 0 | 0.060655 | 0.0071858 | 0 |
| contrast-standard-4 | patch | 356 | 100.000 | 0 | 0.21123 | 4 | 0 | 0.060655 | 0.0071858 | 0 |
| contrast-standard-4 | analytic | 356 | 100.000 | 0 | 0.20593 | 4 | 0 | 0.059909 | 0.0069588 | 0 |

## Reproduce

See [tiny4](star_tiny4.jsonl), [mid4](star_mid4.jsonl), [tiny3](star_tiny3.jsonl), [mid3](star_mid3.jsonl), [standard4](star_standard4.jsonl) and
[complex fields and changes](star_motion.npz). See the [standard
preflights](star_standard4plan.jsonl). Use `python -m checks.star_report`
for offline scoring. For new timings first generate the two sets of
series controls. Then run from tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest checks.test_star_fit
(
  for name in axes twist resin magnet film inductive capacitive contrast; do
    nice -n 19 python -m checks.star_motion "$name" standard --depth 4 --plan || exit
  done
) >results/star_standard4plan.jsonl
for depth in 4 3; do
  for level in tiny mid standard; do
    if [ "$depth" = 3 ] && [ "$level" = standard ]; then continue; fi
    (
      for name in axes twist resin magnet film inductive capacitive contrast; do
        nice -n 19 python -m checks.star_motion "$name" "$level" --depth "$depth" || exit
      done
    ) >"results/star_${level}${depth}.jsonl" || exit
  done
done
python -m checks.star_report --collect
~~~
