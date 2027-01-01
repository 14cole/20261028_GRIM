# A coarse inverse with current correction

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS threads. A fresh process for every row. MiB reports peak resident memory. Factor MB and scratch GB are decimal. The host also ran low-priority checks, including a one-thread tetrahedral test during part of the packed and stress runs. Treat small time differences cautiously. Errors refer to identical meshes and frequency, with a joint reference peak and a −40 dB floor. The weak column is the maximum below this floor. These tests isolate linear algebra. They do not measure physical error.

## Frozen sector

Replay the 18,756-current 4 GHz sector with 128 columns from [TREES](TREES.md). The control factors the original strips, using symmetric diagonal blocks when stable. A trial shortens only a private copy of each strip for the inverse. Choose the retained width by trailing row energy as in [STATIONARY](STATIONARY.md). Check b − Ax using the full original strips after every substitution. Solve for a correction if needed. Independently reload the unshortened operator for a double-precision check of every row. The projection uses a separate sketch of the directly integrated sample rows. Compare the [individual complex reactions](defect_reactions.csv) with the fresh control. These are contributions from one sector. Time covers preparation, factor and substitution including the refinement and projection, ending before the independent reload. Peak is measured through substitution.

| Trial | Width kept | Corrections | Factor s | Solve s | Total s | MiB | Factor MB | Projection | Reload | Worst dB | Weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| control | All | 0 | 13.082 | 0.908 | 13.990 | 933.4 | 584.6 | 1.651e-06 | 1.115e-06 | 0 | 0 |
| checked-0.002 | 2,806/7,155 | 1 | 7.785 | 3.116 | 10.901 | 1237.6 | 317.6 | 1.265e-06 | 4.154e-07 | 1.086e-05 | 0.0008373 |
| checked-0.03 | 1,551/7,155 | 2 | 3.326 | 3.568 | 6.893 | 1163.9 | 236.9 | 1.536e-06 | 1.113e-06 | 2.407e-05 | 0.0008016 |
| checked-0.001 | 3,294/7,155 | 1 | 5.868 | 2.726 | 8.593 | 1282.6 | 353.1 | 1.208e-06 | 3.013e-07 | 1.125e-05 | 0.0009569 |
| checked-0.01 | 2,009/7,155 | 2 | 3.847 | 3.949 | 7.796 | 1181.8 | 263.0 | 1.192e-06 | 2.934e-07 | 1.386e-05 | 0.0007769 |

## Complete monostatic sweeps

Use the 100 inch rocket with 100 + 15j Ω wall impedance and 360 equatorial azimuths from [INVERSE](INVERSE.md). Keep the original edge order, survey settings, 2,048 leaf limit and local assembly tolerance 3e−5. The two inverse thresholds are low (0.002) and high (0.03). Packed and stress use temporary 24-bit component storage and cached illuminations. Stress limits overall memory to 3.5 GB. The control for each comparison uses the same resources and keeps all widths. The experimental driver allows the original preflight and checks the additional memory at run time. Times include remeshing and all diagnostics. Scratch reports peak space used by the operator and displaced factors, excluding the wave cache. Speed is the control time divided by the run time.

