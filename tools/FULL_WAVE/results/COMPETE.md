# Independent thin-wall comparisons with the external solver

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. Use a fresh process with four BLAS and native threads for each 3-D solve. Wall seconds cover the full mesh and solve. Loading the code and source shape, scoring and saving are excluded. MiB gives the peak resident set. GHOST controls use one thread. The earlier PEC controls shared this host with other tests as recorded in [RIMS.md](RIMS.md).

The reference is a continuous body of revolution computed by GHOST. Each 3-D code gets the same 80-sided geometry, with no special instructions about axial symmetry. Circular explicitly interprets the rings as samples of circles. External uses its default edge length and surface impedance normalized by free-space impedance at `9f3ea0a0147df0587cea2e44eb8eae80a0510d09`. Standard is automatic FULL_WAVE. General uses dense 3-D triangles with no added rim rule. Graded adds inward rim detection. Fine uses graded dense triangles with finer quadrature, and cyclic-fine retains the automatic rotational mesh at fine settings.

VV and HH count separately. The band reaches 40 dB below the common reference peak per target. The weak set contains all smaller magnitudes. Cross shows the maximum absolute cross-polar leakage in meters. ΔF / peak includes phase. Archive [all channels](compete_fields.csv) and [every co-polar error above 1 dB](compete_misses.csv). The reference itself has numerical error, especially at nulls. Its two resolutions use the same formulation.

## Meridian stability

The last columns compare the coarser control against the finer one. Seconds include both orders. Angles run from 0° to 180° at 1.25° increments. The geometry comes from [rim_cases.py](../checks/rim_cases.py).

| Key | Profile | GHz | Impedance Ω | Panels / λ | Wall s | MiB | Worst dB | Weak worst dB | ΔF / peak |
|:---|:---|---:|:---|:---|---:|---:|---:|---:|---:|
| fin | fin | 1.7 | PEC | 18 to 36 | 10.28 | 159.4 | 0.0191 | 0.1708 | 7.543e-05 |
| duct | duct | 2.4 | PEC | 18 to 36 | 25.27 | 860.5 | 0.03134 | 0 | 0.0006397 |
| washer | washer | 1.8 | PEC | 18 to 36 | 17.97 | 355.4 | 0.0236 | 0 | 0.001018 |
| spool | spool | 1.95 | PEC | 18 to 36 | 27.88 | 568.1 | 0.03217 | 0 | 0.001563 |
| skirt | skirt | 2.15 | PEC | 18 to 36 | 22.82 | 422.3 | 0.03606 | 0 | 0.0005381 |
| channel | channel | 1.63 | PEC | 18 to 36 | 17.93 | 620.7 | 0.07792 | 0 | 0.008468 |
| disk-loaded | fin | 1.7 | 100+15j | 15 to 30 | 15.19 | 147.9 | 0.004642 | 0 | 8.052e-05 |
| disk-inductive | fin | 1.45 | 5+245j | 18 to 36 | 15.42 | 163.3 | 0.01364 | 0 | 0.0001873 |
| disk-capacitive | fin | 1.1 | 10-163j | 18 to 36 | 22.52 | 258.1 | 0.02534 | 0.09827 | 0.0002845 |
| spool-loaded | spool | 1.6 | 100+15j | 15 to 30 | 26.89 | 410.1 | 0.05364 | 0 | 0.001098 |
| skirt-loaded | skirt | 1.3 | 100+15j | 15 to 30 | 20.47 | 233.7 | 0.08334 | 0 | 0.001949 |
| washer-inductive | washer | 1.5 | 5+245j | 15 to 30 | 19.12 | 310.7 | 0.142 | 0 | 0.003452 |

## Three-dimensional solutions

