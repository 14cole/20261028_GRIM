# Reducing the cost of long interactions over a complete sweep

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota and four native and BLAS workers. Run 360 monostatic azimuths on the 100 inch rocket in fresh processes, using the original [mesh ordering](../METHOD.md). Loaded is a scalar surface impedance of 100 + 15j Ω. Report peak RSS in MiB. GB and MB are decimal. Seconds include remeshing, all factorizations, fields and numerical diagnostics. Short developer tests can overlap the timed processes.

Rows uses the original matrix assembly. Joint assigns whole source leaves and divides the kernel by columns. An s suffix enables the [short coordinate search](PANELS.md) after the distance and interpolation tests pass. Repeat uses rows again. Shortening can change ranks, residuals, subsequent merges and factor cost. Compare the entire run and check the [complex fields](coordinate_fields.csv).

For 4 GHz compare VV and HH with the [double-precision disk solve](INVERSE.md). At 6 GHz compare with rows on the same discretization. Give maximum absolute changes in dB in the band down to −40 dB from the joint comparison peak and in weaker looks. ΔF / peak is the maximum complex error on both co-polarizations divided by that peak. Give cross-channel leakage at symmetry nulls in meters. These tests isolate numerical changes on a fixed mesh. All methods can share physical errors.

| Run | Currents | Wall s | MiB | Peak GB on disk | Rows / wall | Residual | Band dB | Weak dB | ΔF / peak | Cross m | Interior |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded-rows-4 | 75,024 | 284.51 | 2309.0 | 0 | 1.000× | 6.056e-06 | 0.0007124 | 0.002807 | 1.09e-06 | 6.969e-16 | 0.08597 |
| loaded-rowss-4 | 75,024 | 242.41 | 2389.2 | 0 | 1.174× | 5.504e-06 | 0.0007317 | 0.002426 | 1.096e-06 | 6.969e-16 | 0.08598 |
| loaded-joints-4 | 75,024 | 251.20 | 2283.4 | 0 | 1.133× | 5.504e-06 | 0.0007317 | 0.002426 | 1.096e-06 | 6.969e-16 | 0.08598 |
| loaded-joint-4 | 75,024 | 274.88 | 2414.8 | 0 | 1.035× | 6.056e-06 | 0.0007124 | 0.002807 | 1.09e-06 | 6.969e-16 | 0.08597 |
| loaded-repeat-4 | 75,024 | 224.24 | 2307.2 | 0 | 1.269× | 6.056e-06 | 0.0007124 | 0.002807 | 1.09e-06 | 6.969e-16 | 0.08597 |
| pec-rows-6 | 93,732 | 815.98 | 5140.5 | 0 | 1.000× | 8.056e-06 | 0 | 0 | 0 | 2.274e-15 | 0.2753 |
| pec-joints-6 | 93,732 | 860.65 | 5133.9 | 0 | 0.948× | 8.391e-06 | 0.0001342 | 0.00086 | 1.599e-07 | 2.274e-15 | 0.2753 |
| pec-rowss-6 | 93,732 | 815.24 | 5065.6 | 0 | 1.001× | 8.391e-06 | 0.0001342 | 0.00086 | 1.599e-07 | 2.274e-15 | 0.2753 |
| pec-joint-6 | 93,732 | 863.75 | 5074.5 | 0 | 0.945× | 8.056e-06 | 0 | 0 | 0 | 2.274e-15 | 0.2753 |
| loaded-rows-6 | 187,464 | 2041.79 | 3312.8 | 3.996 | 1.000× | 6.45e-06 | 0 | 0 | 0 | 1.336e-15 | 0.08774 |
| loaded-joints-6 | 187,464 | 2024.88 | 3308.0 | 3.998 | 1.008× | 6.664e-06 | 0.0003893 | 0.004804 | 6.607e-07 | 1.336e-15 | 0.08774 |
| loaded-rowss-6 | 187,464 | 1673.20 | 3339.3 | 3.998 | 1.220× | 6.691e-06 | 0.0003846 | 0.005046 | 6.648e-07 | 1.336e-15 | 0.08774 |
| loaded-joint-6 | 187,464 | 1651.10 | 3315.1 | 3.996 | 1.237× | 6.45e-06 | 1.296e-05 | 0.0003064 | 3.29e-08 | 1.336e-15 | 0.08774 |

