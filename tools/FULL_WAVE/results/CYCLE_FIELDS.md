# Automatic low-frequency solution with an axis symmetry check

Repeat the [resistive sheet comparison](SHEET_CHARGES.md) through
`algorithm=auto`. Use the same standard or deliberately coarse area
settings and compare with the independent sheet jump series. The input
has the threefold symmetry. The production test compares the original
labeled triangles with their cyclic image and also tests the new mesh.
The [orbit trial](AXIS_CYCLE.md) explains the choice of three frames.
A single frame means no extra projections were needed.

Over all 16 trials there were 0 misses above 3 dB,
compared with 98 in the earlier stabilized trials.
Worst errors are 0.22693 dB through the floor and
0.22761 dB below it. These cases helped choose
the correction. Do not count them as independent holdouts.

## Accuracy and cost

Linux x64, AMD EPYC 9V74 80-Core Processor, one core, NumPy 2.3.5, SciPy 1.17.0.
Use wall and CPU seconds for the solve including meshing and a passive
power check, and process peak RSS. A four-core sweep was running on
the same host. Small is 0.003 Ω, usual is 85 + 15i Ω and large is
2,000,000 Ω. Score all four channels across 168 bistatic directions.
The percentage counts nonzero samples through −40 dB relative to peak.
The last error column uses weaker samples down to 1e−12 of peak.
See the [signed list above 1 dB](cycle_field_misses.csv).

| index | load | k₀a | grid | currents | frames | % within 1 dB | worst dB | weak dB | wall s | CPU s | MiB |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | small | 0.09 | coarse | 456 | 3 | 100.000 | 0.1393 | 0.18135 | 6.38 | 3.53 | 86.6 |
| 1 | small | 0.00051 | coarse | 456 | 3 | 100.000 | 0.13985 | 0.075044 | 14.01 | 5.76 | 87.0 |
| 2 | small | 2e-06 | coarse | 456 | 3 | 100.000 | 0.22693 | 0.22693 | 45.60 | 6.09 | 86.2 |
| 3 | small | 2e-10 | coarse | 456 | 3 | 100.000 | 0.13635 | 0.22755 | 8.64 | 4.29 | 85.6 |
| 4 | usual | 0.09 | coarse | 456 | 3 | 100.000 | 0.22456 | 0.22468 | 15.41 | 4.73 | 86.4 |
| 5 | usual | 0.00051 | coarse | 456 | 3 | 100.000 | 0.13638 | 0.22754 | 29.46 | 3.73 | 85.9 |
| 6 | usual | 2e-06 | coarse | 456 | 3 | 100.000 | 0.13635 | 0.22755 | 50.53 | 5.92 | 85.8 |
| 7 | usual | 2e-10 | coarse | 456 | 3 | 100.000 | 0.13635 | 0.22761 | 20.53 | 6.46 | 86.5 |
| 8 | large | 0.09 | coarse | 456 | 3 | 100.000 | 0.090429 | 0.10397 | 14.61 | 2.65 | 86.2 |
| 9 | large | 0.00051 | coarse | 456 | 3 | 100.000 | 0.093778 | 0.21225 | 3.29 | 3.27 | 86.4 |
| 10 | large | 2e-06 | coarse | 456 | 3 | 100.000 | 0.13634 | 0.22756 | 6.04 | 6.00 | 85.9 |
| 11 | large | 2e-10 | coarse | 456 | 3 | 100.000 | 0.13635 | – | 8.42 | 4.57 | 86.8 |
| 12 | small | 2e-06 | standard | 2856 | 1 | 100.000 | 0.10447 | 0.10447 | 39.21 | 22.07 | 463.5 |
| 13 | usual | 2e-10 | standard | 2856 | 1 | 100.000 | 0.073252 | 0.10504 | 52.60 | 22.67 | 463.0 |
| 14 | large | 0.09 | standard | 2856 | 1 | 100.000 | 0.048682 | 0.075415 | 10.69 | 3.11 | 106.8 |
| 15 | large | 2e-10 | standard | 2856 | 1 | 100.000 | 0.073252 | – | 60.71 | 23.46 | 463.3 |

## Warnings and checks

Changed counts sampled directions and channels where the averaged field
differs from the first frame by more than the local complex threshold,
including leakage at a zero. Field is maximum absolute complex error
divided by peak. Loss compares mean current heating with absorption
from the averaged field. Their difference includes the variance of the
radiated fields across frames. At very low frequency optical absorption
can itself lose precision. A dash indicates an unavailable diagnostic.

| index | algorithm | changed | alerts | residual | field | nulls | leakage m | loss |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | loop_tree | 28 | 3 | 1.068e-15 | 0.01562 | 28 | 2.87e-09 | 3.43e-06 |
| 1 | loop_tree | 28 | 2 | 1.259e-15 | 0.01564 | 28 | 2.947e-18 | 1.052e-07 |
| 2 | loop_tree | 28 | 3 | 3.146e-15 | 0.01567 | 28 | 6.358e-28 | 2.649e-11 |
| 3 | loop_tree | 42 | 3 | 5.908e-15 | 0.01557 | 28 | 1.977e-36 | 1.053e-10 |
| 4 | loop_tree | 28 | 2 | 3.797e-15 | 0.01588 | 28 | 2.385e-09 | 5.633e-08 |
| 5 | loop_tree | 42 | 2 | 5.164e-15 | 0.01558 | 28 | 2.438e-18 | 1.31e-08 |
| 6 | loop_tree | 42 | 3 | 5.254e-15 | 0.01557 | 28 | 7.141e-28 | 1.326e-08 |
| 7 | loop_tree | 40 | 3 | 5.104e-15 | 0.01557 | 28 | 1.708e-36 | 1.42e-06 |
| 8 | loop_tree | 42 | 3 | 7.284e-15 | 0.01035 | 28 | 4.485e-12 | 6.425e-12 |
| 9 | loop_tree | 42 | 2 | 2.855e-14 | 0.01081 | 28 | 7.7e-19 | 2.741e-08 |
| 10 | loop_tree | 40 | 3 | 8.769e-15 | 0.01557 | 28 | 6.618e-28 | 4.066e-08 |
| 11 | loop_tree | 40 | 3 | 6.177e-15 | 0.01557 | 64 | 2.347e-35 | 4.097e-08 |
| 12 | loop_tree | 0 | 1 | 1.158e-14 | 0.00843 | 28 | 1.514e-27 | 5.603e-13 |
| 13 | loop_tree | 0 | 1 | 1.958e-14 | 0.008398 | 28 | 1.704e-35 | 4.71e-07 |
| 14 | dense | 0 | 2 | 6.52e-16 | 0.005589 | 28 | 4.562e-14 | – |
| 15 | loop_tree | 0 | 1 | 1.959e-14 | 0.008398 | 64 | 2.403e-35 | 1.444e-09 |

## Repeat in Bash from tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for i in {0..15}; do
  nice -n 19 python -m checks.sheet_charges "$i" --release --ordinary || exit
done >results/cycle_fields.jsonl
python -m checks.cycle_fields_report
```
