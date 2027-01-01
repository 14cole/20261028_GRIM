# Metal contacts in a shuffled STL

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker on a shared four-core quota. Use 43 mm cubical blocks, an offset origin, rigid rotations and deterministic face permutations with randomly reversed normals. Blocked stores consecutive outward shells. Shuffled mixes anonymous triangles. Labeled mixes the triangles and retains a block label per cell. Each label here denotes the same metal. The geometric reference is the rectangular envelope of each assembly.

| Name | Counts along x, y, z | Additional geometry |
|:---|:---|:---|
| pair | 2 × 1 × 1 | – |
| long | 6 × 1 × 1 | – |
| brick | 3 × 2 × 2 | – |
| fan | 2 × 1 × 1 | Divide one side of a shared face into four triangles |
| opposite | 2 × 1 × 1 | Opposite face diagonals |
| partition | 5 × 1 × 1 | Alternate both changes |
| shell | 3 × 3 × 3 | Remove the central cube, leaving a sealed cavity |

Invalid cases touch only at a point or line, lack an exterior triangle or contain a duplicated flap extending beyond the metal. Require one closed component with relative area and volume errors below 1e−9 on valid cases. Run four seeds per input. Odd seeds rotate the assembly. In the discovery sweep the transform is drawn after the permutation and can vary between modes. The paired experiment below holds it fixed. Times sum the geometry calls in each group. Peak resident MiB includes earlier tests in that process. [Original geometry](order_initial.jsonl), [revised geometry](order_fixed.jsonl).

| Stage | Mode | Valid | Refused valid | Wrong accepted | Invalid | Refused invalid | Max area error | Max volume error | s | MiB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| initial | blocked | 28 | 0 | 4 | 20 | 20 | 0.11111 | 0.037037 | 10.7673 | 73.0 |
| initial | shuffled | 28 | 28 | 0 | 20 | 20 | – | – | 0.1918 | 61.3 |
| initial | labeled | 28 | 0 | 4 | 20 | 20 | 0.11111 | 0.037037 | 10.6835 | 72.9 |
| fixed | blocked | 28 | 0 | 0 | 20 | 20 | 4.4409e-16 | 8.8818e-16 | 11.8796 | 73.0 |
| fixed | shuffled | 28 | 0 | 0 | 20 | 20 | 3.3307e-16 | 8.8818e-16 | 0.8295 | 64.2 |
| fixed | labeled | 28 | 0 | 0 | 20 | 20 | 3.3307e-16 | 8.8818e-16 | 17.8221 | 73.3 |

## Complex fields

Use a 0.83 GHz sweep at 24 azimuths, elevations 11° and 38°, all four channels, minimum 320. Remesh the assembly and a single rectangular box independently. The box uses the same solver and can have its own error. The two times are complete solves including input preparation. Use the peak of all control channels at this frequency, a −40 dB floor and a numerical log floor at −300 dB. Complex is the largest absolute difference divided by that peak. [Original](order_field_initial.jsonl), [revised](order_field_fixed.jsonl), [all samples](order_errors.csv).

