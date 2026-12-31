# General triangular mesh near thin rims

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. One native and BLAS thread for each GHOST reference, four for each FULL_WAVE run. Each case is a new process. Wall time includes remeshing and all field samples. Reference times include both orders and the initial GHOST import. MiB is peak RSS. Some runs overlap lower-priority accuracy checks. Use the timings only as a guide.

Input bodies have 80 sides. The independent meridian controls use the continuous profiles in [rim_cases.py](../checks/rim_cases.py). Angles run from 0° to 180° in 1.25° steps from the positive axis. Each VV and HH is one sample. Compare magnitudes down to 40 dB below the reference peak, then report the remaining values separately. ΔF / peak keeps phase. See [every difference above 1 dB](rim_misses.csv), including reference changes.

Both base and refine force a general dense 3-D mesh on the faceted input. Refine adds the same thin rim sizing rule as the [rocket study](FINS.md). Ring enables automatic rotational meshing and Fourier reduction. The reference row shows the change from 18 to 36 GHOST panels per wavelength. The fine GHOST result is the common control.

## Development cases

| Body | GHz | Mesh | Currents | Rims | Wall s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fin | 1.7 | reference | – | – | 10.28 | 159.4 | 267 | 100.00% | 0 | 0.0191 | 23 | 0 | 0.1708 | 7.543e-05 |
| fin | 1.7 | base | 4,032 | – | 1.88 | 107.8 | 267 | 100.00% | 0 | 0.7558 | 23 | 0 | 2.46 | 0.002446 |
| fin | 1.7 | refine | 4,944 | 160 | 2.97 | 124.1 | 267 | 100.00% | 0 | 0.7086 | 23 | 0 | 2.476 | 0.001927 |
| fin | 1.7 | ring | 15,360 | – | 3.54 | 288.5 | 267 | 100.00% | 0 | 0.7567 | 23 | 2 | 3.192 | 0.002299 |
| duct | 2.4 | reference | – | – | 25.27 | 860.5 | 290 | 100.00% | 0 | 0.03134 | 0 | 0 | 0 | 0.0006397 |
| duct | 2.4 | base | 4,080 | – | 3.06 | 144.3 | 290 | 100.00% | 0 | 0.8504 | 0 | 0 | 0 | 0.008894 |
| duct | 2.4 | refine | 4,956 | 320 | 3.93 | 178.5 | 290 | 100.00% | 0 | 0.5643 | 0 | 0 | 0 | 0.007077 |
| duct | 2.4 | ring | 14,880 | – | 26.40 | 291.3 | 290 | 100.00% | 0 | 0.6963 | 0 | 0 | 0 | 0.007609 |
| washer | 1.8 | reference | – | – | 17.97 | 355.4 | 290 | 100.00% | 0 | 0.0236 | 0 | 0 | 0 | 0.001018 |
| washer | 1.8 | base | 3,888 | – | 3.15 | 135.5 | 290 | 100.00% | 0 | 0.191 | 0 | 0 | 0 | 0.00347 |
| washer | 1.8 | refine | 5,316 | 320 | 3.93 | 191.5 | 290 | 100.00% | 0 | 0.1223 | 0 | 0 | 0 | 0.003024 |
| washer | 1.8 | ring | 11,520 | – | 3.36 | 235.3 | 290 | 100.00% | 0 | 0.1235 | 0 | 0 | 0 | 0.002371 |

## Held out

| Body | GHz | Mesh | Currents | Rims | Wall s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| spool | 1.95 | reference | – | – | 27.88 | 568.1 | 290 | 100.00% | 0 | 0.03217 | 0 | 0 | 0 | 0.001563 |
| spool | 1.95 | base | 4,680 | – | 5.14 | 168.7 | 290 | 100.00% | 0 | 0.3837 | 0 | 0 | 0 | 0.0115 |
| spool | 1.95 | refine | 6,456 | 640 | 3.36 | 247.9 | 290 | 100.00% | 0 | 0.3408 | 0 | 0 | 0 | 0.01115 |
| spool | 1.95 | ring | 14,160 | – | 8.09 | 278.5 | 290 | 100.00% | 0 | 0.2878 | 0 | 0 | 0 | 0.009957 |
| skirt | 2.15 | reference | – | – | 22.82 | 422.3 | 290 | 100.00% | 0 | 0.03606 | 0 | 0 | 0 | 0.0005381 |
| skirt | 2.15 | base | 3,984 | – | 2.73 | 136.5 | 290 | 100.00% | 0 | 0.4525 | 0 | 0 | 0 | 0.005518 |
| skirt | 2.15 | refine | 5,436 | 320 | 3.38 | 192.7 | 290 | 100.00% | 0 | 0.4153 | 0 | 0 | 0 | 0.004032 |
| skirt | 2.15 | ring | 11,280 | – | 3.82 | 239.0 | 290 | 100.00% | 0 | 0.4592 | 0 | 0 | 0 | 0.003978 |
| channel | 1.63 | reference | – | – | 17.93 | 620.7 | 290 | 100.00% | 0 | 0.07792 | 0 | 0 | 0 | 0.008468 |
| channel | 1.63 | base | 4,224 | – | 2.31 | 148.6 | 290 | 100.00% | 0 | 0.4542 | 0 | 0 | 0 | 0.04073 |
| channel | 1.63 | refine | 5,328 | 400 | 4.67 | 192.5 | 290 | 100.00% | 0 | 0.5103 | 0 | 0 | 0 | 0.03915 |
| channel | 1.63 | ring | 14,400 | – | 3.30 | 280.4 | 290 | 100.00% | 0 | 0.2088 | 0 | 0 | 0 | 0.02161 |

