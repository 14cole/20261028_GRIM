# Dissipative free sheets at low frequency

A resistive spherical sheet in air allows transmission. Use the
[sheet jump series](SHEET_LIMIT.md) with the origin phase of the
translated mesh. Four polarizations and 168 receive directions for
a fixed transmitter at 23° azimuth and 17° elevation. Increasing
the series from degree 8 to 12 changes the field by at most
0 of its peak.

Loads are in Ω per square. The direct controls use the ordinary
electric equation where the solver permits it. The stabilized
runs force `loop_tree` in that overlap and use `auto` below it.
All runs request a passive energy check. For the repeated cases,
the largest direct versus stabilized difference, normalized by
the analytic peak, is 4.047e-10. Both share the same mesh.

| load | R | X |
|---|---:|---:|
| small | 0.003 | 0 |
| usual | 85 | 15 |
| large | 2e+06 | 0 |

## Accuracy and cost

Linux x64, AMD EPYC 9V74 80-Core Processor, one core, NumPy 2.3.5, SciPy 1.17.0.
Run each case in a new process at low priority alongside a large sweep.
Use elapsed and CPU seconds for the public solve including meshing,
and peak process RSS. Coarse asks for a minimum of 300. Default
uses the standard area minimum. Split nonzero samples at 40 dB below
the analytic peak. The percentage applies to the first group.
A dash denotes an empty group. Nulls below 1e−12 of peak are
reported separately. [All signed misses over 1 dB](sheet_charge_misses.csv).

| basis | grid | load | k₀a | currents | samples | % within 1 dB | worst dB | over 3 dB | wall s | CPU s | MiB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | coarse | small | 0.09 | 456 | 642/2 | 100.00 | 0.2643/1.34 | 0/0 | 7.519 | 1.389 | 76.6 |
| direct | coarse | small | 0.00051 | 456 | 642/2 | 100.00 | 0.2215/0.2141 | 0/0 | 10.623 | 1.928 | 76.9 |
| direct | coarse | usual | 0.09 | 456 | 636/8 | 100.00 | 0.287/0.2352 | 0/0 | 10.931 | 1.803 | 76.6 |
| direct | coarse | usual | 0.00051 | 456 | 608/36 | 100.00 | 0.1653/11.44 | 0/14 | 14.191 | 1.411 | 76.8 |
| direct | coarse | large | 0.09 | 456 | 608/36 | 100.00 | 0.1179/20.31 | 0/14 | 1.444 | 1.099 | 76.7 |
| direct | coarse | large | 0.00051 | 456 | 608/36 | 100.00 | 0.1221/91.64 | 0/14 | 3.825 | 1.795 | 77.0 |
| stabilized | coarse | small | 0.09 | 456 | 642/2 | 100.00 | 0.2643/1.34 | 0/0 | 2.769 | 2.212 | 85.9 |
| stabilized | coarse | small | 0.00051 | 456 | 642/2 | 100.00 | 0.2215/0.2141 | 0/0 | 2.215 | 1.279 | 86.1 |
| stabilized | coarse | small | 2e-06 | 456 | 632/12 | 100.00 | 0.2595/0.2377 | 0/0 | 1.968 | 2.019 | 85.8 |
| stabilized | coarse | small | 2e-10 | 456 | 608/36 | 100.00 | 0.1653/49.67 | 0/14 | 1.427 | 1.451 | 86.0 |
| stabilized | coarse | usual | 0.09 | 456 | 636/8 | 100.00 | 0.287/0.2352 | 0/0 | 1.657 | 1.658 | 85.8 |
| stabilized | coarse | usual | 0.00051 | 456 | 608/36 | 100.00 | 0.1653/11.44 | 0/14 | 3.177 | 2.671 | 86.2 |
| stabilized | coarse | usual | 2e-06 | 456 | 608/36 | 100.00 | 0.1653/58.85 | 0/14 | 3.747 | 3.262 | 86.1 |
| stabilized | coarse | usual | 2e-10 | 456 | 608/36 | 100.00 | 0.1653/138.9 | 0/14 | 7.767 | 2.572 | 85.9 |
| stabilized | coarse | large | 0.09 | 456 | 608/36 | 100.00 | 0.1179/20.31 | 0/14 | 4.326 | 1.813 | 86.3 |
| stabilized | coarse | large | 0.00051 | 456 | 608/36 | 100.00 | 0.1221/91.64 | 0/14 | 2.853 | 1.826 | 86.1 |
| stabilized | coarse | large | 2e-06 | 456 | 608/36 | 100.00 | 0.1652/146.2 | 0/14 | 4.207 | 1.897 | 85.5 |
| stabilized | coarse | large | 2e-10 | 456 | 608/0 | 100.00 | 0.1653/– | 0/0 | 3.883 | 1.637 | 86.4 |
| stabilized | default | small | 2e-06 | 2856 | 632/12 | 100.00 | 0.1045/0.1045 | 0/0 | 47.663 | 21.947 | 463.2 |
| stabilized | default | usual | 2e-10 | 2856 | 608/36 | 100.00 | 0.07325/0.105 | 0/0 | 39.808 | 18.604 | 463.4 |
| stabilized | default | large | 0.09 | 2856 | 608/36 | 100.00 | 0.04868/0.07541 | 0/0 | 40.776 | 19.753 | 463.0 |
| stabilized | default | large | 2e-10 | 2856 | 608/0 | 100.00 | 0.07325/– | 0/0 | 39.586 | 23.914 | 463.3 |

