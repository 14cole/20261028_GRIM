# Disk transfers during defect correction

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four native and BLAS workers. Use fresh processes and a 4 GHz loaded 100 inch rocket with 100 + 15j Ω surface impedance. The tests isolate the effect of caching from that of relaxing the reciprocal inverse to a tolerance of 0.03. No external physical truth is available on this target.

## Reload the assembled sector

Use the 18,756-current reciprocal sector and 128 columns from [TREES](TREES.md). Start with all original strips on disk. Factor once. Cold decodes the strips again with every correction. Keep restores individual arrays on first use. Stack additionally concatenates the right factors of adjacent strips. A full cap is sufficient for the sector. The partial cap is in decimal GB. Use the same factor threshold and RHS in every run, changing only the panel width, scratch encoding and decoded cache. RAM and GB refer to process peak RSS in MiB and decimal GB. Time excludes restoring the archive, the initial upload and the subsequent double precision audit. MiB includes the initial restore. Total MiB also includes the independent audit.

| Run | Width | Encoding | Mode | Cap GB | Decode GB | Stacked GB | Read GB | Factor s | Restore s | Products s | Solve s | Total s | MiB | Total MiB |
|---:|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 24 | packed | cold | 0 | 0.000 | 0.000 | 7.334 | 5.082 | 0.000 | 7.174 | 9.315 | 14.397 | 718.3 | 1152.4 |
| 2 | 24 | packed | keep | 3 | 0.585 | 0.000 | 0.407 | 4.485 | 1.085 | 4.031 | 7.572 | 12.057 | 1071.5 | 1124.3 |
| 3 | 24 | packed | stack | 3 | 0.585 | 0.288 | 0.407 | 4.036 | 0.638 | 3.554 | 6.460 | 10.496 | 1071.6 | 1153.0 |
| 4 | 24 | packed | stack | 3 | 0.585 | 0.288 | 0.407 | 3.210 | 0.719 | 3.382 | 6.177 | 9.387 | 1071.3 | 1153.4 |
| 5 | 24 | packed | keep | 3 | 0.585 | 0.000 | 0.407 | 3.222 | 0.816 | 3.604 | 6.602 | 9.825 | 1071.0 | 1124.1 |
| 6 | 24 | packed | cold | 0 | 0.000 | 0.000 | 7.334 | 3.598 | 0.000 | 6.287 | 8.238 | 11.835 | 718.1 | 1124.3 |
| 7 | 24 | packed | keep | 0.22 | 0.216 | 0.000 | 5.306 | 4.750 | 0.223 | 5.186 | 7.413 | 12.163 | 780.9 | 1124.5 |
| 8 | 24 | packed | stack | 0.22 | 0.220 | 0.043 | 5.258 | 3.883 | 0.142 | 4.677 | 6.808 | 10.691 | 787.1 | 1152.6 |
| 9 | 24 | plain | stack | 3 | 0.585 | 0.288 | 0.497 | 3.161 | 0.353 | 3.030 | 5.214 | 8.375 | 1072.9 | 1152.7 |
| 10 | 24 | plain | keep | 3 | 0.585 | 0.000 | 0.497 | 3.187 | 0.443 | 3.248 | 5.621 | 8.808 | 1071.2 | 1123.8 |
| 11 | 24 | plain | cold | 0 | 0.000 | 0.000 | 8.943 | 4.185 | 0.000 | 5.738 | 7.605 | 11.790 | 715.7 | 1152.6 |
| 12 | 128 | packed | cold | 0 | 0.000 | 0.000 | 1.222 | 3.951 | 0.000 | 3.275 | 4.737 | 8.689 | 718.1 | 1124.3 |
| 13 | 128 | packed | keep | 3 | 0.585 | 0.000 | 0.407 | 3.451 | 0.772 | 3.792 | 6.064 | 9.515 | 1185.8 | 1185.8 |
| 14 | 128 | packed | stack | 3 | 0.585 | 0.288 | 0.407 | 3.420 | 0.588 | 2.332 | 4.101 | 7.520 | 1188.3 | 1188.3 |
| 15 | 128 | packed | stack | 3 | 0.585 | 0.288 | 0.407 | 3.680 | 0.612 | 2.521 | 4.587 | 8.267 | 1188.7 | 1188.7 |
| 16 | 128 | packed | keep | 3 | 0.585 | 0.000 | 0.407 | 3.645 | 1.001 | 2.630 | 5.183 | 8.827 | 1186.3 | 1186.3 |
| 17 | 128 | packed | cold | 0 | 0.000 | 0.000 | 1.222 | 4.399 | 0.000 | 2.947 | 4.267 | 8.666 | 718.3 | 1124.5 |
| 18 | 128 | packed | keep | 0.22 | 0.216 | 0.000 | 0.984 | 3.395 | 0.132 | 2.847 | 4.366 | 7.761 | 865.9 | 1124.6 |
| 19 | 128 | packed | stack | 0.22 | 0.220 | 0.043 | 0.978 | 3.392 | 0.140 | 2.525 | 3.880 | 7.271 | 876.1 | 1153.4 |
| 20 | 128 | plain | stack | 3 | 0.585 | 0.288 | 0.497 | 3.971 | 0.417 | 3.070 | 5.326 | 9.297 | 1188.4 | 1188.4 |
| 21 | 128 | plain | keep | 3 | 0.585 | 0.000 | 0.497 | 3.854 | 0.417 | 3.527 | 5.558 | 9.412 | 1185.7 | 1185.7 |
| 22 | 128 | plain | cold | 0 | 0.000 | 0.000 | 1.491 | 3.814 | 0.000 | 3.182 | 4.715 | 8.529 | 714.9 | 1123.5 |

