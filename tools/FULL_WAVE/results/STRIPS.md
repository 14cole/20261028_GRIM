# Cost of compressing individual strips

Linux on AMD EPYC 9V74 80-Core Processor with four active cores, four BLAS and native workers. The 100 inch finned target at 4 GHz and 360 equatorial azimuths. PEC has a combined-field boundary on the current survey mesh. The 100 + 15j Ω skin uses the historical survey mesh, both currents and a 0.03 inverse with full current correction. Compare complex amplitudes to [the same mesh PEC solution](CURRENT.md) or [the same mesh impedance solution by dense LU](INVERSE.md). These differences do not measure physical error. Score VV and HH separately at every angle using their joint peak and a −40 dB floor, with ΔF divided by peak. The first two profiling runs retained the input matrices and the measured co-polarized error summaries. Their option parser consumed the field filename as a directory for the panels. They have no saved cross-polarized values. The repeat commands give that directory explicitly and the parser now requires whole option names.

Fresh process per sweep. End-to-end wall time includes the extra copies to archive the matrix inputs in the first run of each type. Peak RSS covers the whole process. Use the wall time of rank selection itself to study the cost of each branch.

| Job | Solver | Currents | Wall s | MiB | Search s | Factor s | Worst dB | Weak dB | ΔF | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| strips-pec | current | 37,488 | 138.31 | 1425.6 | 33.02 | 23.46 | 0 | 0 | 0 | – |
| strips-skin | current | 75,024 | 258.01 | 2410.2 | 60.76 | 31.68 | 0.00043183 | 0.0020001 | 7.045e-07 | – |

## Where the time went

Exact denotes a materialized rectangle, including any expanded interpolant. Folded denotes a smaller matrix after factoring out a common orthonormal basis. A failed search reached its work limit. A skipped one never attempted a search. Failed or skipped folded searches leave storage decisions to a later stage. Stored counts only arrays returned directly from each function. Hence a folded row without a result has zero stored bytes and its possible expanded retry is counted separately. MB are decimal. Wall and CPU measure only the range searches, excluding copying for the experiment, lifting, disk operations and independent field scoring. Bound is the largest relative residual estimate on a returned factor.

| Job | Type | Outcome | Count | Full MB | Searched MB | Stored MB | Wall s | CPU s | Bound |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| strips-pec | exact | kept | 62 | 493.88 | 493.88 | 187.78 | 19.204 | 58.206 | 4.313e-06 |
| strips-pec | exact | failed | 18 | 123.07 | 123.07 | 123.07 | 9.193 | 28.605 | 0 |
| strips-pec | folded | kept | 40 | 613.34 | 143.65 | 38.60 | 4.621 | 14.368 | 3.923e-06 |
| strips-skin | exact | kept | 75 | 855.98 | 855.98 | 395.70 | 43.778 | 131.709 | 1.295e-05 |
| strips-skin | exact | failed | 25 | 204.23 | 204.23 | 204.23 | 8.204 | 26.303 | 0 |
| strips-skin | folded | kept | 60 | 1578.12 | 518.51 | 140.71 | 8.775 | 27.498 | 1.161e-05 |

## Alternatives on the same input matrices

For each source and each branch, take up to four of the most expensive searches by CPU, allowing at most two per integer aspect ratio and outcome. Replay in forward and reverse method order in one process. A trial that declines or misses the tolerance falls back to the ordinary algorithm. Wall and CPU times include the fallback. They exclude the independent double-precision check of every stored product. Report sums of per-panel medians and maximum RSS through each measured call, including previous comparisons in this process. MB counts both factors before any final multiplication by the physical basis. The score is the largest full relative Frobenius error over both orders. A dense return counts its full size, zero error and zero retained rank. Orthogonality is ‖QᴴQ − I‖F divided by the square root of the rank.

* current uses successive signed sketches of the full residual. id tries the protected row interpolation used in recompressing stacks.
* gram computes the left singular space from the smaller full Gram matrix in double precision. sample uses the Gram matrix of a signed sketch. wide allows more columns in the sketch.
* hash uses the ordinary range finder on the sketch. finish allows additional range iterations on the full residual of sample. All these methods test the entire rectangle before accepting a result.