| Key | Method | Currents | Wall s | CPU s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fin | external | 777 | 0.55 | 1.96 | 89.6 | 267 | 97.00% | 0 | 2.001 | 23 | 7 | 6.727 | 0.005244 | 4.88e-05 |
| fin | standard | 15,360 | 5.76 | 15.81 | 290.9 | 267 | 100.00% | 0 | 0.7567 | 23 | 2 | 3.192 | 0.002299 | 1.04e-05 |
| fin | graded | 4,944 | 1.65 | 5.04 | 124.4 | 267 | 100.00% | 0 | 0.7086 | 23 | 0 | 2.476 | 0.001927 | 1.48e-18 |
| duct | external | 6,459 | 11.01 | 39.06 | 527.1 | 290 | 99.66% | 0 | 1.014 | 0 | 0 | 0 | 0.01063 | 7.53e-05 |
| duct | standard | 14,880 | 6.60 | 22.30 | 290.6 | 290 | 100.00% | 0 | 0.6963 | 0 | 0 | 0 | 0.007609 | 2.28e-05 |
| duct | graded | 4,956 | 2.23 | 7.07 | 178.6 | 290 | 100.00% | 0 | 0.5643 | 0 | 0 | 0 | 0.007077 | 8.67e-18 |
| washer | external | 1,656 | 1.23 | 4.03 | 122.8 | 290 | 100.00% | 0 | 0.5872 | 0 | 0 | 0 | 0.007614 | 5.35e-05 |
| washer | standard | 11,520 | 2.99 | 8.53 | 236.6 | 290 | 100.00% | 0 | 0.1235 | 0 | 0 | 0 | 0.002371 | 1.05e-05 |
| washer | graded | 5,316 | 2.38 | 7.39 | 192.4 | 290 | 100.00% | 0 | 0.1223 | 0 | 0 | 0 | 0.003024 | 1.93e-18 |
| spool | external | 2,421 | 2.42 | 8.79 | 157.8 | 290 | 100.00% | 0 | 0.6526 | 0 | 0 | 0 | 0.02332 | 7.43e-05 |
| spool | standard | 14,160 | 3.92 | 11.64 | 279.0 | 290 | 100.00% | 0 | 0.2878 | 0 | 0 | 0 | 0.009957 | 2.18e-05 |
| spool | graded | 6,456 | 4.07 | 12.75 | 245.2 | 290 | 100.00% | 0 | 0.3408 | 0 | 0 | 0 | 0.01115 | 2.97e-18 |
| skirt | external | 1,908 | 1.26 | 4.34 | 133.7 | 290 | 99.66% | 0 | 1.05 | 0 | 0 | 0 | 0.01479 | 0.000127 |
| skirt | standard | 11,280 | 4.16 | 13.01 | 239.0 | 290 | 100.00% | 0 | 0.4592 | 0 | 0 | 0 | 0.003978 | 1.93e-05 |
| skirt | graded | 5,436 | 2.92 | 8.81 | 192.8 | 290 | 100.00% | 0 | 0.4153 | 0 | 0 | 0 | 0.004032 | 2.27e-18 |
| channel | external | 3,051 | 2.92 | 10.36 | 197.1 | 290 | 100.00% | 0 | 0.9422 | 0 | 0 | 0 | 0.0778 | 0.000418 |
| channel | standard | 14,400 | 3.07 | 9.44 | 280.3 | 290 | 100.00% | 0 | 0.2088 | 0 | 0 | 0 | 0.02161 | 1.59e-05 |
| channel | graded | 5,328 | 2.98 | 9.22 | 192.7 | 290 | 100.00% | 0 | 0.5103 | 0 | 0 | 0 | 0.03915 | 6.33e-18 |
| disk-loaded | external | 1,554 | 0.66 | 2.23 | 123.9 | 290 | 100.00% | 0 | 0.5357 | 0 | 0 | 0 | 0.003969 | 5.94e-05 |
| disk-loaded | standard | 30,720 | 12.00 | 35.30 | 495.8 | 290 | 100.00% | 0 | 0.2188 | 0 | 0 | 0 | 0.001316 | 2.05e-05 |
| disk-loaded | graded | 9,888 | 4.56 | 15.43 | 278.5 | 290 | 100.00% | 0 | 0.1372 | 0 | 0 | 0 | 0.001214 | 1.32e-18 |
| disk-loaded | general | 8,064 | 3.88 | 13.21 | 210.6 | 290 | 100.00% | 0 | 0.1677 | 0 | 0 | 0 | 0.001515 | 9.59e-19 |
| disk-inductive | external | 1,068 | 0.31 | 1.06 | 104.8 | 290 | 84.83% | 2 | 3.047 | 0 | 0 | 0 | 0.03425 | 0.000136 |
| disk-inductive | standard | 30,720 | 9.43 | 26.21 | 492.4 | 290 | 100.00% | 0 | 0.8129 | 0 | 0 | 0 | 0.009549 | 2.22e-05 |
| disk-inductive | graded | 9,888 | 3.57 | 10.63 | 278.5 | 290 | 100.00% | 0 | 0.7359 | 0 | 0 | 0 | 0.00886 | 2.09e-18 |
| disk-inductive | general | 8,064 | 2.84 | 9.03 | 210.3 | 290 | 98.62% | 0 | 1.069 | 0 | 0 | 0 | 0.01288 | 1.59e-18 |
| disk-capacitive | external | 924 | 0.50 | 1.67 | 97.2 | 257 | 95.72% | 4 | 4.443 | 33 | 31 | 16.81 | 0.03148 | 0.000212 |
| disk-capacitive | standard | 30,720 | 7.57 | 19.64 | 492.6 | 257 | 100.00% | 0 | 0.6721 | 33 | 0 | 2.341 | 0.00384 | 4.44e-06 |
| disk-capacitive | graded | 9,888 | 2.51 | 8.20 | 278.4 | 257 | 100.00% | 0 | 0.8519 | 33 | 4 | 3.535 | 0.006512 | 1.29e-18 |
| disk-capacitive | general | 8,064 | 2.67 | 8.66 | 210.6 | 257 | 100.00% | 0 | 0.7695 | 33 | 2 | 3.324 | 0.004859 | 1.07e-18 |
| spool-loaded | external | 3,540 | 1.97 | 7.21 | 254.6 | 290 | 100.00% | 0 | 0.3485 | 0 | 0 | 0 | 0.01033 | 6.16e-05 |
| spool-loaded | standard | 28,320 | 5.83 | 19.71 | 457.4 | 290 | 100.00% | 0 | 0.1243 | 0 | 0 | 0 | 0.004541 | 3e-05 |
| spool-loaded | graded | 12,912 | 5.91 | 19.96 | 539.4 | 290 | 100.00% | 0 | 0.1441 | 0 | 0 | 0 | 0.004066 | 1.37e-18 |
| spool-loaded | general | 9,360 | 4.80 | 15.68 | 377.2 | 290 | 100.00% | 0 | 0.1973 | 0 | 0 | 0 | 0.005308 | 1.93e-18 |
| skirt-loaded | external | 1,932 | 1.04 | 3.67 | 146.4 | 290 | 100.00% | 0 | 0.8369 | 0 | 0 | 0 | 0.01415 | 9.09e-05 |
| skirt-loaded | standard | 22,560 | 5.52 | 18.03 | 325.9 | 290 | 100.00% | 0 | 0.1317 | 0 | 0 | 0 | 0.002578 | 7.95e-06 |
| skirt-loaded | graded | 10,872 | 4.43 | 14.31 | 433.7 | 290 | 100.00% | 0 | 0.09658 | 0 | 0 | 0 | 0.002364 | 1e-18 |
| skirt-loaded | general | 7,968 | 2.99 | 10.17 | 326.9 | 290 | 100.00% | 0 | 0.1155 | 0 | 0 | 0 | 0.002978 | 1.07e-18 |
| washer-inductive | external | 2,532 | 1.43 | 5.07 | 182.2 | 290 | 94.48% | 0 | 1.776 | 0 | 0 | 0 | 0.1291 | 0.000286 |
| washer-inductive | standard | 23,040 | 5.21 | 17.49 | 331.9 | 290 | 100.00% | 0 | 0.3135 | 0 | 0 | 0 | 0.04915 | 6.07e-05 |
| washer-inductive | graded | 10,632 | 4.35 | 14.80 | 426.4 | 290 | 100.00% | 0 | 0.4022 | 0 | 0 | 0 | 0.04072 | 3.07e-18 |
| washer-inductive | general | 7,776 | 3.44 | 11.26 | 324.2 | 290 | 100.00% | 0 | 0.4191 | 0 | 0 | 0 | 0.06307 | 2.49e-18 |