Read counts substitution only. Products times all row applications. Restore and products are included in solve. Plain still exploits reciprocal diagonal symmetry. GB decoded is the extra resident matrix data.

### Paired packed substitutions

Median time of two opposite orders with space for all matrix strips. Use the individual RSS and errors for these trials above and below.

| Width | Cold s | Keep s | Stack s | Cold / keep | Keep / stack |
|---:|---:|---:|---:|---:|---:|
| 24 | 8.776 | 7.087 | 6.318 | 1.24 | 1.12 |
| 128 | 4.502 | 5.623 | 4.344 | 0.80 | 1.29 |

### Audit against the frozen inputs

Full is the largest relative current equation residual on the original rows, after another reload of the unencoded input. Projected uses a separately integrated check. Compare every current column in relative norm and every complex sector reaction with the TREES current control. Weak means below −40 dB relative to its peak. Each reaction is one sector contribution.

| Run | Products | Full | Projected | Δ current | Worst dB | Weak dB | Δ reaction / peak |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 18 | 1.117e-06 | 1.544e-06 | 4.826e-06 | 2.65e-05 | 0.001198 | 1.046e-07 |
| 2 | 18 | 1.117e-06 | 1.544e-06 | 4.826e-06 | 2.65e-05 | 0.001198 | 1.046e-07 |
| 3 | 18 | 1.117e-06 | 1.552e-06 | 4.824e-06 | 2.578e-05 | 0.001251 | 1.045e-07 |
| 4 | 18 | 1.117e-06 | 1.552e-06 | 4.824e-06 | 2.578e-05 | 0.001251 | 1.045e-07 |
| 5 | 18 | 1.117e-06 | 1.544e-06 | 4.826e-06 | 2.65e-05 | 0.001198 | 1.046e-07 |
| 6 | 18 | 1.117e-06 | 1.544e-06 | 4.826e-06 | 2.65e-05 | 0.001198 | 1.046e-07 |
| 7 | 18 | 1.117e-06 | 1.544e-06 | 4.826e-06 | 2.65e-05 | 0.001198 | 1.046e-07 |
| 8 | 18 | 1.116e-06 | 1.539e-06 | 4.829e-06 | 2.646e-05 | 0.00121 | 1.045e-07 |
| 9 | 18 | 1.115e-06 | 1.541e-06 | 4.812e-06 | 2.71e-05 | 0.001213 | 1.075e-07 |
| 10 | 18 | 1.115e-06 | 1.559e-06 | 4.82e-06 | 2.649e-05 | 0.001206 | 1.085e-07 |
| 11 | 18 | 1.115e-06 | 1.559e-06 | 4.82e-06 | 2.649e-05 | 0.001206 | 1.085e-07 |
| 12 | 3 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 2.583e-05 | 0.001144 | 1.034e-07 |
| 13 | 3 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 2.583e-05 | 0.001144 | 1.034e-07 |
| 14 | 3 | 1.118e-06 | 1.537e-06 | 4.823e-06 | 2.629e-05 | 0.001105 | 1.037e-07 |
| 15 | 3 | 1.118e-06 | 1.537e-06 | 4.823e-06 | 2.629e-05 | 0.001105 | 1.037e-07 |
| 16 | 3 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 2.583e-05 | 0.001144 | 1.034e-07 |
| 17 | 3 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 2.583e-05 | 0.001144 | 1.034e-07 |
| 18 | 3 | 1.117e-06 | 1.555e-06 | 4.825e-06 | 2.583e-05 | 0.001144 | 1.034e-07 |
| 19 | 3 | 1.117e-06 | 1.56e-06 | 4.826e-06 | 2.584e-05 | 0.001145 | 1.037e-07 |
| 20 | 3 | 1.115e-06 | 1.533e-06 | 4.813e-06 | 2.817e-05 | 0.001188 | 1.076e-07 |
| 21 | 3 | 1.115e-06 | 1.537e-06 | 4.811e-06 | 2.87e-05 | 0.001238 | 1.066e-07 |
| 22 | 3 | 1.115e-06 | 1.537e-06 | 4.811e-06 | 2.87e-05 | 0.001238 | 1.066e-07 |

