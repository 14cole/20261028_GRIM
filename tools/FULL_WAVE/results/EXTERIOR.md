# Rotated metal shell and solid box

The [shuffle check](ORDERING.md) found weak channels where a joined metal shell and its solid rectangular envelope gave different predictions. Repeat seed 819 with the same illumination, origin and 0.83 GHz frequency. Here the exterior is a 129 mm cube. Rotation and translation apply to both bodies. No fields are realigned after solving. Nominally, a sealed PEC enclosure and its solid envelope have the same exterior scattering.

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority thread on a shared four-core quota, fresh processes, maximum resident MiB. Include mesh, assembly and solution in wall time. Compare within rows, with the same host-load caveat as the shuffle check. The setting 320 changes only the minimum. Tight uses the fine rule with a minimum of 9,200 and double precision. Dense uses the pinned external solver `852b41e3eb7cfc5d68d114abf6c00bdba8b81469` on the single box. Its setting multiplies its automatic side length. Its last field uses receive H, transmit V in the code. Compare only channels present in both runs. A dense comparison covers three, an internal one covers four.

The pass band starts at −40 dB relative to the maximum over the selected channels. Complex is the maximum absolute difference divided by this same peak. Count values strictly above 3 dB. Both finer solutions can be wrong. All comparisons and timing records are recoverable from [complex fields](exterior.jsonl) and [sample differences](exterior_samples.csv).

## Against a box at each matching mesh setting

| CAD | Setting | DOF | s | MiB | Alerts | Samples | In band | ≤1 dB | >3 | Max dB | Weak >3 | Weak max dB | Complex |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shell | 320 | 696 | 4.7931 | 75.2 | 1 | 192 | 176 | 100.000% | 0 | 0.43216 | 2 | 5.1675 | 0.00530017 |
| shell | survey | 1416 | 3.5986 | 81.1 | 0 | 192 | 176 | 100.000% | 0 | 0.1909 | 2 | 5.1372 | 0.00139238 |
| shell | standard | 4104 | 5.5984 | 111.4 | 0 | 192 | 176 | 100.000% | 0 | 0.045195 | 0 | 0.73982 | 0.00107501 |
| shell | fine | 8136 | 11.3163 | 215.3 | 0 | 192 | 176 | 100.000% | 0 | 0.070334 | 0 | 0.21948 | 0.000514496 |
| shell | tight | 14376 | 25.5810 | 419.6 | 0 | 192 | 176 | 100.000% | 0 | 0.014084 | 0 | 0.13761 | 0.000252152 |

## Against the tight box

| CAD | Setting | DOF | s | MiB | Alerts | Samples | In band | ≤1 dB | >3 | Max dB | Weak >3 | Weak max dB | Complex |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shell | 320 | 696 | 4.7931 | 75.2 | 1 | 192 | 176 | 100.000% | 0 | 0.43022 | 2 | 5.7281 | 0.0151371 |
| box | 320 | 816 | 0.3961 | 71.9 | 1 | 192 | 176 | 100.000% | 0 | 0.35821 | 0 | 0.73502 | 0.0111232 |
| shell | survey | 1416 | 3.5986 | 81.1 | 0 | 192 | 176 | 100.000% | 0 | 0.17401 | 2 | 3.0969 | 0.00689785 |
| box | survey | 1536 | 0.8997 | 79.2 | 0 | 192 | 176 | 100.000% | 0 | 0.24299 | 0 | 2.0403 | 0.00699994 |
| shell | standard | 4104 | 5.5984 | 111.4 | 0 | 192 | 176 | 100.000% | 0 | 0.051298 | 0 | 0.061154 | 0.00211555 |
| box | standard | 4224 | 3.1861 | 110.1 | 0 | 192 | 176 | 100.000% | 0 | 0.074835 | 0 | 0.80097 | 0.00274403 |
| shell | fine | 8136 | 11.3163 | 215.3 | 0 | 192 | 176 | 100.000% | 0 | 0.037848 | 0 | 0.10032 | 0.000862354 |
| box | fine | 7824 | 12.4977 | 202.7 | 0 | 192 | 176 | 100.000% | 0 | 0.03775 | 0 | 0.19272 | 0.000562297 |
| shell | tight | 14376 | 25.5810 | 419.6 | 0 | 192 | 176 | 100.000% | 0 | 0.014084 | 0 | 0.13761 | 0.000252152 |
| dense | 1 | 1368 | 2.8052 | 93.9 | – | 144 | 136 | 100.000% | 0 | 0.10481 | 0 | 0.6403 | 0.00366095 |
| dense | .5 | 3960 | 13.0286 | 216.0 | – | 144 | 136 | 100.000% | 0 | 0.015399 | 0 | 0.11956 | 0.000567326 |
| dense | .35 | 6840 | 72.3226 | 472.0 | – | 144 | 136 | 100.000% | 0 | 0.007789 | 0 | 0.010537 | 0.000425886 |