## Where time went

Expansion includes the short-coordinate work and replaces some ordinary compression. Timers can overlap. Operator MB records the assembled strips. Factor MB sums factor sizes over sectors. Neither column is peak RSS.

| Run | Integrate s | Reduce s | Compress s | Expand s | Interpolate s | Merge s | Factor s | Solve s | Max rank | Operator MB | Factor MB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded-rows-4 | 45.64 | 20.54 | 50.61 | 0.87 | 17.79 | 0.00 | 113.45 | 19.91 | 1152 | 1092.57 | 1183.75 |
| loaded-rowss-4 | 52.17 | 22.48 | 39.53 | 6.27 | 17.98 | 0.00 | 70.35 | 16.94 | 1152 | 1093.99 | 1183.58 |
| loaded-joints-4 | 49.87 | 19.24 | 47.06 | 2.34 | 15.19 | 0.00 | 84.93 | 11.41 | 1152 | 1093.99 | 1183.58 |
| loaded-joint-4 | 57.22 | 43.11 | 49.92 | 1.32 | 20.68 | 0.00 | 76.55 | 10.49 | 1152 | 1092.57 | 1183.75 |
| loaded-repeat-4 | 44.13 | 15.87 | 46.50 | 0.50 | 13.96 | 0.00 | 75.34 | 14.12 | 1152 | 1092.57 | 1183.75 |
| pec-rows-6 | 191.63 | 107.32 | 199.06 | 4.14 | 42.17 | 0.00 | 227.37 | 18.25 | 1213 | 2763.95 | 2554.16 |
| pec-joints-6 | 186.12 | 99.23 | 171.83 | 14.36 | 43.98 | 0.00 | 285.16 | 26.56 | 1213 | 2784.18 | 2555.05 |
| pec-rowss-6 | 179.67 | 65.80 | 174.44 | 25.78 | 42.42 | 0.00 | 249.82 | 35.56 | 1213 | 2784.18 | 2555.05 |
| pec-joint-6 | 204.80 | 100.43 | 178.57 | 3.93 | 45.72 | 0.00 | 252.07 | 38.08 | 1213 | 2763.95 | 2554.16 |
| loaded-rows-6 | 284.85 | 114.02 | 401.64 | 36.71 | 113.29 | 209.40 | 669.58 | 127.29 | 2112 | 3325.74 | 5271.83 |
| loaded-joints-6 | 299.16 | 113.30 | 221.69 | 85.03 | 106.56 | 172.70 | 776.04 | 139.49 | 2112 | 3327.78 | 5274.83 |
| loaded-rowss-6 | 258.70 | 102.95 | 289.94 | 118.52 | 115.71 | 184.85 | 439.37 | 89.32 | 2112 | 3327.78 | 5274.83 |
| loaded-joint-6 | 206.08 | 84.20 | 208.36 | 20.77 | 68.84 | 116.07 | 740.30 | 142.54 | 2112 | 3325.74 | 5271.83 |

## Checks of the short coordinates

For accepted rectangles sum the uncompressed input, the shortened input and the final Q and V. Trials exclude shapes that fail the geometry or precision cutoffs. Skip means the workspace check prevented the trial. Reject means a failed numerical check or rank limit. Either outcome uses direct expansion. Estimate and lift are the largest accepted relative error estimate and random projection of the reconstructed far part, respectively.

| Run | Trials | Accepted | Skip | Reject | Search s | Input MB | Short MB | Stored MB | Estimate | Lift |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| loaded-rows-4 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0 |
| loaded-rowss-4 | 5 | 5 | 0 | 0 | 6.27 | 174.73 | 49.78 | 72.28 | 1.208e-05 | 2.023e-06 |
| loaded-joints-4 | 5 | 5 | 0 | 0 | 2.34 | 174.73 | 49.78 | 72.28 | 1.208e-05 | 2.023e-06 |
| loaded-joint-4 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0 |
| loaded-repeat-4 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0 |
| pec-rows-6 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0 |
| pec-joints-6 | 20 | 20 | 0 | 0 | 14.36 | 546.05 | 147.97 | 228.83 | 4.189e-06 | 1.857e-06 |
| pec-rowss-6 | 20 | 20 | 0 | 0 | 25.77 | 546.05 | 147.97 | 228.83 | 4.189e-06 | 1.857e-06 |
| pec-joint-6 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0 |
| loaded-rows-6 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0 |
| loaded-joints-6 | 55 | 50 | 0 | 5 | 81.91 | 3292.92 | 1301.96 | 1035.02 | 1.252e-05 | 8.35e-06 |
| loaded-rowss-6 | 55 | 50 | 0 | 5 | 114.67 | 3292.92 | 1301.96 | 1035.02 | 1.252e-05 | 8.35e-06 |
| loaded-joint-6 | 0 | 0 | 0 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0 | 0 |