## Power and conditioning

Field is the largest absolute complex error divided by the peak.
Residual uses each system’s own units. Power is the largest
passivity violation divided by the total power scale. Loss is
the disagreement between current heating and extinction minus
radiation. Dipole measures the relative difference between leading
electric and magnetic radiation moments and integrated power.
These tests cannot establish accuracy of weak looks. Check optical
cancellation warnings in the JSON lines even when passivity holds.

| basis | load | k₀a | currents | field | residual | power | loss | dipole | nulls | leakage m | alerts |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | small | 0.09 | 456 | 0.01608 | 2.853e-13 | 0 | – | – | 28 | 4.152e-07 | 2 |
| direct | small | 0.00051 | 456 | 0.01611 | 1.246e-08 | 0 | – | – | 28 | 1.314e-11 | 3 |
| direct | usual | 0.09 | 456 | 0.01624 | 3.201e-14 | 0 | – | – | 28 | 3.896e-07 | 2 |
| direct | usual | 0.00051 | 456 | 0.01593 | 5.251e-12 | 0 | – | – | 28 | 1.215e-11 | 2 |
| direct | large | 0.09 | 456 | 0.01038 | 5.443e-16 | 0 | – | – | 28 | 5.639e-10 | 2 |
| direct | large | 0.00051 | 456 | 0.01085 | 5.115e-16 | 0 | – | – | 28 | 3.181e-12 | 2 |
| stabilized | small | 0.09 | 456 | 0.01608 | 1.518e-15 | 0 | 2.111e-06 | 0.007425 | 28 | 4.152e-07 | 2 |
| stabilized | small | 0.00051 | 456 | 0.01611 | 1.098e-15 | 0 | 9.224e-08 | 1.706e-05 | 28 | 1.314e-11 | 1 |
| stabilized | small | 2e-06 | 456 | 0.01603 | 2.623e-15 | 0 | 4.046e-11 | 1.473e-07 | 28 | 1.872e-16 | 2 |
| stabilized | small | 2e-10 | 456 | 0.01593 | 5.512e-15 | 0 | 1.083e-10 | 2.193e-15 | 28 | 1.868e-24 | 2 |
| stabilized | usual | 0.09 | 456 | 0.01624 | 4.2e-15 | 0 | 6.185e-08 | 0.0003303 | 28 | 3.896e-07 | 2 |
| stabilized | usual | 0.00051 | 456 | 0.01593 | 5.61e-15 | 0 | 3.075e-08 | 2.318e-08 | 28 | 1.215e-11 | 1 |
| stabilized | usual | 2e-06 | 456 | 0.01593 | 4.457e-15 | 0 | 3.075e-08 | 3.573e-13 | 28 | 1.868e-16 | 2 |
| stabilized | usual | 2e-10 | 456 | 0.01593 | 4.809e-15 | 0 | 1.409e-06 | 1.722e-15 | 28 | 1.868e-24 | 2 |
| stabilized | large | 0.09 | 456 | 0.01038 | 7.807e-15 | 0 | 1.552e-11 | 0.009915 | 28 | 5.639e-10 | 2 |
| stabilized | large | 0.00051 | 456 | 0.01085 | 2.956e-14 | 0 | 7.081e-08 | 3.208e-07 | 28 | 3.181e-12 | 1 |
| stabilized | large | 2e-06 | 456 | 0.01593 | 1.076e-14 | 0 | 9.535e-08 | 4.936e-12 | 28 | 1.868e-16 | 2 |
| stabilized | large | 2e-10 | 456 | 0.01593 | 5.981e-15 | 0 | 9.535e-08 | 1.1e-15 | 64 | 2.061e-24 | 2 |
| stabilized | small | 2e-06 | 2856 | 0.00843 | 1.158e-14 | 0 | 5.603e-13 | 1.091e-07 | 28 | 1.514e-27 | 1 |
| stabilized | usual | 2e-10 | 2856 | 0.008398 | 1.958e-14 | 0 | 4.71e-07 | 1.703e-15 | 28 | 1.704e-35 | 1 |
| stabilized | large | 0.09 | 2856 | 0.005589 | 1.603e-14 | 0 | 1.022e-12 | 0.009899 | 28 | 4.562e-14 | 1 |
| stabilized | large | 2e-10 | 2856 | 0.008398 | 1.959e-14 | 0 | 1.444e-09 | 1.238e-15 | 64 | 2.403e-35 | 1 |

The coarse stabilized subset has 0 misses
over 3 dB through the floor and 98 below it.
Worst errors are 0.287 and 146.2 dB, respectively.

The default stabilized subset has 0 misses
over 3 dB through the floor and 0 below it.
Worst errors are 0.1045 and 0.105 dB, respectively.

## Repeat with Bash in tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for i in 0 1 4 5 8 9; do
  nice -n 19 python -m checks.sheet_charges "$i" --ordinary || exit
done >results/sheet_controls.jsonl
for i in {0..15}; do
  nice -n 19 python -m checks.sheet_charges "$i" || exit
done >results/sheet_fields.jsonl
python -m checks.sheet_charges_report
```
