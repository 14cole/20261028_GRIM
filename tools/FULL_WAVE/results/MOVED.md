# Translating a narrow band through a fixed grid

Keep the geometry, two grids, frequency, angles and combined constitutive law of the [thin-band test](SUBCELL.md). Translate only the middle layer along z. Multiply the control field by exp(2j k z sin e), including its phase. The comparator still uses sharp jumps at the two faces of the explicit layer. Score all co-polar amplitudes. Every reference sample is above the −40 dB floor. Infinite error means exact zero against a nonzero control. [Every sample](moved_errors.csv).

Center uses the original Python function sampling with zero-contrast alerts. Call passes the same function to the adaptive probes. Axis uses the linear profile with both transitions specified. No volume extrapolation. [Center records](moved_center.jsonl) and [current records](moved_probes.jsonl).

| Method | Samples | ≤1 dB | >3 dB | Zero runs | Runs without alerts |
|:---|---:|---:|---:|---:|---:|
| center | 320 | 0 | 320 | 4 | 0 |
| call | 320 | 320 | 0 | 0 | 0 |
| axis | 320 | 320 | 0 | 0 | 0 |

The largest complex difference between call and axis across all channels is 3.63e-14 m. These tests exercise one profile and its translations. An arbitrary callable can still conceal changes between probes. Inspect the complex differences even where dB agreement is good.

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker on a shared four-core quota. Time the public solve including verification. Peak process MiB includes inputs. Complex is the largest absolute co-polar error divided by control peak amplitude.

| Input | mm | s | MiB | Alerts | ≤1 dB | >3 dB | Worst dB | Complex |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| center | 0 | 0.2433 | 70.9 | 3 | 0 | 32 | ∞ | 1 |
| center | 1.25 | 0.1945 | 71.6 | 3 | 0 | 32 | ∞ | 1 |
| center | 2.5 | 1.9933 | 72.3 | 5 | 0 | 32 | 7.19912 | 0.88223 |
| center | 4.75 | 1.9967 | 72.3 | 5 | 0 | 32 | 7.19912 | 0.879 |
| center | 7.35 | 2.0503 | 72.5 | 4 | 0 | 32 | 7.19912 | 0.88305 |
| center | 8.333 | 0.4601 | 71.4 | 7 | 0 | 32 | ∞ | 1 |
| center | 11 | 0.2438 | 71.5 | 3 | 0 | 32 | ∞ | 1 |
| center | 16.9 | 2.1702 | 72.7 | 5 | 0 | 32 | 7.19912 | 0.88175 |
| center | 23.85 | 2.1979 | 72.4 | 4 | 0 | 32 | 7.19912 | 0.87955 |
| center | 26.31 | 2.8588 | 72.4 | 4 | 0 | 32 | 7.19912 | 0.88043 |
| call | 0 | 2.4412 | 72.8 | 2 | 32 | 0 | 0.63693 | 0.029642 |
| axis | 0 | 1.5622 | 72.5 | 2 | 32 | 0 | 0.63693 | 0.029642 |
| call | 1.25 | 1.9240 | 72.9 | 2 | 32 | 0 | 0.56354 | 0.034494 |
| axis | 1.25 | 1.5442 | 72.4 | 2 | 32 | 0 | 0.56354 | 0.034494 |
| call | 2.5 | 1.6264 | 72.6 | 3 | 32 | 0 | 0.34864 | 0.06089 |
| axis | 2.5 | 2.3512 | 72.7 | 3 | 32 | 0 | 0.34864 | 0.06089 |
| call | 4.75 | 2.8110 | 72.7 | 3 | 32 | 0 | 0.34864 | 0.01287 |
| axis | 4.75 | 2.2385 | 72.8 | 3 | 32 | 0 | 0.34864 | 0.01287 |
| call | 7.35 | 2.0121 | 72.4 | 3 | 32 | 0 | 0.34864 | 0.058608 |
| axis | 7.35 | 2.2031 | 72.8 | 3 | 32 | 0 | 0.34864 | 0.058608 |
| call | 8.333 | 2.0096 | 72.7 | 2 | 32 | 0 | 0.50794 | 0.045364 |
| axis | 8.333 | 2.2715 | 72.7 | 2 | 32 | 0 | 0.50794 | 0.045364 |
| call | 11 | 2.5602 | 72.7 | 3 | 32 | 0 | 0.58978 | 0.030646 |
| axis | 11 | 1.5093 | 72.8 | 3 | 32 | 0 | 0.58978 | 0.030646 |
| call | 16.9 | 2.6203 | 72.7 | 4 | 32 | 0 | 0.34864 | 0.04799 |
| axis | 16.9 | 1.3499 | 72.8 | 4 | 32 | 0 | 0.34864 | 0.04799 |
| call | 23.85 | 1.2911 | 72.6 | 2 | 32 | 0 | 0.34864 | 0.02952 |
| axis | 23.85 | 2.1818 | 72.7 | 2 | 32 | 0 | 0.34864 | 0.02952 |
| call | 26.31 | 3.0916 | 72.3 | 2 | 32 | 0 | 0.34864 | 0.034351 |
| axis | 26.31 | 1.6552 | 72.8 | 2 | 32 | 0 | 0.34864 | 0.034351 |

## Repeat in tools/FULL_WAVE

Use `fced235` for the first loop, the revision containing this report for the second and for scoring. Restore each set of records to the corresponding path.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
offsets="0 1.25 2.5 4.75 7.35 8.333 11 16.9 23.85 26.31"
for mm in $offsets; do
  nice -n 19 python -m checks.move_slab call "$mm" --verify || exit
done >results/moved_center.jsonl
for mm in $offsets; do
  for source in call axis; do
    nice -n 19 python -m checks.move_slab "$source" "$mm" --verify || exit
  done
done >results/moved_probes.jsonl
python -m checks.move_slab_report
~~~