## Differences from rows

Give the azimuth in degrees and channel of the worst in-band change. At 6 GHz this repeats the same reference. The last column uses all four channels.

| Run | Band | Worst dB | At | Weak dB | ΔF / peak | Maximum ΔF m |
|:---|---:|---:|:---|---:|---:|---:|
| loaded-rows-4 | 454 | 0 | 0 VV | 0 | 0 | 0 |
| loaded-rowss-4 | 454 | 0.0001753 | 46 HH | 0.001805 | 2.837e-07 | 3.604e-07 |
| loaded-joints-4 | 454 | 0.0001753 | 46 HH | 0.001805 | 2.837e-07 | 3.604e-07 |
| loaded-joint-4 | 454 | 0 | 0 VV | 0 | 0 | 0 |
| loaded-repeat-4 | 454 | 0 | 0 VV | 0 | 0 | 0 |
| pec-rows-6 | 394 | 0 | 0 VV | 0 | 0 | 0 |
| pec-joints-6 | 394 | 0.0001342 | 89 VV | 0.00086 | 1.599e-07 | 5.815e-07 |
| pec-rowss-6 | 394 | 0.0001342 | 89 VV | 0.00086 | 1.599e-07 | 5.815e-07 |
| pec-joint-6 | 394 | 0 | 0 VV | 0 | 0 | 0 |
| loaded-rows-6 | 294 | 0 | 0 VV | 0 | 0 | 0 |
| loaded-joints-6 | 294 | 0.0003893 | 41 VV | 0.004804 | 6.607e-07 | 1.293e-06 |
| loaded-rowss-6 | 294 | 0.0003846 | 41 VV | 0.005046 | 6.648e-07 | 1.301e-06 |
| loaded-joint-6 | 294 | 1.296e-05 | 42 VV | 0.0003064 | 3.29e-08 | 6.439e-08 |

## Solver alerts

* loaded-rows-4 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-rows-4 — Geometry sensitivity at 12 samples near larger returns. Check VV at az 1, el 0 degrees and inspect fullwave.review --motion
* loaded-rowss-4 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-rowss-4 — Geometry sensitivity at 12 samples near larger returns. Check VV at az 1, el 0 degrees and inspect fullwave.review --motion
* loaded-joints-4 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-joints-4 — Geometry sensitivity at 12 samples near larger returns. Check VV at az 1, el 0 degrees and inspect fullwave.review --motion
* loaded-joint-4 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-joint-4 — Geometry sensitivity at 12 samples near larger returns. Check VV at az 1, el 0 degrees and inspect fullwave.review --motion
* loaded-repeat-4 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-repeat-4 — Geometry sensitivity at 12 samples near larger returns. Check VV at az 1, el 0 degrees and inspect fullwave.review --motion
* pec-rows-6 — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* pec-rows-6 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-rows-6 — Exterior fields fail to cancel inside the body (maximum 0.275 times the incident field). Check mesh resolution, resonances and material interfaces
* pec-rows-6 — Geometry sensitivity at 92 samples near larger returns. Check HH at az 3, el 0 degrees and inspect fullwave.review --motion
* pec-joints-6 — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* pec-joints-6 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-joints-6 — Exterior fields fail to cancel inside the body (maximum 0.275 times the incident field). Check mesh resolution, resonances and material interfaces
* pec-joints-6 — Geometry sensitivity at 92 samples near larger returns. Check HH at az 3, el 0 degrees and inspect fullwave.review --motion
* pec-rowss-6 — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* pec-rowss-6 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-rowss-6 — Exterior fields fail to cancel inside the body (maximum 0.275 times the incident field). Check mesh resolution, resonances and material interfaces
* pec-rowss-6 — Geometry sensitivity at 92 samples near larger returns. Check HH at az 3, el 0 degrees and inspect fullwave.review --motion
* pec-joint-6 — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* pec-joint-6 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-joint-6 — Exterior fields fail to cancel inside the body (maximum 0.275 times the incident field). Check mesh resolution, resonances and material interfaces
* pec-joint-6 — Geometry sensitivity at 92 samples near larger returns. Check HH at az 3, el 0 degrees and inspect fullwave.review --motion
* loaded-rows-6 — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* loaded-rows-6 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-rows-6 — Geometry sensitivity at 84 samples near larger returns. Check HH at az 1, el 0 degrees and inspect fullwave.review --motion
* loaded-joints-6 — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* loaded-joints-6 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-joints-6 — Geometry sensitivity at 84 samples near larger returns. Check HH at az 1, el 0 degrees and inspect fullwave.review --motion
* loaded-rowss-6 — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* loaded-rowss-6 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-rowss-6 — Geometry sensitivity at 84 samples near larger returns. Check HH at az 1, el 0 degrees and inspect fullwave.review --motion
* loaded-joint-6 — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* loaded-joint-6 — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* loaded-joint-6 — Geometry sensitivity at 84 samples near larger returns. Check HH at az 1, el 0 degrees and inspect fullwave.review --motion

