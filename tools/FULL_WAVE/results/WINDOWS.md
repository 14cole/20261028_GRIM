# Windows comparison on a single runner

[Windows Server 2022 x64, Actions run 53190674260](https://github.com/14cole/20261028_GRIM/actions/runs/53190674260)
at `3c8bd82f4b79daf75716084603c7772b874aa963`, Python 3.11,
NumPy 2.4.6, SciPy 1.17.1. AMD EPYC 7763 64-Core Processor,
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
same impedance. The other rows are PEC. See [records](windows_sweeps.jsonl)
for options, estimates, warnings and counters. Timings are single samples.

| Setting | Unknowns | Wall s | CPU s | Peak MiB | Residual | Alerts |
|---|---:|---:|---:|---:|---:|---:|
| splitRim-1.5 | 18,372 | 10.575 | 26.156 | 479.0 | 6.165e-06 | 1 |
| sharp-1.5 | 13,401 | 60.085 | 234.734 | 1735.3 | – | – |
| lean-3 | 35,892 | 33.148 | 82.688 | 1181.5 | 4.831e-06 | 1 |
| default-3 | 44,748 | 54.033 | 126.922 | 1512.5 | 5.124e-06 | 1 |
| sharp-3 | 27,060 | 367.015 | 1452.234 | 5995.6 | – | – |
| default-4 | 78,852 | 124.337 | 336.672 | 3129.0 | 6.859e-06 | 2 |
| lean-4 | 57,912 | 79.460 | 204.766 | 2134.4 | 7.979e-06 | 2 |
| skin-1.5 | 36,744 | 23.374 | 63.969 | 753.8 | 1.598e-06 | 1 |
| sharpSkin-1.5 | 26,802 | 314.673 | 1246.859 | 5894.1 | – | – |

* sharp-4 took 2.105 s and 79.6 MiB before stopping. Estimate 12.546 GiB exceeded the 11.456 GiB guard.

## Comparisons with both controls

For each control, the band covers co-polar returns down to 40 dB below
its peak. The weaker returns are scored separately. Complex error is
the largest co-polar field difference divided by the control peak.
Cross is peak cross-polar amplitude. See [all misses](windows_misses.csv)
for every absolute dB error above one, including weak looks. Both
controls are numerical estimates. Agreement cannot certify truth.

| Setting | Control | Band | Within 1 dB % | Over 3 | Worst dB | Weak over 3 | Weak worst dB | Complex | Cross m |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| splitRim-1.5 | original | 716 | 100.000 | 0 | 0.77192 | 0 | 0.89255 | 0.0022581 | 3.2731e-16 |
| splitRim-1.5 | tight | 716 | 100.000 | 0 | 0.88563 | 0 | 0.63166 | 0.002867 | 3.2731e-16 |
| sharp-1.5 | original | 716 | 99.721 | 0 | 1.0674 | 0 | 0.92263 | 0.0047181 | 0.00027246 |
| sharp-1.5 | tight | 716 | 99.581 | 0 | 1.1252 | 0 | 0.73899 | 0.0048715 | 0.00027246 |
| lean-3 | original | 648 | 99.691 | 0 | 1.3078 | 2 | 4.9826 | 0.0039509 | 7.6928e-16 |
| lean-3 | tight | 656 | 99.390 | 0 | 1.5062 | 6 | 5.744 | 0.0034447 | 7.6928e-16 |
| default-3 | original | 648 | 99.383 | 0 | 1.2835 | 2 | 3.3183 | 0.0029306 | 7.9013e-16 |
| default-3 | tight | 656 | 99.390 | 0 | 1.4819 | 6 | 5.7456 | 0.0028143 | 7.9013e-16 |
| sharp-3 | original | 648 | 97.377 | 0 | 2.1712 | 12 | 7.4986 | 0.0056975 | 0.00055263 |
| sharp-3 | tight | 656 | 97.866 | 0 | 2.0914 | 10 | 6.4453 | 0.0060884 | 0.00055263 |
| default-4 | original | 512 | 100.000 | 0 | 0.76724 | 4 | 3.4091 | 0.001435 | 9.8458e-16 |
| default-4 | tight | 514 | 100.000 | 0 | 0.84398 | 0 | 2.829 | 0.0014991 | 9.8458e-16 |
| lean-4 | original | 512 | 99.219 | 0 | 2.7307 | 4 | 4.7722 | 0.0030457 | 1.1293e-15 |
| lean-4 | tight | 514 | 99.611 | 0 | 1.0999 | 8 | 4.7659 | 0.00336 | 1.1293e-15 |
| skin-1.5 | fine | 648 | 100.000 | 0 | 0.73506 | 4 | 5.4694 | 0.0017399 | 1.9398e-16 |
| skin-1.5 | highRim | 646 | 100.000 | 0 | 0.78731 | 2 | 3.1785 | 0.0020986 | 1.9398e-16 |
| sharpSkin-1.5 | fine | 648 | 99.383 | 0 | 1.2201 | 5 | 9.6389 | 0.003006 | 0.00014573 |
| sharpSkin-1.5 | highRim | 646 | 100.000 | 0 | 0.98935 | 2 | 9.1997 | 0.0022784 | 0.00014573 |

Report speed and memory ratios only where the fraction within 1 dB,
worst strong and weak errors, strong and weak counts over 3 dB and
relative complex error all match or improve on Sharp on **both** controls.

| Setting | Compared with | Matched | Wall ratio | Peak ratio |
|---|---|---|---:|---:|
| splitRim-1.5 | sharp-1.5 | Yes | 5.68× | 3.62× |
| lean-3 | sharp-3 | Yes | 11.07× | 5.07× |
| default-3 | sharp-3 | Yes | 6.79× | 3.96× |
| skin-1.5 | sharpSkin-1.5 | Yes | 13.46× | 7.82× |

## Cross-platform repeatability

Differences from the stored Linux grids of the same settings. Last
three columns locate the largest complex field change over all channels.

| Setting | Worst dB | Weak dB | Complex | Change m | Azimuth deg | Channel |
|---|---:|---:|---:|---:|---:|---|
| splitRim-1.5 | 0.000194748 | 0.000124315 | 7.73905e-07 | 1.0416e-06 | 62 | HH |
| sharp-1.5 | 0.00164789 | 0.00168638 | 5.42915e-06 | 9.7924e-06 | 321 | VH |
| lean-3 | 0.000447029 | 0.00177825 | 8.75911e-07 | 1.317e-06 | 211 | VV |
| default-3 | 0.000574654 | 0.00198646 | 1.04701e-06 | 1.576e-06 | 212 | VV |
| sharp-3 | 0.0038445 | 0.0169597 | 6.62237e-06 | 1.4862e-05 | 334 | VH |
| default-4 | 0.000250953 | 0.000972064 | 6.02501e-07 | 1.8425e-06 | 28 | VV |
| lean-4 | 0.000214683 | 0.00159925 | 5.83689e-07 | 1.7853e-06 | 203 | VV |
| skin-1.5 | 0.261219 | 1.84977 | 0.000805984 | 0.00059306 | 119 | VV |
| sharpSkin-1.5 | 0.000101346 | 0.0012224 | 2.71419e-07 | 1.9976e-07 | 174 | VV |

## Repeat

Use the assembly-times job of `.github/workflows/full-wave-windows.yml`.
Replay with `python -m checks.windows_sweeps --first` with the pinned comparison
object available locally. Save just lines starting with `FW_CASE` or
`FW_DATA` from the timing step to `scratch/runner.log` in UTF-8.
To collect a new job, substitute its run number and commit below.
To score the [retained fields](windows_fields.npz) offline, use only the last command.

```sh
python -m checks.windows_report --source scratch/runner.log --run-id 53190674260 --version 3c8bd82f4b79daf75716084603c7772b874aa963
python -m checks.windows_report
```