| Sweep | Currents | Factor s | Solve s | Wall s | MiB | Scratch GB | Speed | ΔF / peak | Worst dB | Weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| correct-low-3 | 49,536 | 8.41 | 6.16 | 43.02 | 1504.9 | 0.000 | 1.136× | 7.689e-07 | 0.0004075 | 0.0012996 |
| control-low-3 | 49,536 | 10.34 | 2.16 | 48.85 | 1391.2 | 0.000 | 1.000× | 0 | 0 | 0 |
| correct-high-3 | 49,536 | 2.98 | 4.67 | 38.95 | 1478.6 | 0.000 | 1.254× | 7.35e-07 | 0.00039576 | 0.001875 |
| correct-high-4 | 75,024 | 5.32 | 9.09 | 71.34 | 2315.6 | 0.000 | 1.184× | 7.155e-07 | 0.00029651 | 0.0021793 |
| correct-low-4 | 75,024 | 10.30 | 11.67 | 81.00 | 2383.7 | 0.000 | 1.043× | 5.983e-07 | 0.00027903 | 0.0038931 |
| control-low-4 | 75,024 | 18.71 | 2.45 | 84.47 | 2302.9 | 0.000 | 1.000× | 0 | 0 | 0 |
| correct-packed-4 | 75,024 | 9.39 | 15.84 | 95.96 | 1204.9 | 1.144 | 1.065× | 4.634e-07 | 0.00017614 | 0.0012879 |
| control-packed-4 | 75,024 | 19.61 | 4.25 | 102.15 | 1301.3 | 1.055 | 1.000× | 0 | 0 | 0 |
| correct-packedhi-4 | 75,024 | 10.18 | 28.22 | 125.76 | 1154.2 | 1.144 | 0.812× | 7.138e-07 | 0.00039384 | 0.0024973 |
| correct-stress-4 | 75,024 | 9.00 | 15.04 | 109.23 | 1208.7 | 1.144 | 0.836× | 4.634e-07 | 0.00017614 | 0.0012879 |
| control-stress-4 | 75,024 | 24.23 | 6.23 | 91.27 | 1288.1 | 1.055 | 1.000× | 0 | 0 | 0 |

## Error relative to double-precision dense LU

Compare the [complete fields](defect_fields.csv) with the [direct controls](inverse_fields.csv) at each frequency. Score VV and HH individually and give maximum symmetry-plane cross leakage in meters. All rows means the largest relative two-norm defect on the full assembled strip tree, including compressed interactions, at the final iteration for each column. This product is in single precision. Its tolerance is the larger of 2e−6 and 8% of the assembly tolerance. The separate projection can detect errors in compression.

| Sweep | Projection | All rows | ΔF / peak | Worst dB | Look | Weak dB | >3 | Weak >3 | Cross m |
|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|
| correct-low-3 | 3.952e-06 | 4.839e-07 | 7.926e-07 | 0.00043293 | 213° HH | 0.0042007 | 0 | 0 | 4.49e-16 |
| control-low-3 | 4.62e-06 | – | 1.103e-06 | 0.00061094 | 29° VV | 0.0041372 | 0 | 0 | 4.49e-16 |
| correct-high-3 | 4.06e-06 | 1.46e-06 | 8.767e-07 | 0.00047759 | 213° HH | 0.0045204 | 0 | 0 | 4.49e-16 |
| correct-high-4 | 4.866e-06 | 1.731e-06 | 7.045e-07 | 0.00043183 | 35° VV | 0.0020001 | 0 | 0 | 6.97e-16 |
| correct-low-4 | 4.767e-06 | 5.5e-07 | 7.727e-07 | 0.00050852 | 31° VV | 0.0019371 | 0 | 0 | 6.97e-16 |
| control-low-4 | 6.056e-06 | – | 1.09e-06 | 0.00071237 | 31° VV | 0.0028075 | 0 | 0 | 6.97e-16 |
| correct-packed-4 | 5.407e-06 | 5.615e-07 | 9.759e-07 | 0.00056275 | 31° VV | 0.0033546 | 0 | 0 | 6.97e-16 |
| control-packed-4 | 6.039e-06 | – | 1.18e-06 | 0.00073889 | 31° VV | 0.0026628 | 0 | 0 | 6.97e-16 |
| correct-packedhi-4 | 5.744e-06 | 2.046e-06 | 9.517e-07 | 0.00055407 | 31° VV | 0.00516 | 0 | 0 | 6.97e-16 |
| correct-stress-4 | 5.407e-06 | 5.615e-07 | 9.759e-07 | 0.00056275 | 31° VV | 0.0033546 | 0 | 0 | 6.97e-16 |
| control-stress-4 | 6.039e-06 | – | 1.18e-06 | 0.00073889 | 31° VV | 0.0026628 | 0 | 0 | 6.97e-16 |