## Matched thresholds

Band requires at least 99% of samples within 1 dB and no errors above 3 dB through the floor. All also requires no weak sample above 3 dB. Use the fastest measured FULL_WAVE method meeting each threshold on the unchanged polygonal input. Exclude circular. Give external over FULL_WAVE ratios only when both pass.

| Key | Test | External | FULL_WAVE | Time ratio | Memory ratio |
|:---|:---|:---|:---|---:|---:|
| fin | Band | – | graded | – | – |
| fin | All | – | graded | – | – |
| duct | Band | pass | graded | 4.93× | 2.95× |
| duct | All | pass | graded | 4.93× | 2.95× |
| washer | Band | pass | graded | 0.52× | 0.64× |
| washer | All | pass | graded | 0.52× | 0.64× |
| spool | Band | pass | standard | 0.62× | 0.57× |
| spool | All | pass | standard | 0.62× | 0.57× |
| skirt | Band | pass | graded | 0.43× | 0.69× |
| skirt | All | pass | graded | 0.43× | 0.69× |
| channel | Band | pass | graded | 0.98× | 1.02× |
| channel | All | pass | graded | 0.98× | 1.02× |
| disk-loaded | Band | pass | general | 0.17× | 0.59× |
| disk-loaded | All | pass | general | 0.17× | 0.59× |
| disk-inductive | Band | – | graded | – | – |
| disk-inductive | All | – | graded | – | – |
| disk-capacitive | Band | – | graded | – | – |
| disk-capacitive | All | – | standard | – | – |
| spool-loaded | Band | pass | general | 0.41× | 0.68× |
| spool-loaded | All | pass | general | 0.41× | 0.68× |
| skirt-loaded | Band | pass | general | 0.35× | 0.45× |
| skirt-loaded | All | pass | general | 0.35× | 0.45× |
| washer-inductive | Band | – | general | – | – |
| washer-inductive | All | – | general | – | – |