## Repeat in tools/FULL_WAVE

Run in order. Omit `--collect` to rescore from the committed field tables.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -c "import numpy as np; from checks.large_pec import load; np.save('scratch/inverse-disk-rocket-4.npy',load('disk-4','inverse_fields.csv'))"
(
  python -m checks.coordinate_trial rows --old rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-rows-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.coordinate_trial rows --old --short rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-rowss-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.coordinate_trial joint --old --short rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-joints-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.coordinate_trial joint --old rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-joint-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.coordinate_trial rows --old rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-repeat-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
) >results/coord_four.jsonl
(
  python -m checks.coordinate_trial rows --old rocket 6 --options '{"quality":"survey","algorithm":"axial","threads":4,"leaf_size":1280,"rank_tolerance":1e-05}' --model '{}' --save scratch/coords-pec-rows-rocket-6.npy || exit
  python -m checks.coordinate_trial joint --old --short rocket 6 --options '{"quality":"survey","algorithm":"axial","threads":4,"leaf_size":1280,"rank_tolerance":1e-05}' --model '{}' --save scratch/coords-pec-joints-rocket-6.npy --compare scratch/coords-pec-rows-rocket-6.npy || exit
  python -m checks.coordinate_trial rows --old --short rocket 6 --options '{"quality":"survey","algorithm":"axial","threads":4,"leaf_size":1280,"rank_tolerance":1e-05}' --model '{}' --save scratch/coords-pec-rowss-rocket-6.npy --compare scratch/coords-pec-rows-rocket-6.npy || exit
  python -m checks.coordinate_trial joint --old rocket 6 --options '{"quality":"survey","algorithm":"axial","threads":4,"leaf_size":1280,"rank_tolerance":1e-05}' --model '{}' --save scratch/coords-pec-joint-rocket-6.npy --compare scratch/coords-pec-rows-rocket-6.npy || exit
) >results/coord_pec.jsonl
(
  python -m checks.coordinate_trial rows --old rocket 6 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-rows-rocket-6.npy || exit
  python -m checks.coordinate_trial joint --old --short rocket 6 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-joints-rocket-6.npy --compare scratch/coords-loaded-rows-rocket-6.npy || exit
  python -m checks.coordinate_trial rows --old --short rocket 6 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-rowss-rocket-6.npy --compare scratch/coords-loaded-rows-rocket-6.npy || exit
  python -m checks.coordinate_trial joint --old rocket 6 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/coords-loaded-joint-rocket-6.npy --compare scratch/coords-loaded-rows-rocket-6.npy || exit
) >results/coord_skin.jsonl
python -m checks.coordinate_report --collect results/coord_four.jsonl results/coord_pec.jsonl results/coord_skin.jsonl
~~~