| Job | Stage | Method | Attempts | Accepted | Extended | Wall s | CPU s | MiB | Rank sum | MB | Relative | Orthogonality |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| strips-pec | exact | current | 8 | – | 0 | 10.5027 | 26.1878 | 171.6 | 311 | 50.91 | 3.965e-06 | 0.4157 |
| strips-pec | exact | id | 8 | 0 | 0 | 4.1703 | 13.3557 | 171.6 | 311 | 50.91 | 3.965e-06 | 0.4157 |
| strips-pec | exact | gram | 8 | 8 | 0 | 17.8610 | 56.7764 | 171.6 | 1360 | 36.56 | 4.029e-06 | 3.141e-08 |
| strips-pec | exact | sample | 8 | 4 | 0 | 12.5224 | 39.5656 | 171.6 | 226 | 49.38 | 2.999e-06 | 2.968e-08 |
| strips-pec | exact | hash | 8 | 4 | 0 | 4.6404 | 14.9309 | 171.6 | 276 | 50.26 | 2.313e-06 | 4.659e-07 |
| strips-pec | exact | finish | 8 | 4 | 0 | 15.0206 | 47.4241 | 171.6 | 226 | 49.38 | 2.999e-06 | 2.968e-08 |
| strips-pec | exact | wide | 8 | 8 | 0 | 19.8629 | 62.5855 | 171.6 | 1392 | 37.39 | 3.912e-06 | 3.162e-08 |
| strips-pec | folded | current | 8 | – | 0 | 1.2065 | 4.0651 | 171.6 | 253 | 9.31 | 3.091e-06 | 0.07651 |
| strips-pec | folded | id | 8 | 8 | 0 | 1.9865 | 6.5336 | 171.6 | 246 | 9.05 | 2.627e-06 | 2.099e-07 |
| strips-pec | folded | gram | 8 | 8 | 0 | 3.0173 | 9.8052 | 171.6 | 211 | 7.74 | 3.437e-06 | 1.901e-08 |
| strips-pec | folded | sample | 8 | 0 | 0 | 2.6274 | 7.9744 | 171.6 | 253 | 9.31 | 3.091e-06 | 0.07651 |
| strips-pec | folded | hash | 8 | 8 | 0 | 1.2294 | 3.7904 | 171.6 | 294 | 10.64 | 2.957e-06 | 2.709e-07 |
| strips-pec | folded | finish | 8 | 8 | 8 | 1.3340 | 4.5055 | 171.6 | 229 | 8.42 | 3.168e-06 | 0.02586 |
| strips-pec | folded | wide | 8 | 8 | 0 | 1.2606 | 4.3907 | 171.6 | 217 | 7.96 | 3.176e-06 | 1.905e-08 |
| strips-skin | exact | current | 8 | – | 0 | 7.9558 | 24.5592 | 221.3 | 1154 | 85.45 | 1.197e-05 | 0.02407 |
| strips-skin | exact | id | 8 | 0 | 0 | 6.6043 | 20.8503 | 221.3 | 1154 | 85.45 | 1.197e-05 | 0.02407 |
| strips-skin | exact | gram | 8 | 6 | 0 | 31.2227 | 99.2029 | 221.3 | 954 | 78.12 | 1.224e-05 | 2.999e-08 |
| strips-skin | exact | sample | 8 | 4 | 0 | 19.5119 | 61.5134 | 221.3 | 1080 | 83.77 | 1.219e-05 | 0.02099 |
| strips-skin | exact | hash | 8 | 6 | 0 | 6.1540 | 19.6719 | 221.3 | 1141 | 84.53 | 1.301e-05 | 3.235e-07 |
| strips-skin | exact | finish | 8 | 6 | 2 | 11.1912 | 35.4413 | 221.3 | 1028 | 81.31 | 1.219e-05 | 0.01239 |
| strips-skin | exact | wide | 8 | 6 | 0 | 23.6330 | 75.1108 | 221.3 | 993 | 79.47 | 1.077e-05 | 3.078e-08 |
| strips-skin | folded | current | 8 | – | 0 | 0.7586 | 2.5419 | 221.3 | 332 | 20.07 | 1.161e-05 | 0.02261 |
| strips-skin | folded | id | 8 | 8 | 0 | 1.9517 | 6.3807 | 221.3 | 329 | 19.91 | 7.929e-06 | 2.227e-07 |
| strips-skin | folded | gram | 8 | 8 | 0 | 2.5114 | 8.2228 | 221.3 | 272 | 16.51 | 1.063e-05 | 1.895e-08 |
| strips-skin | folded | sample | 8 | 0 | 0 | 2.7803 | 8.9374 | 221.3 | 332 | 20.07 | 1.161e-05 | 0.02261 |
| strips-skin | folded | hash | 8 | 8 | 0 | 1.0621 | 3.5578 | 221.3 | 362 | 21.74 | 1.066e-05 | 2.843e-07 |
| strips-skin | folded | finish | 8 | 8 | 8 | 2.1211 | 6.8302 | 221.3 | 304 | 18.46 | 1.02e-05 | 0.01059 |
| strips-skin | folded | wide | 8 | 8 | 0 | 2.5102 | 8.1414 | 221.3 | 281 | 17.02 | 1.033e-05 | 1.901e-08 |

## Repeat in tools/FULL_WAVE

The final command without `--collect` uses committed data.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -c "import numpy as np; from checks.large_pec import load; np.save('scratch/current-coarse-rocket-4.npy',load('coarse-4','current_fields.csv')); np.save('scratch/inverse-disk-rocket-4.npy',load('disk-4','inverse_fields.csv'))"
(
  python -m checks.strip_profile --save-panels scratch/strips-pec-rocket-4.npy --compressor current rocket 4 --options '{"quality":"survey","algorithm":"axial","threads":4,"leaf_size":1280,"rank_tolerance":1e-05}' --model '{}' --compare scratch/current-coarse-rocket-4.npy || exit
  python -m checks.strip_profile --old --save-panels scratch/strips-skin-rocket-4.npy --compressor current rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"factor_tolerance":0.03}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --compare scratch/inverse-disk-rocket-4.npy || exit
) >results/strip_profile.jsonl
python -m checks.strip_replay results/strip_profile.jsonl --count 4 --cycles 2 >results/strip_replay.jsonl
python -m checks.strip_report --collect
~~~
