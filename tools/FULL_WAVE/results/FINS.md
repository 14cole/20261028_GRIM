# Local sizing on the assembly rocket

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota. The 100 inch body, one frequency at a time, 360 azimuths at zero elevation. Count the VV and HH samples separately. The floor is 40 dB below the larger co-polar peak. Use the finer control in [EDGES.md](EDGES.md) at 1.5 GHz, then the common controls in [ROCKET.md](ROCKET.md) at 3 and 4 GHz. The reference is numerical, with unknown absolute error. All these cases informed the choice of the fin option.

Baseline and Standard are the earlier four-thread runs from ROCKET.md. These use a different solver and a different mesh respectively. The other runs used one native worker and one BLAS thread at reduced priority, sharing the machine with the large impedance run. Compare their errors and memory. Wall time depends on the competing load. MiB is peak process RSS. The full [miss list](fin_misses.csv) includes every discrepancy greater than 1 dB, even below the floor. Column “Interior” gives the largest field at the held interior points relative to the incident field when recorded.

| GHz | Method | Threads | Currents | Wall s | MiB | Through floor | Within 1 dB | >3 | Worst dB | Weak >3 | Weak worst dB | Max ΔF / peak | Interior |
|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | Baseline | 4 | 11,343 | 45.11 | 1300.7 | 716 | 92.18% | 9 | 12.251 | 0 | 2.950 | 0.01489 | — |
| 1.5 | Standard | 4 | 10,248 | 8.16 | 450.1 | 716 | 93.30% | 2 | 4.221 | 0 | 1.802 | 0.01071 | — |
| 1.5 | Fin option | 1 | 14,544 | 110.55 | 393.2 | 716 | 99.44% | 0 | 1.321 | 0 | 1.146 | 0.004359 | 0.02625 |
| 3 | Baseline | 4 | 24,156 | 304.54 | 5169.6 | 648 | 79.48% | 6 | 4.036 | 26 | 13.312 | 0.01095 | — |
| 3 | Standard | 4 | 34,248 | 69.11 | 2940.8 | 648 | 97.84% | 0 | 1.905 | 8 | 9.701 | 0.003479 | — |
| 3 | Global | 1 | 39,708 | 245.83 | 1472.7 | 648 | 98.77% | 0 | 1.519 | 2 | 3.035 | 0.002791 | 0.1085 |
| 3 | Faces | 1 | 52,620 | 409.20 | 2242.1 | 648 | 100.00% | 0 | 0.845 | 2 | 8.686 | 0.003481 | 0.05462 |
| 3 | Rims | 1 | 44,796 | 315.43 | 1745.0 | 648 | 99.69% | 0 | 1.284 | 0 | 2.458 | 0.003077 | 0.1026 |
| 4 | Baseline | 4 | 35,343 | 965.55 | 10417.4 | 512 | 89.84% | 4 | 4.104 | 43 | 13.232 | 0.007741 | — |
| 4 | Standard | 4 | 56,928 | 192.45 | 7461.4 | 512 | 98.05% | 0 | 1.826 | 4 | 3.910 | 0.002692 | — |
| 4 | Global | 1 | 72,216 | 1097.82 | 3138.3 | 512 | 99.61% | 0 | 1.336 | 8 | 3.642 | 0.005112 | 0.2235 |
| 4 | Fin option | 1 | 78,972 | 1869.97 | 3433.0 | 512 | 100.00% | 0 | 0.776 | 4 | 3.078 | 0.001416 | 0.08077 |

Global uses 0.16 wavelength spacing throughout. Faces starts at 0.175 and reduces that target by a factor of 0.55 on opposing faces of thin features. Rims starts at 0.16 and uses 0.42 of the target at sharp creases of these features. Both trials search up to 0.92 target lengths into the metal. The public fin option uses the rim rule with a reach of 1.4 target lengths. The 1.5 GHz trial also specified smaller factor leaves.

At 4 GHz the global change raised an interior warning. The fin option passed that check but still missed four weak samples by more than 3 dB. Neither an interior test nor agreement on strong returns bounds a null. The control itself could be the cause of a discrepancy.

## Planning the opposite-face search

The search limit is measured in target lengths. Plans give the detected area fraction, resulting unknown count and predicted solve memory. They do not assemble or solve a matrix. The broader search keeps both fin faces in the 4 GHz selection.

| GHz | Spacing | Limit | Area | Currents | Estimated GB |
|---:|---:|---:|---:|---:|---:|
| 3 | 0.175 | 0.92 | 24.19% | 52,620 | 8.33 |
| 3 | 0.175 | 1.4 | 24.19% | 52,620 | 8.33 |
| 3 | 0.16 | 1.4 | 24.19% | 59,100 | 10.25 |
| 4 | 0.175 | 0.92 | 8.12% | 66,000 | 5.25 |
| 4 | 0.175 | 1.4 | 24.19% | 78,720 | 6.48 |
| 4 | 0.16 | 1.4 | 24.19% | 103,740 | 9.05 |

## Reproduce in tools/FULL_WAVE

Fetch the comparison source as described in [METHOD.md](../METHOD.md). Generate the baseline, common and standard fields with the first four commands. The checked-in rows use historical implementations for timing. New runs use the current code.

```bash
python -m checks.baseline_suite
python -m checks.rocket_suite run ref >results/rocket_reference.jsonl
python -m checks.rocket_suite run standard >results/rocket_standard.jsonl
python -m checks.rocket_suite score results/rocket_standard.jsonl >results/standard_agreement.jsonl
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 15 python -m checks.edge_trial control >scratch/control-1.5.log
nice -n 15 python -m checks.measure rocket 1.5 --options '{"threads":1,"fin_refine":true,"algorithm":"axial","leaf_size":512}' --save scratch/profile-rocket-1.5.npy --compare scratch/edge-control-rocket-1.5.npy >results/profile_1.5.jsonl
nice -n 15 python -m checks.edge_trial size --ghz 3 --algorithm axial >results/edge_3.jsonl
nice -n 15 python -m checks.thin_trial face55 faces .55 --ghz 3 --algorithm axial --control ref >results/thin_3.jsonl
nice -n 15 python -m checks.thin_trial rim42s rims .42 --spacing .16 --ghz 3 --algorithm axial --control ref >results/rim_3.jsonl
nice -n 15 python -m checks.edge_trial size --ghz 4 --algorithm axial >results/edge_4.jsonl
nice -n 15 python -m checks.measure rocket 4 --options '{"threads":1,"fin_refine":true,"algorithm":"axial"}' --save scratch/fins-rocket-4.npy --compare scratch/ref-rocket-4.npy >results/fins_4.jsonl
for ghz in 3 4; do
  python -m checks.thin_trial face55 faces .55 --ghz "$ghz" --plan
  python -m checks.thin_trial face55x faces .55 --limit 1.4 --ghz "$ghz" --plan
  python -m checks.thin_trial face55s faces .55 --spacing .16 --limit 1.4 --ghz "$ghz" --plan
done >results/thin_plans.jsonl
python -m checks.fin_report --score
```

Use `python -m checks.fin_report` alone to rebuild the table from the archived scores.
