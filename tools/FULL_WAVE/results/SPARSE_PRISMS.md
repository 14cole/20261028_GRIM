# Keeping the transverse edges in the system

Linux x64, AMD EPYC 9V74 80-Core Processor, four BLAS and native workers on a four-core quota. One process per job. Wall time includes remeshing through the field result or preflight stop. MiB is peak process RSS. Short checks and development jobs share this host.

## What changed

Use the ordinary matched coating mesher. Inside the layer discretize Maxwell’s equations with the same edge elements as the [prism experiment](PRISMS.md). Keep private edges in the unknown vector and add their sparse terms to the free-space operator. Split this entire system into symmetry sectors and apply the symmetric direct or compressed solver. The solve includes all vertical electric coefficients. Only the outer boundary radiates. No change of material or replacement by a single impedance.

* **s** denotes the homogeneous transmission formulation on all interfaces. **w1** and **w2** use one and two prism intervals through the physical layer. A mesh label of 150 is a survey with that minimum resolution parameter. A decimal mesh label is experimental tangential spacing in *air* wavelengths. This last trial does not resolve all possible guided waves. It retains the same material in the bilinear form and checks the same size and memory limits.
* **can** uses the [GHOST can](MERIDIANS.md), with a 96-sided bare substrate. **sphere** uses the exact thin case from [the layer tests](PRISMS.md). The input sphere is an inscribed triangulation. The sphere samples a Cartesian product of azimuth and elevation. Score both VV and HH independently. The references have smooth circumferences.
* **rocket** uses the [2 mm magnetic dielectric](MESH_LAYER.md) and allows the same long pointed miter. Accepting a long miter is a geometry decision. It is not a physical measurement. At 1.5 GHz the old ordering matches that study. Survey denotes its cap1.85 run, standard and closer its two smaller nominal spacings. None establishes the actual coating shape. Plans for larger models use the released ordering.

## Resource use and diagnostics

The private edges contribute to the total unknown count. Boundary-only runs set these to zero. Interior denotes maximum interior field relative to incident amplitude at the continuation probes, where enabled. The setup and total time include a repeat for a failed angular interpolation check. See the last section.

| Job | Unknowns | Private | s | MiB | Prism setup s | Sparse entries | Residual | Interior | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| can-1.2-150-s | 1,296 | 0 | 5.12 | 106.4 | 0.000 | 0 | 1.554e-06 | 0.029643 | 3.73e-18 |
| can-1.2-survey-s | 1,872 | 0 | 6.74 | 106.4 | 0.000 | 0 | 2.509e-06 | 0.020737 | 3.7e-18 |
| can-1.2-standard-s | 6,120 | 0 | 6.94 | 175.7 | 0.000 | 0 | 4.662e-06 | 0.0078773 | 1.6e-18 |
| can-1.2-150-w1 | 1,010 | 146 | 1.33 | 106.6 | 0.040 | 10,082 | 1.958e-06 | 0.021699 | 4.02e-18 |
| can-1.2-survey-w1 | 1,458 | 210 | 2.03 | 106.5 | 0.108 | 14,562 | 2.759e-06 | 0.021581 | 3.92e-18 |
| can-1.2-standard-w1 | 4,762 | 682 | 4.27 | 125.1 | 0.171 | 47,602 | 6.307e-06 | 0.0044734 | 1.59e-18 |
| can-1.2-150-w2 | 1,588 | 724 | 3.52 | 106.4 | 0.088 | 24,484 | 6.227e-06 | 0.021757 | 4.02e-18 |
| can-1.2-survey-w2 | 2,292 | 1,044 | 2.31 | 106.4 | 0.088 | 35,364 | 7.353e-06 | 0.021919 | 3.91e-18 |
| can-1.2-standard-w2 | 7,484 | 3,404 | 5.09 | 194.6 | 0.298 | 115,604 | 1e-05 | 0.004396 | 1.61e-18 |
| sphere-1.5-150-s | 2,952 | 0 | 7.12 | 119.4 | 0.000 | 0 | 4.313e-06 | 0.0010035 | 8.63e-05 |
| sphere-1.5-survey-s | 2,952 | 0 | 9.37 | 119.6 | 0.000 | 0 | 4.313e-06 | 0.0010035 | 8.63e-05 |
| sphere-1.5-standard-s | 5,328 | 0 | 8.71 | 209.3 | 0.000 | 0 | 2.975e-06 | 0.00075552 | 9.08e-05 |
| sphere-1.5-150-w1 | 2,298 | 330 | 6.18 | 94.6 | 0.151 | 22,962 | 6.52e-06 | 0.0010185 | 0.000105 |
| sphere-1.5-survey-w1 | 2,298 | 330 | 2.79 | 94.8 | 0.072 | 22,962 | 6.52e-06 | 0.0010185 | 0.000105 |
| sphere-1.5-standard-w1 | 4,146 | 594 | 3.91 | 137.9 | 0.114 | 41,442 | 7.21e-06 | 0.00091222 | 8.22e-05 |
| sphere-1.5-150-w2 | 3,612 | 1,644 | 3.37 | 124.3 | 0.109 | 55,764 | 9.055e-06 | 0.0010184 | 0.000105 |
| sphere-1.5-survey-w2 | 3,612 | 1,644 | 3.43 | 124.0 | 0.110 | 55,764 | 9.055e-06 | 0.0010184 | 0.000105 |
| sphere-1.5-standard-w2 | 6,516 | 2,964 | 3.96 | 228.7 | 0.205 | 100,644 | 9.987e-06 | 0.00091224 | 8.22e-05 |
| rocket-1.5-0.24-w1 | 12,378 | 1,770 | 14.28 | 282.9 | 0.334 | 123,762 | 9.135e-05 | 0.13527 | 5.98e-16 |
| rocket-1.5-0.215-w1 | 14,870 | 2,126 | 17.37 | 336.0 | 0.391 | 148,682 | 0.0001181 | 0.16426 | 4.91e-16 |
| rocket-1.5-survey-w1 | 44,214 | 6,318 | 73.69 | 952.7 | 1.279 | 442,122 | 0.0001404 | 0.052493 | 3.42e-16 |
| rocket-1.5-standard-w1 | 67,314 | 9,618 | 251.92 | 1067.1 | 3.541 | 673,122 | 0.0001451 | 0.011814 | 3.3e-16 |

