# Combining projected wave panels before substitution

Linux x64 on AMD EPYC 9V74 80-Core Processor, four native and BLAS workers on a four-core quota. Each process solves the same 75,024-current 4 GHz, 360-azimuth loaded rocket. Use the historical edge ordering and 100 + 15j ohm local skin from [INVERSE](INVERSE.md). Wall time includes the 3-D mesh, compressed assembly, factor and field checks. MiB is process peak RSS. Scratch and I/O are decimal GB of temporary storage, including the wave cache in this version. Short lower-priority solver tests shared the host during part of the late-merge trials. All runs cap one full incident wave panel at twelve independent directions. The cut has 181 independent directions after symmetry.

Compare ungrouped substitutions (cap 0) with collections of projected waves reused for both incidence and reception. This requires reciprocity and a monostatic reaction. Group sizes can be smaller than the cap to stay within the runtime memory budget. The last group can be partial. Rank selection and current reconstruction occur once per group. Retain the ordinary projected residual test. When using [a looser inverse](DEFECT.md) also correct against every row of the unshortened operator. Late delays strip merges to factor time. Every case uses packed scratch files.

| Job | Inverse tolerance | Cap | Late | Group sizes | Columns | Early s | Factor s | Solve s | Wall s | MiB | Peak GB | Read GB | Write GB |
|:---|---:|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| control | full | 0 | no | – | 1078 | 3.68 | 17.49 | 14.07 | 104.77 | 866.0 | 1.055 | 2.821 | 1.432 |
| same | full | 72 | no | 72 | 978 | 4.43 | 20.24 | 5.25 | 106.56 | 1062.7 | 1.055 | 2.821 | 1.432 |
| controlhi | 0.03 | 0 | no | – | 1078 | 3.97 | 6.99 | 51.70 | 138.86 | 716.4 | 1.144 | 36.955 | 1.432 |
| grouphi | 0.03 | 72 | no | 72 | 978 | 4.39 | 8.23 | 24.99 | 115.59 | 934.9 | 1.144 | 11.426 | 1.432 |
| late | 0.03 | 72 | yes | 72 | 978 | 0.00 | 8.16 | 23.03 | 113.31 | 868.5 | 1.189 | 11.788 | 1.189 |
| half | 0.03 | 36 | yes | 36 | 1056 | 0.00 | 6.45 | 30.33 | 108.46 | 743.9 | 1.189 | 16.323 | 1.189 |
| all | 0.03 | 181 | yes | 181 | 615 | 0.00 | 7.15 | 15.91 | 91.56 | 1071.1 | 1.189 | 6.130 | 1.189 |
| latelo | 0.002 | 72 | yes | 72 | 978 | 0.00 | 10.48 | 16.02 | 84.22 | 937.7 | 1.189 | 8.792 | 1.189 |

## Error at every look

Check every VV and HH independently through the −40 dB floor and below it. Control is the ordinary compressed operator with 12-look panels. Dense is the external-memory full matrix at the identical resolution. ΔF uses the dense complex amplitudes and joint peak. The cross channels vanish by symmetry. [All four channels](project_fields.csv) are retained. The results isolate the algebra and cannot establish absolute physical accuracy.

| Job | Projection | All rows | Products | Corrections | Control dB | Control weak | Dense dB | Dense weak | ΔF / peak | Cross m |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| control | 6.048e-06 | – | – | – | 0 | 0 | 0.0007439 | 0.002679 | 1.18e-06 | 6.969e-16 |
| same | 6.039e-06 | – | – | – | 5.328e-05 | 0.0003602 | 0.0007377 | 0.002678 | 1.179e-06 | 6.969e-16 |
| controlhi | 5.756e-06 | 2.056e-06 | 240 | 2 | 0.0004797 | 0.002536 | 0.0005344 | 0.005215 | 9.54e-07 | 6.969e-16 |
| grouphi | 5.74e-06 | 2.045e-06 | 51 | 2 | 0.0004774 | 0.002436 | 0.0005482 | 0.005114 | 9.533e-07 | 6.969e-16 |
| late | 4.876e-06 | 1.75e-06 | 51 | 2 | 0.0003256 | 0.001572 | 0.0004803 | 0.002178 | 7.062e-07 | 6.969e-16 |
| half | 4.847e-06 | 1.751e-06 | 90 | 2 | 0.0003228 | 0.001551 | 0.0004693 | 0.002087 | 7.119e-07 | 6.969e-16 |
| all | 4.86e-06 | 1.73e-06 | 18 | 2 | 0.0003024 | 0.001344 | 0.0004414 | 0.002029 | 7.041e-07 | 6.969e-16 |
| latelo | 4.798e-06 | 5.525e-07 | 34 | 1 | 0.0002629 | 0.002032 | 0.0004809 | 0.001854 | 7.55e-07 | 6.969e-16 |

## Profile details

Group totals run over the symmetry sectors. The ordinary substitutions use one panel at a time. Factor MB sums factors across sectors and includes released storage. The far-field timer includes the probe callback. Timers may overlap.

| Job | Excite s | Read waves s | Select s | Field s | Active columns | Groups | Hits | New panels | Factor MB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| control | 2.03 | 0.44 | 0.05 | 3.68 | 1078 | – | 64 | 16 | 1183.8 |
| same | 1.45 | 0.23 | 0.71 | 1.97 | 1078 | 15 | 64 | 16 | 1183.8 |
| controlhi | 2.06 | 0.31 | 0.03 | 3.07 | 1078 | – | 64 | 16 | 729.8 |
| grouphi | 1.35 | 0.23 | 0.41 | 1.22 | 1078 | 15 | 64 | 16 | 729.8 |
| late | 1.43 | 0.27 | 0.32 | 1.40 | 1078 | 15 | 64 | 16 | 640.8 |
| half | 1.43 | 0.30 | 0.28 | 2.62 | 1078 | 30 | 64 | 16 | 640.8 |
| all | 1.15 | 0.19 | 0.54 | 0.59 | 1078 | 5 | 64 | 16 | 640.8 |
| latelo | 1.15 | 0.31 | 0.61 | 1.33 | 1078 | 15 | 64 | 16 | 798.9 |

## Alerts and refusals

* control — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* same — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* controlhi — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* grouphi — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* late — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* half — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* all — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* latelo — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh

## Repeat in tools/FULL_WAVE

The first command restores the dense control. Omit `--collect` to rebuild from the committed CSV alone.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -c "import numpy as np; from checks.large_pec import load; np.save('scratch/inverse-disk-rocket-4.npy',load('disk-4','inverse_fields.csv'))"
(
  python -m checks.sector_trial 0 --old --panels 12 rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/project-control-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.sector_trial 72 --old --panels 12 rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/project-same-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.sector_trial 0 --old --panels 12 --factor 0.03 rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/project-controlhi-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.sector_trial 72 --old --panels 12 --factor 0.03 rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/project-grouphi-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.sector_trial 72 --old --panels 12 --factor 0.03 --no-merge rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/project-late-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.sector_trial 36 --old --panels 12 --factor 0.03 --no-merge rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/project-half-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.sector_trial 181 --old --panels 12 --factor 0.03 --no-merge rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/project-all-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
  python -m checks.sector_trial 72 --old --panels 12 --factor 0.002 --no-merge rocket 4 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048,"rank_tolerance":3e-05,"scratch_dir":"scratch","pack_scratch":true,"cache_waves":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save scratch/project-latelo-rocket-4.npy --compare scratch/inverse-disk-rocket-4.npy || exit
) >results/project_trials.jsonl
python -m checks.sector_report --collect
~~~