## Whole sweeps

Keep the mesh, sector sequence, magnetic currents, impedance and packed scratch settings in [SECTORS](SECTORS.md). Some warm sweeps shared short lower-priority tests of meshing, file handling and small matrix checks. Later plans in this series include the bidirectional geometry check. The comparison uses each corresponding cold run there. Full wall time includes the 3-D symmetry reduction, assembly, correction and field checks for 360 equatorial azimuths. Peak MiB is for the whole sweep. GB read includes assembly, factorization and waves. Cache GB is the largest decoded cache in any one sector. A larger cap on projected directions can change the illumination rank and number of passes through the factor.

| Setting | Mode | Wall s | Factor s | Solve s | Restore s | Products s | Reads GB | Cache GB | Peak MiB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| controlhi | cold | 138.86 | 6.99 | 51.70 | 0.00 | 32.94 | 36.95 | 0.000 | 716.4 |
| controlhi | keep | 108.75 | 6.81 | 38.07 | 1.11 | 17.97 | 3.63 | 0.516 | 1111.3 |
| controlhi | stack | 117.59 | 7.47 | 41.92 | 1.15 | 19.05 | 3.63 | 0.516 | 1112.6 |
| grouphi | cold | 115.59 | 8.23 | 24.99 | 0.00 | 14.97 | 11.43 | 0.000 | 934.9 |
| grouphi | keep | 94.28 | 7.82 | 21.11 | 1.32 | 11.42 | 3.63 | 0.516 | 1350.5 |
| grouphi | stack | 93.25 | 7.52 | 19.27 | 1.13 | 10.15 | 3.63 | 0.516 | 1350.0 |
| late | cold | 113.31 | 8.16 | 23.03 | 0.00 | 15.55 | 11.79 | 0.000 | 868.5 |
| late | keep | 89.55 | 8.46 | 21.90 | 1.78 | 12.43 | 3.49 | 0.545 | 1331.0 |
| late | stack | 91.89 | 8.41 | 24.13 | 1.52 | 14.07 | 3.49 | 0.545 | 1332.2 |
| all | cold | 91.56 | 7.15 | 15.91 | 0.00 | 10.17 | 6.13 | 0.000 | 1071.1 |
| all | keep | 80.69 | 8.40 | 11.03 | 1.57 | 5.93 | 3.49 | 0.545 | 1574.7 |
| all | stack | 79.51 | 6.71 | 10.40 | 1.12 | 6.02 | 3.49 | 0.545 | 1573.6 |

### Fields against the full dense factor

Check all VV and HH against [INVERSE](INVERSE.md). Use a common −40 dB floor. Cross gives the larger absolute VH or HV at any symmetry null in meters. All rows checks the stored strips after packing. Projected uses independent rows. [Complex values](warm_fields.csv) retain each look.

| Setting | Mode | Columns | Products | All rows | Projected | Worst dB | Weak dB | ΔF / peak | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| controlhi | cold | 1078 | 240 | 2.056e-06 | 5.756e-06 | 0.0005344 | 0.005215 | 9.54e-07 | 6.969e-16 |
| controlhi | keep | 1078 | 240 | 2.056e-06 | 5.756e-06 | 0.0005344 | 0.005215 | 9.54e-07 | 6.969e-16 |
| controlhi | stack | 1078 | 240 | 2.053e-06 | 5.748e-06 | 0.0005369 | 0.005167 | 9.489e-07 | 6.969e-16 |
| grouphi | cold | 978 | 51 | 2.045e-06 | 5.74e-06 | 0.0005482 | 0.005114 | 9.533e-07 | 6.969e-16 |
| grouphi | keep | 978 | 51 | 2.045e-06 | 5.74e-06 | 0.0005482 | 0.005114 | 9.533e-07 | 6.969e-16 |
| grouphi | stack | 978 | 51 | 2.047e-06 | 5.754e-06 | 0.000538 | 0.005155 | 9.516e-07 | 6.969e-16 |
| late | cold | 978 | 51 | 1.75e-06 | 4.876e-06 | 0.0004803 | 0.002178 | 7.062e-07 | 6.969e-16 |
| late | keep | 978 | 51 | 1.75e-06 | 4.876e-06 | 0.0004803 | 0.002178 | 7.062e-07 | 6.969e-16 |
| late | stack | 978 | 51 | 1.75e-06 | 4.864e-06 | 0.0004659 | 0.002084 | 7.004e-07 | 6.969e-16 |
| all | cold | 615 | 18 | 1.73e-06 | 4.86e-06 | 0.0004414 | 0.002029 | 7.041e-07 | 6.969e-16 |
| all | keep | 615 | 18 | 1.73e-06 | 4.86e-06 | 0.0004414 | 0.002029 | 7.041e-07 | 6.969e-16 |
| all | stack | 615 | 18 | 1.736e-06 | 4.861e-06 | 0.0004253 | 0.002123 | 7.005e-07 | 6.969e-16 |