## Every co-polar sample

The first 40 dB of each reference form the main group. [All exceptions over 1 dB](sparse_prism_misses.csv). Full complex arrays, inputs, control fields and timings are in the raw files linked below.

| Job | Control | Main | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 dB | Weak worst dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| can-1.2-150-s | ghost | 146 | 100.00% | 0 | 0.1031 | 0 | 0 | 0.0000 | 0.010811 |
| can-1.2-survey-s | ghost | 146 | 100.00% | 0 | 0.0819 | 0 | 0 | 0.0000 | 0.0066026 |
| can-1.2-standard-s | ghost | 146 | 100.00% | 0 | 0.0423 | 0 | 0 | 0.0000 | 0.0035362 |
| can-1.2-150-w1 | ghost | 146 | 100.00% | 0 | 0.2127 | 0 | 0 | 0.0000 | 0.02091 |
| can-1.2-survey-w1 | ghost | 146 | 100.00% | 0 | 0.1817 | 0 | 0 | 0.0000 | 0.016043 |
| can-1.2-standard-w1 | ghost | 146 | 100.00% | 0 | 0.0915 | 0 | 0 | 0.0000 | 0.007631 |
| can-1.2-150-w2 | ghost | 146 | 100.00% | 0 | 0.2089 | 0 | 0 | 0.0000 | 0.020852 |
| can-1.2-survey-w2 | ghost | 146 | 100.00% | 0 | 0.1734 | 0 | 0 | 0.0000 | 0.015534 |
| can-1.2-standard-w2 | ghost | 146 | 100.00% | 0 | 0.0764 | 0 | 0 | 0.0000 | 0.0064715 |
| sphere-1.5-150-s | series | 174 | 100.00% | 0 | 0.1790 | 0 | 0 | 0.0000 | 0.027566 |
| sphere-1.5-survey-s | series | 174 | 100.00% | 0 | 0.1790 | 0 | 0 | 0.0000 | 0.027566 |
| sphere-1.5-standard-s | series | 174 | 100.00% | 0 | 0.1788 | 0 | 0 | 0.0000 | 0.027504 |
| sphere-1.5-150-w1 | series | 174 | 100.00% | 0 | 0.2545 | 0 | 0 | 0.0000 | 0.035672 |
| sphere-1.5-survey-w1 | series | 174 | 100.00% | 0 | 0.2545 | 0 | 0 | 0.0000 | 0.035672 |
| sphere-1.5-standard-w1 | series | 174 | 100.00% | 0 | 0.2165 | 0 | 0 | 0.0000 | 0.032052 |
| sphere-1.5-150-w2 | series | 174 | 100.00% | 0 | 0.2545 | 0 | 0 | 0.0000 | 0.035678 |
| sphere-1.5-survey-w2 | series | 174 | 100.00% | 0 | 0.2545 | 0 | 0 | 0.0000 | 0.035678 |
| sphere-1.5-standard-w2 | series | 174 | 100.00% | 0 | 0.2166 | 0 | 0 | 0.0000 | 0.032058 |
| rocket-1.5-0.24-w1 | survey | 716 | 43.30% | 150 | 13.4502 | 4 | 4 | 15.5205 | 0.066952 |
| rocket-1.5-0.24-w1 | standard | 718 | 56.27% | 60 | 11.9597 | 2 | 2 | 12.7791 | 0.049233 |
| rocket-1.5-0.24-w1 | closer | 716 | 60.89% | 52 | 9.1245 | 4 | 4 | 13.3030 | 0.046018 |
| rocket-1.5-0.215-w1 | survey | 716 | 44.69% | 162 | 13.9000 | 4 | 4 | 15.7525 | 0.067789 |
| rocket-1.5-0.215-w1 | standard | 718 | 59.89% | 66 | 12.1917 | 2 | 2 | 12.5465 | 0.0481 |
| rocket-1.5-0.215-w1 | closer | 716 | 62.85% | 52 | 9.5761 | 4 | 4 | 14.0144 | 0.043907 |
| rocket-1.5-survey-w1 | survey | 716 | 44.41% | 134 | 15.0883 | 4 | 4 | 15.8579 | 0.064165 |
| rocket-1.5-survey-w1 | standard | 718 | 57.66% | 70 | 12.2971 | 2 | 2 | 14.3372 | 0.044391 |
| rocket-1.5-survey-w1 | closer | 716 | 60.61% | 58 | 11.4815 | 4 | 4 | 13.7887 | 0.040191 |
| rocket-1.5-standard-w1 | survey | 716 | 46.65% | 120 | 15.3382 | 4 | 4 | 16.1931 | 0.056808 |
| rocket-1.5-standard-w1 | standard | 718 | 61.00% | 62 | 12.6323 | 2 | 2 | 13.0848 | 0.038698 |
| rocket-1.5-standard-w1 | closer | 716 | 63.97% | 50 | 11.7314 | 4 | 4 | 13.1775 | 0.034094 |

