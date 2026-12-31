# Independent meridian controls

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 thread per process. The divided control and a short unit test overlapped part of the first sequence. The fine runs shared the four-core host with a large sweep, geometry checks and short benchmark jobs. Their timings include scheduling delays. Each row compares complex VV and HH fields on the same polar angles with a common peak. The two weak columns include samples more than 40 dB below the reference peak. The 3-D solver used a polygonal approximation and detected its rotational symmetry.

## Reference stability

GHOST used its own meridian formulation and the analytic profile. Compare the coarser meridian run with the finer one. Seconds cover the finer call. Peak memory includes both calls in the same process. These differences test the reference discretization. They cannot bound systematic errors.

| Target | GHz | Coarse to fine | s | MiB | Worst dB | Weak worst dB | Complex / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|
| duct | 2.4 | 16 to 32 | 11.33 | 852.4 | 0.0172 | 0.0000 | 0.0007492 |
| fin | 1.7 | 16 to 32 | 5.40 | 144.0 | 0.0181 | 0.1461 | 0.0001009 |
| layer | 1.2 | 16 to 32 | 14.35 | 242.4 | 0.0054 | 0.0000 | 0.0007445 |
| cap | 1.2 | 16 to 32 | 6.65 | 119.5 | 0.0607 | 0.0000 | 0.00258 |
| thin | 1.4 | 16 to 32 | 13.58 | 160.6 | 0.0245 | 0.0000 | 0.0001352 |
| opaque | 1.4 | 16 to 32 | 4.27 | 154.8 | 0.0484 | 0.0000 | 0.001974 |
| inductive | 1.4 | 16 to 32 | 4.58 | 179.2 | 0.0585 | 0.0000 | 0.004067 |
| capacitive | 1.4 | 16 to 32 | 11.89 | 424.4 | 0.0261 | 0.0000 | 0.001249 |
| divided | 1.2 | 16 to 32 | 14.18 | 220.7 | 0.0323 | 0.0000 | 0.001788 |

## FULL_WAVE versus GHOST

| Target | Profile | Currents | s | MiB | Scored | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 dB | Weak worst dB | Complex / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| duct | standard | 13392 | 4.49 | 251.1 | 146 | 100.00% | 0 | 0.6988 | 0 | 0 | 0.0000 | 0.007747 |
| fin | standard | 13824 | 4.75 | 257.6 | 133 | 100.00% | 0 | 0.6921 | 13 | 2 | 3.5700 | 0.002506 |
| layer | standard | 19440 | 10.22 | 310.5 | 146 | 100.00% | 0 | 0.0263 | 0 | 0 | 0.0000 | 0.003539 |
| cap | standard | 11808 | 4.06 | 208.3 | 146 | 100.00% | 0 | 0.0178 | 0 | 0 | 0.0000 | 0.002447 |
| thin | standard | 27648 | 22.18 | 465.6 | 146 | 100.00% | 0 | 0.2172 | 0 | 0 | 0.0000 | 0.0009574 |
| opaque | standard | 17280 | 3.09 | 280.3 | 146 | 100.00% | 0 | 0.1040 | 0 | 0 | 0.0000 | 0.003575 |
| inductive | standard | 17280 | 3.15 | 281.0 | 146 | 100.00% | 0 | 0.1523 | 0 | 0 | 0.0000 | 0.01302 |
| capacitive | standard | 17280 | 3.47 | 280.1 | 146 | 100.00% | 0 | 0.8766 | 0 | 0 | 0.0000 | 0.02224 |
| divided | standard | 21672 | 10.64 | 337.6 | 146 | 100.00% | 0 | 0.0654 | 0 | 0 | 0.0000 | 0.004201 |
| fin | fine | 18576 | 64.15 | 328.7 | 133 | 100.00% | 0 | 0.5027 | 13 | 0 | 2.3145 | 0.001888 |
| capacitive | fine | 24624 | 40.80 | 425.6 | 146 | 100.00% | 0 | 0.4679 | 0 | 0 | 0.0000 | 0.01199 |
| duct | fine | 18144 | 31.33 | 319.5 | 146 | 100.00% | 0 | 0.3723 | 0 | 0 | 0.0000 | 0.005143 |
| layer | fine | 26568 | 166.78 | 457.5 | 146 | 100.00% | 0 | 0.0227 | 0 | 0 | 0.0000 | 0.002696 |
| cap | fine | 16344 | 26.09 | 272.3 | 146 | 100.00% | 0 | 0.0148 | 0 | 0 | 0.0000 | 0.002145 |
| divided | fine | 31176 | 98.50 | 526.0 | 146 | 100.00% | 0 | 0.0396 | 0 | 0 | 0.0000 | 0.004058 |
| thin | fine | 37152 | 179.11 | 657.4 | 146 | 100.00% | 0 | 0.1995 | 0 | 0 | 0.0000 | 0.001224 |
| opaque | fine | 24624 | 27.23 | 425.4 | 146 | 100.00% | 0 | 0.0654 | 0 | 0 | 0.0000 | 0.002977 |
| inductive | fine | 24624 | 28.41 | 424.0 | 146 | 100.00% | 0 | 0.1066 | 0 | 0 | 0.0000 | 0.009207 |

Every difference over 1 dB, signed as FULL_WAVE minus GHOST, and any refusals follow.

* fin (standard), 62.5° from +z, HH, +1.0226 dB, complex difference 0.0003352 m (weak)
* fin (standard), 87.5° from +z, VV, +3.5700 dB, complex difference 3.275e-05 m (weak)
* fin (standard), 90° from +z, VV, +1.9377 dB, complex difference 3.24e-05 m (weak)
* fin (standard), 92.5° from +z, VV, +3.5692 dB, complex difference 3.274e-05 m (weak)
* fin (standard), 117.5° from +z, HH, +1.0221 dB, complex difference 0.0003351 m (weak)
* fin (fine), 87.5° from +z, VV, +2.3145 dB, complex difference 1.978e-05 m (weak)
* fin (fine), 90° from +z, VV, +1.1914 dB, complex difference 1.947e-05 m (weak)
* fin (fine), 92.5° from +z, VV, +2.3145 dB, complex difference 1.978e-05 m (weak)

GHOST rejected the additional two-dielectric partition without a conductor. The divided case has a metal core, two distinct surrounding materials and an annular interface. The cap ends at the rim. The layer surrounds the whole metal can. The thin case has no core. See `checks/ghost_compare.py` for dimensions and constitutive values.

Reproduce with the thread limits from the README set to one. Run both commands for each target named in the first table, substituting its name for NAME. The last command uses saved records.

~~~text
python -m checks.ghost_compare NAME --prepare
python -m checks.ghost_compare NAME --options '{"threads":1}'
python -m checks.ghost_compare NAME --options '{"threads":1,"quality":"fine"}'
python -m checks.meridian_report results/ghost_standard.jsonl results/ghost_fine.jsonl
~~~