## Alerts and refusals

* duct graded — Exterior fields fail to cancel inside the body (maximum 0.16 times the incident field). Check mesh resolution, resonances and material interfaces
* spool standard — Exterior fields fail to cancel inside the body (maximum 0.225 times the incident field). Check mesh resolution, resonances and material interfaces
* disk-inductive standard — Surface waves may return from the rims. Check a finer mesh
* disk-inductive graded — Surface waves may return from the rims. Check a finer mesh
* disk-inductive general — Surface waves may return from the rims. Check a finer mesh
* disk-capacitive standard — Surface waves may return from the rims. Check a finer mesh
* disk-capacitive graded — Surface waves may return from the rims. Check a finer mesh
* disk-capacitive general — Surface waves may return from the rims. Check a finer mesh
* spool-loaded general — Exterior fields fail to cancel inside the body (maximum 0.178 times the incident field). Check mesh resolution, resonances and material interfaces
* washer-inductive standard — Surface waves may return from the rims. Check a finer mesh
* washer-inductive graded — Surface waves may return from the rims. Check a finer mesh
* washer-inductive general — Surface waves may return from the rims. Check a finer mesh

## Reproduce from tools/FULL_WAVE

Supply GHOST and the comparison code following [METHOD.md](../METHOD.md). Generate the PEC controls as in [RIMS.md](RIMS.md). For a report from existing data omit `--collect` in the last command.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.rim_compete fin external || exit
  python -m checks.rim_compete fin standard || exit
  python -m checks.rim_compete fin graded || exit
  python -m checks.rim_compete duct external || exit
  python -m checks.rim_compete duct standard || exit
  python -m checks.rim_compete duct graded || exit
  python -m checks.rim_compete washer external || exit
  python -m checks.rim_compete washer standard || exit
  python -m checks.rim_compete washer graded || exit
  python -m checks.rim_compete spool external || exit
  python -m checks.rim_compete spool standard || exit
  python -m checks.rim_compete spool graded || exit
  python -m checks.rim_compete skirt external || exit
  python -m checks.rim_compete skirt standard || exit
  python -m checks.rim_compete skirt graded || exit
  python -m checks.rim_compete channel external || exit
  python -m checks.rim_compete channel standard || exit
  python -m checks.rim_compete channel graded || exit
) >results/compete_pec.jsonl
(
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_compete disk-loaded reference || exit
  python -m checks.rim_compete disk-loaded external || exit
  python -m checks.rim_compete disk-loaded standard || exit
  python -m checks.rim_compete disk-loaded graded || exit
  python -m checks.rim_compete disk-loaded general || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_compete disk-inductive reference || exit
  python -m checks.rim_compete disk-inductive external || exit
  python -m checks.rim_compete disk-inductive standard || exit
  python -m checks.rim_compete disk-inductive graded || exit
  python -m checks.rim_compete disk-inductive general || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_compete disk-capacitive reference || exit
  python -m checks.rim_compete disk-capacitive external || exit
  python -m checks.rim_compete disk-capacitive standard || exit
  python -m checks.rim_compete disk-capacitive graded || exit
  python -m checks.rim_compete disk-capacitive general || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_compete spool-loaded reference || exit
  python -m checks.rim_compete spool-loaded external || exit
  python -m checks.rim_compete spool-loaded standard || exit
  python -m checks.rim_compete spool-loaded graded || exit
  python -m checks.rim_compete spool-loaded general || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_compete skirt-loaded reference || exit
  python -m checks.rim_compete skirt-loaded external || exit
  python -m checks.rim_compete skirt-loaded standard || exit
  python -m checks.rim_compete skirt-loaded graded || exit
  python -m checks.rim_compete skirt-loaded general || exit
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_compete washer-inductive reference || exit
  python -m checks.rim_compete washer-inductive external || exit
  python -m checks.rim_compete washer-inductive standard || exit
  python -m checks.rim_compete washer-inductive graded || exit
  python -m checks.rim_compete washer-inductive general || exit
) >results/compete_z.jsonl
python -m checks.compete_report --collect results/compete_pec.jsonl results/compete_z.jsonl
~~~