## Does the prism sequence move closer to the transmission sequence?

Use the standard one-interval finned calculation as a second comparator. Its own row against the finer transmission control appears above. Agreement between two prism calculations can conceal a common error. Compare on identical directions.

| Job | Standard prism | Within 1 dB | >3 | Worst dB | Weak >3 | Weak dB | ΔF / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|
| rocket-1.5-0.24-w1 | rocket-1.5-standard-w1 | 89.415% | 4 | 3.5027 | 2 | 7.9716 | 0.025983 |
| rocket-1.5-0.215-w1 | rocket-1.5-standard-w1 | 91.365% | 0 | 2.6307 | 2 | 4.1104 | 0.021545 |
| rocket-1.5-survey-w1 | rocket-1.5-standard-w1 | 99.164% | 0 | 1.4647 | 0 | 0.2499 | 0.0092654 |

## Larger system preflights

Measured plan time and peak RSS. These runs have no field result. The remaining columns are forecasts and are especially uncertain on this new sparse load. In particular some exterior projections see only zero columns.

| Job | Plan s | MiB | Unknowns | Estimate s | RAM GB | Budget GB | Scratch GB |
|:---|---:|---:|---:|---:|---:|---:|---:|
| rocket-3-0.24-w1 | 5.55 | 132.8 | 41,470 | 110.2 | 1.470 | 12.966 | 1.060 |
| rocket-3-0.215-w1 | 5.89 | 143.2 | 54,574 | 191.1 | 1.964 | 13.012 | 1.828 |
| rocket-3-survey-w1 | 17.41 | 282.9 | 169,878 | 1981.0 | 4.505 | 12.715 | 9.269 |
| rocket-4-0.24-w1 | 7.31 | 165.6 | 72,494 | 341.0 | 2.379 | 12.832 | 2.792 |
| rocket-4-0.215-w1 | 9.09 | 186.6 | 84,170 | 462.7 | 2.609 | 13.208 | 3.510 |
| rocket-4-survey-w1 | 29.42 | 432.2 | 281,206 | 5632.3 | 7.728 | 12.937 | 18.380 |
| rocket-10-0.24-w1 | 38.94 | 529.0 | 385,002 | 10814.5 | 12.714 | 12.714 | 26.500 |
| rocket-10-0.215-w1 | 50.19 | 677.4 | 504,758 | 19045.4 | 19.089 | 12.873 | 26.500 |

## Warnings and refusals