## Refinement work

Count the columns that reach substitution across every sector. Maximum and mean corrections exclude the initial substitution. Times for private strip setup, inverse applications and operator products are included in the totals above.

| Sweep | Width kept | Columns | First defect | Max | Mean | Setup s | Inverse s | Products s |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| correct-low-3 | 4,975/9,482 | 497 | 0.0004298 | 1 | 1.000 | 0.098 | 2.721 | 3.321 |
| correct-high-3 | 2,948/9,482 | 497 | 0.0076436 | 3 | 2.334 | 0.074 | 2.009 | 2.578 |
| correct-high-4 | 5,958/20,930 | 615 | 0.0082815 | 2 | 2.000 | 0.158 | 3.314 | 5.606 |
| correct-low-4 | 10,522/20,930 | 615 | 0.00049588 | 1 | 1.000 | 0.162 | 4.916 | 6.568 |
| correct-packed-4 | 10,727/19,404 | 904 | 0.00062322 | 1 | 1.000 | 0.326 | 5.684 | 9.892 |
| correct-packedhi-4 | 6,791/19,404 | 904 | 0.0087277 | 2 | 2.000 | 0.554 | 10.192 | 17.703 |
| correct-stress-4 | 10,727/19,404 | 904 | 0.00062322 | 1 | 1.000 | 0.325 | 5.216 | 9.555 |

## Decision

On the in-memory sweeps the looser inverse reduced total time at both frequencies. It took additional products, increased peak memory and lost time with a packed operator on disk. Shortening the factors alone cannot predict the cost of solving many directions. Keep the full factor as the default. Test grouping the projected plane waves before deciding whether to expose this option. Do not increase the original assembly tolerance on the strength of this test.

## Warnings and refusals

* correct-low-3. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* control-low-3. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* correct-high-3. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* correct-high-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* correct-low-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* control-low-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* correct-packed-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* control-packed-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* correct-packedhi-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* correct-stress-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* control-stress-4. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh

## Repeat

Generate the sector and control currents from [TREES](TREES.md) and the two dense controls from [INVERSE](INVERSE.md). To rescore the committed fields, use only the last command.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.tree_replay scratch/tree4.npz ldl --label control || exit
  python -m checks.defect_trial 0.002 --sector scratch/tree4.npz --tag checked-0.002 || exit
  python -m checks.defect_trial 0.03 --sector scratch/tree4.npz --tag checked-0.03 || exit
  python -m checks.defect_trial 0.001 --sector scratch/tree4.npz --tag checked-0.001 || exit
  python -m checks.defect_trial 0.01 --sector scratch/tree4.npz --tag checked-0.01 || exit
) >results/defect_trees.jsonl
(
  python -m checks.defect_trial 0.002 --old rocket 3 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/correct-low-rocket-3.npy --compare scratch/loaded-dense-rocket-3.npy || exit
  python -m checks.legacy_measure rocket 3 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/control-low-rocket-3.npy --compare scratch/loaded-dense-rocket-3.npy || exit
  python -m checks.defect_trial 0.03 --old rocket 3 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/correct-high-rocket-3.npy --compare scratch/loaded-dense-rocket-3.npy || exit
  python -m checks.defect_trial 0.03 --old rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/correct-high-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.defect_trial 0.002 --old rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/correct-low-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/control-low-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.defect_trial 0.002 --old rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/correct-packed-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/control-packed-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.defect_trial 0.03 --old rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/correct-packedhi-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.defect_trial 0.002 --old rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true,"memory_gb":3.5}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/correct-stress-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.legacy_measure rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true,"memory_gb":3.5}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/control-stress-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
) >results/defect_full.jsonl
python -m checks.defect_report --collect
python -m checks.defect_report
~~~
