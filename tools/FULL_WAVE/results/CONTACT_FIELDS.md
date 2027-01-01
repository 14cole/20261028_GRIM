# Does partial contact recovery preserve the computed field?

Use [the box assemblies](NONMATCHING.md) at 0.83 GHz in two oblique orientations. The input modes are ordered anonymous solids, labeled shuffled faces, and anonymous shuffled faces, in that order. Randomly reverse the winding in both shuffles. Report recovered triangle counts before remeshing and the number of distinct bitwise geometry digests after ignoring labels. This test does not require the same triangulation when one solid covers another.

Linux x64 on AMD EPYC 9V74 80-Core Processor, one low-priority worker on a shared four-core quota. Table seconds sum three complete calls to the standalone solver. MiB includes earlier tests in the same process. Sample all four fields at 24 azimuths in 15° steps starting at zero, elevations 11° and 38°. Calculate maximum changes from the ordered solution at each seed, in meters and dB on either side of −40 dB relative to the peak over all 192 samples. The floor in the logarithm is −300 dB. This is an input permutation check only. The deliberately low minimum of 320 is a coarse setting. Read the [alerts and all fields](contact_fields_raw.jsonl), including for the narrow notch.

| Geometry | Seed | CAD triangles after joining | Digests | DOF | s | MiB | Alerts | Max ΔF m | Band dB | Weak dB |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| buried | 209 | 128, 128, 108 | 3 | 744 | 2.9451 | 74.35 | 3 | 1.49027e-16 | 6.67315e-13 | 6.16591e-12 |
| buried | 211 | 128, 128, 108 | 3 | 744 | 2.5052 | 74.35 | 3 | 1.61841e-16 | 8.55358e-13 | 1.3761e-12 |
| edge-union | 209 | 66, 66, 66 | 3 | 552 | 2.8544 | 78.30 | 3 | 1.4493e-16 | 7.90749e-14 | 0 |
| edge-union | 211 | 66, 66, 66 | 2 | 570 | 2.6294 | 78.62 | 3 | 1.29071e-16 | 4.82164e-14 | 1.62007e-13 |
| edge-touch | 209 | 42, 42, 42 | 2 | 561 | 2.2652 | 78.62 | 3 | 1.03504e-16 | 7.32889e-14 | 0 |
| edge-touch | 211 | 42, 42, 42 | 1 | 549 | 2.4596 | 78.62 | 3 | 0 | 0 | 0 |
| corner-union | 209 | 96, 96, 96 | 3 | 576 | 3.9681 | 87.11 | 3 | 2.45229e-16 | 2.68083e-13 | 0 |
| corner-union | 211 | 96, 96, 96 | 2 | 576 | 4.2397 | 87.12 | 3 | 2.22628e-16 | 6.68279e-13 | 1.10801e-12 |
| duplicate-side | 209 | 50, 50, 50 | 2 | 579 | 2.8820 | 87.12 | 3 | 0 | 0 | 0 |
| duplicate-side | 211 | 50, 50, 50 | 2 | 561 | 2.4814 | 87.12 | 3 | 8.05659e-16 | 1.18998e-12 | 0 |
| stair | 209 | 72, 72, 72 | 1 | 570 | 5.6953 | 87.12 | 3 | 0 | 0 | 0 |
| stair | 211 | 72, 72, 72 | 1 | 600 | 3.4020 | 87.12 | 3 | 0 | 0 | 0 |
| notch | 209 | 84, 84, 84 | 3 | 1101 | 9.6493 | 93.83 | 3 | 2.80167e-16 | 3.14371e-13 | 4.24304e-13 |
| notch | 211 | 84, 84, 84 | 2 | 1167 | 12.7320 | 95.97 | 3 | 2.36763e-16 | 2.21795e-13 | 0 |
| three-at-line | 209 | 78, 78, 78 | 3 | 573 | 3.9993 | 95.97 | 3 | 2.09787e-16 | 1.77436e-13 | 0 |
| three-at-line | 211 | 78, 78, 78 | 2 | 579 | 2.9404 | 95.97 | 3 | 4.92024e-16 | 5.65096e-13 | 0 |

## Repeat in tools/FULL_WAVE

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.contact_fields >results/contact_fields_raw.jsonl
python -m checks.contact_fields_report
~~~