## Per-run diagnostics

The cross channels vanish for the continuous profile. Cross is the largest leakage in meters. Interior is the maximum sampled field inside the PEC relative to the incident field.

| Body | Method | Worst in band | Cross m | Interior | Alerts |
|:---|:---|:---|---:|---:|:---|
| fin | base | 118.75° HH | 1.51e-18 | 0.068551 | – |
| fin | refine | 118.75° HH | 1.478e-18 | 0.080445 | – |
| fin | ring | 61.25° HH | 1.036e-05 | 0.059877 | – |
| duct | base | 137.5° HH | 1.105e-17 | 0.30615 | Exterior fields fail to cancel inside the body (maximum 0.306 times the incident field). Check mesh resolution, resonances and material interfaces |
| duct | refine | 137.5° HH | 8.668e-18 | 0.16013 | Exterior fields fail to cancel inside the body (maximum 0.16 times the incident field). Check mesh resolution, resonances and material interfaces |
| duct | ring | 137.5° HH | 2.276e-05 | 0.091977 | – |
| washer | base | 80° HH | 3.068e-18 | 0.0032948 | – |
| washer | refine | 155° VV | 1.93e-18 | 0.022346 | – |
| washer | ring | 80° HH | 1.055e-05 | 0.0081476 | – |
| spool | base | 46.25° HH | 4.005e-18 | 0.26881 | Exterior fields fail to cancel inside the body (maximum 0.269 times the incident field). Check mesh resolution, resonances and material interfaces |
| spool | refine | 45° HH | 2.974e-18 | 0.057697 | – |
| spool | ring | 131.25° HH | 2.181e-05 | 0.22515 | Exterior fields fail to cancel inside the body (maximum 0.225 times the incident field). Check mesh resolution, resonances and material interfaces |
| skirt | base | 28.75° HH | 5.062e-18 | 0.0093556 | – |
| skirt | refine | 28.75° HH | 2.271e-18 | 0.0033478 | – |
| skirt | ring | 28.75° HH | 1.93e-05 | 0.058427 | – |
| channel | base | 31.25° VV | 6.662e-18 | 0.035682 | – |
| channel | refine | 31.25° VV | 6.332e-18 | 0.052564 | – |
| channel | ring | 31.25° VV | 1.59e-05 | 0.14053 | – |

## Rectangular metal plate

Use [Austin IIB](AUSTIN.md), with the same thread count and CPU as above. Compare magnitudes with the published computation and measurements separately. The table repeats timings for the two controls of the same job.

| GHz | Mesh | Control | Currents | Wall s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB |
|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2.56 | base | meas.m1 | 4,152 | 1.98 | 143.9 | 354 | 100.00% | 0 | 0.9621 | 8 | 0 | 0.2159 |
| 2.56 | base | ref | 4,152 | 1.98 | 143.9 | 354 | 100.00% | 0 | 0.2872 | 8 | 0 | 0.01508 |
| 2.56 | refine | meas.m1 | 5,532 | 2.48 | 197.6 | 354 | 100.00% | 0 | 0.894 | 8 | 0 | 0.2105 |
| 2.56 | refine | ref | 5,532 | 2.48 | 197.6 | 354 | 100.00% | 0 | 0.06458 | 8 | 0 | 0.006016 |

## Reproduce from tools/FULL_WAVE

The checkout supplies GHOST. For the rectangular plate use the [Austin data preparation](AUSTIN.md).

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
for name in fin duct washer; do
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_cases "$name" reference || exit
  for m in base refine ring; do python -m checks.rim_cases "$name" "$m" || exit; done
done >results/rims_trial.jsonl
for name in spool skirt channel; do
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_cases "$name" reference || exit
  for m in base refine ring; do python -m checks.rim_cases "$name" "$m" || exit; done
done >results/rims_hold.jsonl
for value in false true; do
  python -m checks.austin IIB --options '{"fin_refine":'"$value"'}' || exit
done >results/rims_plate.jsonl
python -m checks.rim_report results/rims_trial.jsonl results/rims_hold.jsonl --plate results/rims_plate.jsonl
~~~