* can-1.2-150-s. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* can-1.2-150-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* can-1.2-150-w2. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-1.5-0.24-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-1.5-0.24-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-1.5-0.24-w1. Projected current residual exceeds 5e-5. Tighten the rank tolerance
* rocket-1.5-0.215-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-1.5-0.215-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-1.5-0.215-w1. Exterior fields fail to cancel inside the body (maximum 0.164 times the incident field). Check mesh resolution, resonances and material interfaces
* rocket-1.5-0.215-w1. Projected current residual exceeds 5e-5. Tighten the rank tolerance
* rocket-1.5-0.16-w1 refused in 26.52 s, 508.0 MiB. Hierarchical solve failed the projected residual check (0.00023). Tighten the rank tolerance or use double precision or dense LU
* rocket-1.5-survey-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-1.5-survey-w1. Projected current residual exceeds 5e-5. Tighten the rank tolerance
* rocket-1.5-survey-w2 refused in 81.66 s, 645.7 MiB. Hierarchical solve failed the projected residual check (0.000267). Tighten the rank tolerance or use double precision or dense LU
* rocket-1.5-standard-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-1.5-standard-w1. Projected current residual exceeds 5e-5. Tighten the rank tolerance
* rocket-1.5-standard-w1 repeated the solve on the requested grid after spending 107.38 s on an angular trial.
* rocket-3-0.24-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-3-0.24-w1. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket-3-0.24-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-3-0.215-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-3-0.215-w1. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket-3-0.215-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-3-survey-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-4-0.24-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-4-0.24-w1. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket-4-0.24-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-4-0.215-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-4-0.215-w1. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket-4-0.215-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-4-survey-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-10-0.24-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-10-0.24-w1. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket-10-0.24-w1. Scratch cap below 29.44 GB forecast. Compressed blocks may exceed available storage
* rocket-10-0.24-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-10-0.215-w1. Long coating miter at a sharp edge. Check the modeled tip against the physical part
* rocket-10-0.215-w1. Sampled geometry error exceeds 0.08 radians. Refine the mesh
* rocket-10-0.215-w1. Scratch cap below 44.34 GB forecast. Compressed blocks may exceed available storage
* rocket-10-0.215-w1. Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* rocket-10-0.215-w1. Estimated 19.09 GB exceeds available budget 12.87 GB
* rocket-10-survey-w1 refused in 2.12 s, 94.5 MiB. About 1,415,198 currents would exceed the surface mesh limit. Check units and frequency

## Reproduce

Raw inputs [prism_sweeps](prism_sweeps.jsonl), [prism_rocket](prism_rocket.jsonl), [prism_plans](prism_plans.jsonl). The last command rescores these files offline.

~~~bash
python -m checks.ghost_compare layer --prepare
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.prism_sweeps can survey 0 --ghz 1.2 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"minimum":150}' || exit
  python -m checks.prism_sweeps can survey 0 --ghz 1.2 --options '{"quality":"survey","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps can standard 0 --ghz 1.2 --options '{"quality":"standard","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps can survey 1 --ghz 1.2 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"minimum":150}' || exit
  python -m checks.prism_sweeps can survey 1 --ghz 1.2 --options '{"quality":"survey","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps can standard 1 --ghz 1.2 --options '{"quality":"standard","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps can survey 2 --ghz 1.2 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"minimum":150}' || exit
  python -m checks.prism_sweeps can survey 2 --ghz 1.2 --options '{"quality":"survey","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps can standard 2 --ghz 1.2 --options '{"quality":"standard","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps sphere survey 0 --ghz 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"minimum":150}' || exit
  python -m checks.prism_sweeps sphere survey 0 --ghz 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps sphere standard 0 --ghz 1.5 --options '{"quality":"standard","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps sphere survey 1 --ghz 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"minimum":150}' || exit
  python -m checks.prism_sweeps sphere survey 1 --ghz 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps sphere standard 1 --ghz 1.5 --options '{"quality":"standard","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps sphere survey 2 --ghz 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"minimum":150}' || exit
  python -m checks.prism_sweeps sphere survey 2 --ghz 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4}' || exit
  python -m checks.prism_sweeps sphere standard 2 --ghz 1.5 --options '{"quality":"standard","algorithm":"symmetric","threads":4}' || exit
) >results/prism_sweeps.jsonl
(
  python -m checks.prism_sweeps rocket survey 1 --ghz 1.5 --free 0.24 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 1.5 --free 0.215 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 1.5 --free 0.16 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12}' || exit
  python -m checks.prism_sweeps rocket survey 2 --ghz 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true}' || exit
  python -m checks.prism_sweeps rocket standard 1 --ghz 1.5 --options '{"quality":"standard","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true}' || exit
) >results/prism_rocket.jsonl
(
  python -m checks.prism_sweeps rocket survey 1 --ghz 3 --plan --stable --free 0.24 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 3 --plan --stable --free 0.215 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 3 --plan --stable --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 4 --plan --stable --free 0.24 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 4 --plan --stable --free 0.215 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 4 --plan --stable --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 10 --plan --stable --free 0.24 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 10 --plan --stable --free 0.215 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
  python -m checks.prism_sweeps rocket survey 1 --ghz 10 --plan --stable --options '{"quality":"survey","algorithm":"symmetric","threads":4,"miter_limit":12,"scratch_dir":"scratch","scratch_gb":26.5,"pack_scratch":true,"rank_tolerance":3e-05,"leaf_size":2048}' || exit
) >results/prism_plans.jsonl
python -m checks.prism_sweep_report
~~~