### Warnings and refusals

* controlhi — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* keep-controlhi — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* stack-controlhi — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* grouphi — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* keep-grouphi — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* stack-grouphi — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* late — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* keep-late — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* stack-late — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* all — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* keep-all — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* stack-all — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh

## Repeat

First restore or rerun the projected trials in SECTORS. Use the tree inputs from TREES. Omit `--collect` to use archived fields.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128
python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800
(
  python -m checks.warm_trial cold --sector scratch/tree4.npz --width 24 || exit
  python -m checks.warm_trial keep --sector scratch/tree4.npz --width 24 || exit
  python -m checks.warm_trial stack --sector scratch/tree4.npz --width 24 || exit
  python -m checks.warm_trial stack --sector scratch/tree4.npz --width 24 || exit
  python -m checks.warm_trial keep --sector scratch/tree4.npz --width 24 || exit
  python -m checks.warm_trial cold --sector scratch/tree4.npz --width 24 || exit
  python -m checks.warm_trial keep --sector scratch/tree4.npz --width 24 --cache 0.22 || exit
  python -m checks.warm_trial stack --sector scratch/tree4.npz --width 24 --cache 0.22 || exit
  python -m checks.warm_trial stack --sector scratch/tree4.npz --width 24 --plain || exit
  python -m checks.warm_trial keep --sector scratch/tree4.npz --width 24 --plain || exit
  python -m checks.warm_trial cold --sector scratch/tree4.npz --width 24 --plain || exit
  python -m checks.warm_trial cold --sector scratch/tree4.npz --width 128 || exit
  python -m checks.warm_trial keep --sector scratch/tree4.npz --width 128 || exit
  python -m checks.warm_trial stack --sector scratch/tree4.npz --width 128 || exit
  python -m checks.warm_trial stack --sector scratch/tree4.npz --width 128 || exit
  python -m checks.warm_trial keep --sector scratch/tree4.npz --width 128 || exit
  python -m checks.warm_trial cold --sector scratch/tree4.npz --width 128 || exit
  python -m checks.warm_trial keep --sector scratch/tree4.npz --width 128 --cache 0.22 || exit
  python -m checks.warm_trial stack --sector scratch/tree4.npz --width 128 --cache 0.22 || exit
  python -m checks.warm_trial stack --sector scratch/tree4.npz --width 128 --plain || exit
  python -m checks.warm_trial keep --sector scratch/tree4.npz --width 128 --plain || exit
  python -m checks.warm_trial cold --sector scratch/tree4.npz --width 128 --plain || exit
) >results/warm_replay.jsonl
python -c "import numpy as np; from checks.large_pec import load; np.save('scratch/inverse-disk-rocket-4.npy',load('disk-4','inverse_fields.csv'))"
(
  python -m checks.warm_trial keep 0 --old --panels 12 --factor 0.03 rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/warm-keep-controlhi-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.warm_trial stack 72 --old --panels 12 --factor 0.03 rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/warm-stack-grouphi-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.warm_trial keep 72 --old --panels 12 --factor 0.03 --no-merge rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/warm-keep-late-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.warm_trial stack 181 --old --panels 12 --factor 0.03 --no-merge rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/warm-stack-all-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.warm_trial keep 181 --old --panels 12 --factor 0.03 --no-merge rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/warm-keep-all-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.warm_trial stack 72 --old --panels 12 --factor 0.03 --no-merge rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/warm-stack-late-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.warm_trial keep 72 --old --panels 12 --factor 0.03 rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/warm-keep-grouphi-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.warm_trial stack 0 --old --panels 12 --factor 0.03 rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/warm-stack-controlhi-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
) >results/warm_sweeps.jsonl
python -m checks.warm_report --collect
~~~