| Stage | Case | Mode | Seed | DOF | s | Box s | MiB | Alerts | ≤1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak dB | Complex |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| initial | shell | blocked | 816 | 624 | 2.3307 | 0.3209 | 73.1 | 1 | 100.00% | 0 | 0.1463 | 32 | 0 | 0.0000 | 0.0067751 |
| initial | shell | blocked | 817 | 624 | 1.6482 | 0.3661 | 76.2 | 1 | 100.00% | 0 | 0.3007 | 0 | 0 | 0.0000 | 0.006754 |
| fixed | shell | blocked | 816 | 696 | 3.3220 | 0.5702 | 73.5 | 1 | 100.00% | 0 | 0.0899 | 32 | 0 | 0.0000 | 0.0033257 |
| fixed | shell | blocked | 817 | 696 | 2.3084 | 0.6985 | 76.6 | 1 | 100.00% | 0 | 0.1827 | 0 | 0 | 0.0000 | 0.0045492 |
| fixed | pair | shuffled | 816 | 576 | 0.4647 | 0.4262 | 67.6 | 1 | 100.00% | 0 | 0.0126 | 16 | 0 | 0.0000 | 0.000823 |
| fixed | pair | shuffled | 817 | 720 | 0.6336 | 0.6235 | 71.6 | 1 | 100.00% | 0 | 0.0217 | 10 | 0 | 0.0224 | 0.0017032 |
| fixed | long | shuffled | 816 | 1008 | 0.4634 | 0.4544 | 71.6 | 1 | 100.00% | 0 | 0.0544 | 16 | 0 | 0.0000 | 0.001026 |
| fixed | long | shuffled | 817 | 960 | 0.7658 | 0.7292 | 73.8 | 1 | 100.00% | 0 | 0.1232 | 0 | 0 | 0.0000 | 0.0014518 |
| fixed | brick | shuffled | 816 | 576 | 0.3429 | 0.6108 | 73.8 | 1 | 100.00% | 0 | 0.0132 | 16 | 0 | 0.0000 | 0.0013309 |
| fixed | brick | shuffled | 817 | 720 | 0.4585 | 0.4655 | 73.8 | 1 | 100.00% | 0 | 0.0767 | 0 | 0 | 0.0000 | 0.001464 |
| fixed | fan | shuffled | 816 | 576 | 0.9103 | 0.5078 | 73.8 | 1 | 100.00% | 0 | 0.0126 | 16 | 0 | 0.0000 | 0.000823 |
| fixed | fan | shuffled | 817 | 720 | 0.3883 | 0.3272 | 73.8 | 1 | 100.00% | 0 | 0.0434 | 8 | 0 | 0.0477 | 0.0030526 |
| fixed | opposite | shuffled | 816 | 576 | 0.2814 | 0.2596 | 73.8 | 1 | 100.00% | 0 | 0.0126 | 16 | 0 | 0.0000 | 0.000823 |
| fixed | opposite | shuffled | 817 | 720 | 0.7454 | 0.5894 | 73.8 | 1 | 100.00% | 0 | 0.0217 | 10 | 0 | 0.0224 | 0.0017032 |
| fixed | partition | shuffled | 816 | 792 | 0.5758 | 0.5611 | 73.8 | 1 | 100.00% | 0 | 0.1927 | 18 | 0 | 0.6261 | 0.0021158 |
| fixed | partition | shuffled | 817 | 792 | 0.4151 | 0.7284 | 73.8 | 1 | 100.00% | 0 | 0.1169 | 3 | 0 | 0.2780 | 0.003226 |
| fixed | shell | shuffled | 816 | 696 | 0.3140 | 0.6673 | 73.8 | 1 | 100.00% | 0 | 0.0899 | 32 | 0 | 0.0000 | 0.0033257 |
| fixed | shell | shuffled | 817 | 696 | 0.5464 | 0.6851 | 73.8 | 1 | 100.00% | 0 | 0.4888 | 2 | 0 | 0.4966 | 0.0049801 |

## Same rigid transforms, paired

For each seed require an identical single-box reference for all input orders. Compare shuffled and labeled solutions to the blocked one. Give worst dB differences in band and below, and maximum absolute change in meters. The final columns compare all three solutions against the independently meshed box. [Fields and resource use](order_paired.jsonl).

| Case | Seed | Shuffled dB | Weak | Labeled dB | Weak | ΔF m | Box dB | Box weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| pair | 817 | 5.786e-14 | 0 | 0.015853 | 0 | 3.323e-05 | 0.02177 | 0 |
| pair | 819 | 4.6288e-14 | 3.5198e-13 | 0.015963 | 0.023624 | 3.0581e-05 | 0.02072 | 0.036471 |
| opposite | 817 | 0.018333 | 0 | 0.016872 | 0 | 5.4376e-05 | 0.02177 | 0 |
| opposite | 819 | 2.9894e-14 | 1.2922e-13 | 0.015963 | 0.023624 | 3.0581e-05 | 0.02072 | 0.036471 |
| partition | 817 | 0.10807 | 0 | 0.11427 | 0 | 0.00021352 | 0.23176 | 0 |
| partition | 819 | 0.57172 | 0.14706 | 0.64184 | 0.16138 | 0.00018629 | 0.81226 | 0.17679 |
| brick | 817 | 0.016115 | 0 | 0.089404 | 0 | 0.00011197 | 0.15606 | 0 |
| brick | 819 | 0.13704 | 0.031014 | 0.14439 | 0.058796 | 0.00025082 | 0.17848 | 0.048344 |
| shell | 817 | 0.19066 | 0 | 0.28156 | 0 | 0.00040706 | 0.2294 | 0 |
| shell | 819 | 0.43834 | 5.5536 | 1.0796 | 3.7854 | 0.00049763 | 0.61855 | 10.056 |

## Same rigid transforms, canonical

For each seed require an identical single-box reference for all input orders. Compare shuffled and labeled solutions to the blocked one. Give worst dB differences in band and below, and maximum absolute change in meters. The final columns compare all three solutions against the independently meshed box. [Fields and resource use](order_canonical.jsonl).