## Against the finest external solve

| CAD | Setting | DOF | s | MiB | Alerts | Samples | In band | ≤1 dB | >3 | Max dB | Weak >3 | Weak max dB | Complex |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| shell | 320 | 696 | 4.7931 | 75.2 | 1 | 144 | 136 | 100.000% | 0 | 0.43176 | 1 | 5.7387 | 0.0149226 |
| box | 320 | 816 | 0.3961 | 71.9 | 1 | 144 | 136 | 100.000% | 0 | 0.3586 | 0 | 0.73 | 0.0109705 |
| shell | survey | 1416 | 3.5986 | 81.1 | 0 | 144 | 136 | 100.000% | 0 | 0.16623 | 1 | 3.1075 | 0.00676303 |
| box | survey | 1536 | 0.8997 | 79.2 | 0 | 144 | 136 | 100.000% | 0 | 0.24382 | 0 | 2.0297 | 0.00681757 |
| shell | standard | 4104 | 5.5984 | 111.4 | 0 | 144 | 136 | 100.000% | 0 | 0.043509 | 0 | 0.071688 | 0.00202439 |
| box | standard | 4224 | 3.1861 | 110.1 | 0 | 144 | 136 | 100.000% | 0 | 0.072058 | 0 | 0.81151 | 0.00256677 |
| shell | fine | 8136 | 11.3163 | 215.3 | 0 | 144 | 136 | 100.000% | 0 | 0.03939 | 0 | 0.094494 | 0.000846456 |
| box | fine | 7824 | 12.4977 | 202.7 | 0 | 144 | 136 | 100.000% | 0 | 0.038341 | 0 | 0.20325 | 0.000733542 |
| shell | tight | 14376 | 25.5810 | 419.6 | 0 | 144 | 136 | 100.000% | 0 | 0.013794 | 0 | 0.12708 | 0.000559383 |
| box | tight | 13728 | 24.7664 | 400.7 | 0 | 144 | 136 | 100.000% | 0 | 0.007789 | 0 | 0.010537 | 0.000425802 |
| dense | 1 | 1368 | 2.8052 | 93.9 | – | 144 | 136 | 100.000% | 0 | 0.10573 | 0 | 0.62976 | 0.00340233 |
| dense | .5 | 3960 | 13.0286 | 216.0 | – | 144 | 136 | 100.000% | 0 | 0.012371 | 0 | 0.1301 | 0.00026477 |

## Follow the coarse misses

Read the field magnitudes in meters at each failed coarse sample. The dense solver provides one cross channel. A dash denotes a missing direction of polarization.

| CAD | Setting | 345°, 38°, VH | 345°, 38°, HV |
|:---|---:|---:|---:|
| shell | 320 | 7.521192e-05 | 7.521176e-05 |
| box | 320 | 4.148702e-05 | 4.148703e-05 |
| shell | survey | 5.555539e-05 | 5.555538e-05 |
| box | survey | 3.075148e-05 | 3.075152e-05 |
| shell | standard | 3.916858e-05 | 3.916856e-05 |
| box | standard | 4.265091e-05 | 4.265094e-05 |
| shell | fine | 3.877416e-05 | 3.877414e-05 |
| box | fine | 3.976637e-05 | 3.976637e-05 |
| shell | tight | 3.828242e-05 | 3.828242e-05 |
| box | tight | 3.889377e-05 | 3.889377e-05 |
| dense | 1 | – | 3.612977e-05 |
| dense | .5 | – | 3.943286e-05 |
| dense | .35 | – | 3.884662e-05 |

## Repeat in tools/FULL_WAVE

Use the comparison checkout prerequisites in [the dense baseline report](MATCHED.md). The external rows require GRIM and the named Git object.

~~~bash
(
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for q in 320 survey standard fine tight; do
 for b in shell box; do
  nice -n 19 python -m checks.exterior "$b" "$q" || exit
 done
done
for q in 1 .5 .35; do
 nice -n 19 python -m checks.exterior dense "$q" || exit
done
) >results/exterior.jsonl
python -m checks.exterior_report
~~~
