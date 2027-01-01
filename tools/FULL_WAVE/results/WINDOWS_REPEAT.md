# Windows reverse order trial

[Windows Server 2022 x64, Actions run 53193476887](https://github.com/14cole/20261028_GRIM/actions/runs/53193476887)
at `b3f0a336d9b076f9d671d9ae00270e705078c477`, Python 3.11,
NumPy 2.4.6, SciPy 1.17.1. INTEL(R) XEON(R) PLATINUM 8573C,
4 logical CPUs, 15.99 GiB,
4 threads. Each row is one fresh process on this runner.
Wall and process seconds include mesh preparation, assembly, solve and
evaluation. Peak is process peak working set. Only the external skin
timer includes its NumPy file export. All returned public grids
round-trip through `RcsGrid.load` after timing.

The same 100 in GRIM assembly, 360 one-degree looks at elevation zero.
Suffix in GHz. Sharp is the dense solver at
`852b41e3eb7cfc5d68d114abf6c00bdba8b81469`. See [SHARP](SHARP.md),
[CURRENT](CURRENT.md), [LOADED](LOADED.md) and [INTERMEDIATE](INTERMEDIATE.md)
for the controls and exact settings. Skin and sharpSkin have the
same impedance. The other rows are PEC. See [records](windows_repeat_sweeps.jsonl)
for options, estimates, warnings and counters. Timings are single samples.

| Setting | Unknowns | Wall s | CPU s | Peak MiB | Residual | Alerts |
|---|---:|---:|---:|---:|---:|---:|
| sharpSkin-1.5 | 26,802 | 183.303 | 724.531 | 6047.6 | – | – |
| skin-1.5 | 36,744 | 21.432 | 49.703 | 750.7 | 1.516e-06 | 1 |
| lean-4 | 57,912 | 73.878 | 150.516 | 2126.7 | 6.714e-06 | 2 |
| default-4 | 78,852 | 110.902 | 243.000 | 3113.2 | 6.555e-06 | 2 |
| sharp-3 | 27,060 | 223.405 | 882.703 | 6146.3 | – | – |
| default-3 | 44,748 | 48.551 | 92.719 | 1505.3 | 4.821e-06 | 1 |
| lean-3 | 35,892 | 31.103 | 63.797 | 1175.6 | 4.179e-06 | 1 |
| sharp-1.5 | 13,401 | 38.447 | 149.391 | 1748.6 | – | – |
| splitRim-1.5 | 18,372 | 9.495 | 20.047 | 476.5 | 4.394e-06 | 1 |

* sharp-4 took 2.342 s and 80.2 MiB before stopping. Estimate 12.546 GiB exceeded the 12.443 GiB guard.

## Comparisons with both controls

For each control, the band covers co-polar returns down to 40 dB below
its peak. The weaker returns are scored separately. Complex error is
the largest co-polar field difference divided by the control peak.
Cross is peak cross-polar amplitude. See [all misses](windows_repeat_misses.csv)
for every absolute dB error above one, including weak looks. Both
controls are numerical estimates. Agreement cannot certify truth.

| Setting | Control | Band | Within 1 dB % | Over 3 | Worst dB | Weak over 3 | Weak worst dB | Complex | Cross m |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sharpSkin-1.5 | fine | 648 | 99.383 | 0 | 1.2201 | 5 | 9.6385 | 0.003006 | 0.00014575 |
| sharpSkin-1.5 | highRim | 646 | 100.000 | 0 | 0.98931 | 2 | 9.2007 | 0.0022784 | 0.00014575 |
| skin-1.5 | fine | 648 | 100.000 | 0 | 0.735 | 4 | 5.4691 | 0.0017401 | 1.9261e-16 |
| skin-1.5 | highRim | 646 | 100.000 | 0 | 0.78725 | 2 | 3.1794 | 0.0020986 | 1.9261e-16 |
| lean-4 | original | 512 | 99.219 | 0 | 2.7308 | 4 | 4.7728 | 0.0030458 | 1.1334e-15 |
| lean-4 | tight | 514 | 99.611 | 0 | 1.0998 | 8 | 4.7664 | 0.00336 | 1.1334e-15 |
| default-4 | original | 512 | 100.000 | 0 | 0.76718 | 4 | 3.4091 | 0.0014352 | 9.7149e-16 |
| default-4 | tight | 514 | 100.000 | 0 | 0.84392 | 0 | 2.8289 | 0.001499 | 9.7149e-16 |
| sharp-3 | original | 648 | 97.222 | 0 | 2.1715 | 12 | 7.4816 | 0.005698 | 0.00055205 |
| sharp-3 | tight | 656 | 97.866 | 0 | 2.0917 | 10 | 6.4421 | 0.006089 | 0.00055205 |
| default-3 | original | 648 | 99.383 | 0 | 1.2833 | 2 | 3.3193 | 0.0029305 | 7.9628e-16 |
| default-3 | tight | 656 | 99.390 | 0 | 1.4817 | 6 | 5.7461 | 0.0028143 | 7.9628e-16 |
| lean-3 | original | 648 | 99.691 | 0 | 1.3078 | 2 | 4.9833 | 0.0039509 | 7.4914e-16 |
| lean-3 | tight | 656 | 99.390 | 0 | 1.5062 | 6 | 5.7422 | 0.0034449 | 7.4914e-16 |
| sharp-1.5 | original | 716 | 99.721 | 0 | 1.068 | 0 | 0.92095 | 0.0047177 | 0.00027111 |
| sharp-1.5 | tight | 716 | 99.581 | 0 | 1.1252 | 0 | 0.73799 | 0.0048711 | 0.00027111 |
| splitRim-1.5 | original | 716 | 100.000 | 0 | 0.77187 | 0 | 0.89259 | 0.0022579 | 3.2747e-16 |
| splitRim-1.5 | tight | 716 | 100.000 | 0 | 0.88571 | 0 | 0.63177 | 0.0028669 | 3.2747e-16 |

Report speed and memory ratios only where the fraction within 1 dB,
worst strong and weak errors, strong and weak counts over 3 dB and
relative complex error all match or improve on Sharp on **both** controls.

| Setting | Compared with | Matched | Wall ratio | Peak ratio |
|---|---|---|---:|---:|
| skin-1.5 | sharpSkin-1.5 | Yes | 8.55× | 8.06× |
| default-3 | sharp-3 | Yes | 4.60× | 4.08× |
| lean-3 | sharp-3 | Yes | 7.18× | 5.23× |
| splitRim-1.5 | sharp-1.5 | Yes | 4.05× | 3.67× |

## Cross-platform repeatability

Differences from the stored Linux grids of the same settings. Last
three columns locate the largest complex field change over all channels.

| Setting | Worst dB | Weak dB | Complex | Change m | Azimuth deg | Channel |
|---|---:|---:|---:|---:|---:|---|
| sharpSkin-1.5 | 2.91323e-13 | 3.55271e-13 | 8.14741e-16 | 5.9965e-16 | 123 | VV |
| skin-1.5 | 0.261275 | 1.84907 | 0.00080615 | 0.00059318 | 119 | VV |
| lean-4 | 0.000173 | 0.000802735 | 3.73621e-07 | 1.1428e-06 | 257 | HH |
| default-4 | 0.000203197 | 0.00112206 | 4.36395e-07 | 1.3345e-06 | 195 | VV |
| sharp-3 | 1.91847e-13 | 4.9738e-13 | 9.61953e-16 | 1.4457e-15 | 137 | HH |
| default-3 | 0.000231373 | 0.00103013 | 8.43874e-07 | 1.2703e-06 | 199 | VV |
| lean-3 | 0.000196442 | 0.00152925 | 4.92194e-07 | 7.4006e-07 | 201 | VV |
| sharp-1.5 | 9.23706e-14 | 3.55271e-14 | 1.00294e-15 | 1.3473e-15 | 241 | VV |
| splitRim-1.5 | 5.78584e-05 | 1.78311e-05 | 1.61269e-07 | 2.1705e-07 | 80 | VV |

## Repeat

Use the assembly-times job of `.github/workflows/full-wave-windows.yml`.
Replay with `python -m checks.windows_sweeps` with the pinned comparison
object available locally. Save just lines starting with `FW_CASE` or
`FW_DATA` from the timing step to `scratch/runner.log` in UTF-8.
To collect a new job, substitute its run number and commit below.
To score the [retained fields](windows_repeat_fields.npz) offline, use only the last command.

```sh
python -m checks.windows_report --repeat --source scratch/runner.log --run-id 53193476887 --version b3f0a336d9b076f9d671d9ae00270e705078c477
python -m checks.windows_report --repeat
```