| Case | Seed | Shuffled dB | Weak | Labeled dB | Weak | ΔF m | Box dB | Box weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| pair | 817 | 0.02177 | 0 | 0.02177 | 0 | 6.2182e-05 | 0.02177 | 0 |
| pair | 819 | 0.02072 | 0.021098 | 0.02072 | 0.021098 | 6.099e-05 | 0.02072 | 0.021098 |
| opposite | 817 | 1.7165e-13 | 0 | 1.7165e-13 | 0 | 5.7743e-17 | 0.02177 | 0 |
| opposite | 819 | 4.1466e-14 | 1.2536e-13 | 4.1466e-14 | 1.2536e-13 | 1.1686e-17 | 1.4079e-13 | 7.0203e-13 |
| partition | 817 | 1.3886e-13 | 0 | 1.3886e-13 | 0 | 1.1136e-16 | 0.12837 | 0 |
| partition | 819 | 1.0318e-13 | 6.3838e-13 | 1.0318e-13 | 6.3838e-13 | 8.3555e-17 | 0.24054 | 0.029897 |
| brick | 817 | 3.838e-13 | 0 | 3.838e-13 | 0 | 1.7389e-16 | 0.060497 | 0 |
| brick | 819 | 0.12761 | 0.024561 | 0.12761 | 0.024561 | 0.00014948 | 0.17848 | 0.042224 |
| shell | 817 | 0.36453 | 0 | 0.36453 | 0 | 0.00022286 | 0.36117 | 0 |
| shell | 819 | 0.34775 | 3.7604 | 0.34775 | 3.7604 | 0.00015507 | 0.66024 | 4.4962 |

## Same rigid transforms, external

For each seed require an identical single-box reference for all input orders. Compare shuffled and labeled solutions to the blocked one. Give worst dB differences in band and below, and maximum absolute change in meters. The final columns compare all three solutions against the independently meshed box. [Fields and resource use](order_external.jsonl).

| Case | Seed | Shuffled dB | Weak | Labeled dB | Weak | ΔF m | Box dB | Box weak dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| pair | 817 | 0 | 0 | 0 | 0 | 0 | 0.003437 | 0 |
| pair | 819 | 0 | 0 | 0 | 0 | 0 | 0.02072 | 0.021098 |
| opposite | 817 | 0 | 0 | 0 | 0 | 0 | 0.003437 | 0 |
| opposite | 819 | 0 | 0 | 0 | 0 | 0 | 0.02072 | 0.021098 |
| partition | 817 | 0 | 0 | 0 | 0 | 0 | 0.10498 | 0 |
| partition | 819 | 0 | 0 | 0 | 0 | 0 | 0.21392 | 0.022752 |
| brick | 817 | 0 | 0 | 0 | 0 | 0 | 0.028717 | 0 |
| brick | 819 | 0 | 0 | 0 | 0 | 0 | 0.17848 | 0.023261 |
| shell | 817 | 0 | 0 | 0 | 0 | 0 | 0.17663 | 0 |
| shell | 819 | 0 | 0 | 0 | 0 | 0 | 0.43216 | 5.1675 |

## Repeat in tools/FULL_WAVE

Use `5a9ed17` for initial and field_initial. Use `cf17bca` for fixed, field_fixed and paired. Canonical at `a129bc6` sorts joined triangles and removes artificial PEC seams. External also determines the alignment after contact recovery. Restore records to the same paths after changing revisions. Each invocation gets a new process.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for mode in shuffled blocked labeled; do
  nice -n 19 python -m checks.ordering "$mode" || exit
done >results/order_initial.jsonl
for mode in shuffled blocked labeled; do
  nice -n 19 python -m checks.ordering "$mode" || exit
done >results/order_fixed.jsonl
(
  nice -n 19 python -m checks.ordering blocked shell --fields --seeds 816 817 || exit
) >results/order_field_initial.jsonl
(
  nice -n 19 python -m checks.ordering blocked shell --fields --seeds 816 817 || exit
  nice -n 19 python -m checks.ordering shuffled pair long brick fan opposite partition shell --fields --seeds 816 817 || exit
) >results/order_field_fixed.jsonl
for mode in blocked shuffled labeled; do
  nice -n 19 python -m checks.ordering "$mode" pair opposite partition brick shell --same-rotation --fields --seeds 817 819 || exit
done >results/order_paired.jsonl
for mode in blocked shuffled labeled; do
  nice -n 19 python -m checks.ordering "$mode" pair opposite partition brick shell --same-rotation --fields --seeds 817 819 || exit
done >results/order_canonical.jsonl
for mode in blocked shuffled labeled; do
  nice -n 19 python -m checks.ordering "$mode" pair opposite partition brick shell --same-rotation --fields --seeds 817 819 || exit
done >results/order_external.jsonl
python -m checks.ordering_report --canonical --external
~~~
