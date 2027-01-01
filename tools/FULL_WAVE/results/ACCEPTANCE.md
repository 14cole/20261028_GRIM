# Offline check of the headline comparisons

Rescored 113,584 complex VV and HH samples in 148 comparisons to their original controls. All recorded counts, both maximum errors, percentage within 1 dB and peak-normalized complex error agree. 57 additional comparisons reuse the same fields with a different control. See the [full table](audit_scores.csv), including cross-channel magnitudes where available. A zero in that column for a two-channel record only means that no other channels were supplied.

Run `python -m checks.audit` in `tools/FULL_WAVE`. Only Python and NumPy are needed. It reads the real and imaginary components, takes separate logarithms for test and control amplitudes and checks the saved records before checking these tables. It neither imports the solver nor reruns a simulation. This establishes that the scores follow from the saved fields. Shared physical or numerical errors remain possible.

## Independent geometry controls

Count VV and HH separately. Band starts at −40 dB from each reference peak. The weak set contains all samples below that floor. For logarithms only, clamp each magnitude at 10⁻¹⁵ times peak. ΔF is the largest absolute complex difference relative to the peak. The family and profile examples have series or GHOST controls. First is the initial external implementation, also labeled external for profiles. These multi-run totals describe the archived solver versions. See [family](FAMILY.md) and [profiles](COMPETE.md) for versions, commands, mesh choices, timing and per-body exceptions.

| Group | Method | Runs | Band | ≤1 dB | >3 | Max dB | Weak | Weak >3 | Max weak dB | ΔF |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| family | first | 19 | 27,303 | 27,190 | 5 | 5.6509 | 209 | 16 | 9.4745 | 0.02729 |
| family | auto | 19 | 27,303 | 27,292 | 0 | 2.1566 | 209 | 6 | 7.0568 | 0.01157 |
| profiles | external | 12 | 3,424 | 3,343 | 6 | 4.4431 | 56 | 38 | 16.8072 | 0.1291 |
| profiles | standard | 12 | 3,424 | 3,424 | 0 | 0.8129 | 56 | 2 | 3.1919 | 0.04915 |
| profiles | graded | 12 | 3,424 | 3,424 | 0 | 0.8519 | 56 | 4 | 3.5351 | 0.04072 |
| profiles | general | 6 | 1,707 | 1,703 | 0 | 1.0693 | 33 | 2 | 3.3239 | 0.06307 |

## Metal and impedance finned body

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota with four BLAS and native workers. Wall seconds include meshing and solving 360 monostatic directions. MiB is peak process RSS. Host load varied. Concurrent work included lower-priority volume sweeps and development tests during the later comparator runs. The metal controls are original and tight. The surface impedance controls are fine and highRim. **None is an independent truth.** Each pair uses the same 100 inch geometry and distinct mesh settings. Changes in weak returns can be much larger than the target, even between controls. For individual angles and reruns see [first](MATCHED.md), [revised](REVISED.md), [current](CURRENT.md) and [impedance](LOADED.md).

Show the less favorable score across controls for each statistic. This can combine different controls in one row. For each external default also find the fastest FULL_WAVE setting with at least as high a fraction within 1 dB and no larger worst error, count over 3 dB, weak maximum, weak count over 3 dB or ΔF. Check those six comparisons separately against **both** controls. Settings are chosen after measuring the fields, so this is a retrospective comparison.
See [the retimed public settings](DELIVERY.md) for the final comparison.

See [the single-grid study](INTERMEDIATE.md) for the additional 1.5 GHz meshes.

See [the third pin](SHARP.md) for Sharp.


| Model | GHz | Run | s | MiB | ≤1 dB | >3 | Max dB | Weak >3 | Max weak dB | ΔF |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| metal | 1.5 | first | 42.25 | 1333.8 | 92.04% | 10 | 12.4396 | 0 | 2.9503 | 0.0158 |
| metal | 1.5 | revised | 61.50 | 1771.1 | 99.58% | 0 | 1.1213 | 0 | 0.9180 | 0.004875 |
| metal | 1.5 | sharp | 129.22 | 1754.9 | 99.58% | 0 | 1.1252 | 0 | 0.9209 | 0.004871 |
| metal | 1.5 | default | 10.31 | 678.9 | 99.16% | 0 | 1.4037 | 0 | 1.3083 | 0.005018 |
| metal | 1.5 | lean | 8.12 | 300.4 | 98.32% | 0 | 2.0356 | 2 | 4.1113 | 0.007588 |
| metal | 1.5 | coarse | 3.80 | 263.4 | 89.39% | 8 | 6.6949 | 2 | 3.9632 | 0.02092 |
| metal | 1.5 | checked | 135.42 | 1497.4 | 100.00% | 0 | 0.6218 | 0 | 0.7966 | 0.001851 |
| metal | 1.5 | edge | 31.58 | 439.5 | 99.44% | 0 | 2.1401 | 0 | 1.2247 | 0.004085 |
| metal | 1.5 | splitRim | 36.40 | 546.6 | 100.00% | 0 | 0.8857 | 0 | 0.8926 | 0.002867 |
| metal | 1.5 | short | 42.44 | 655.9 | 100.00% | 0 | 0.6104 | 0 | 0.7491 | 0.001821 |
| metal | 3 | first | 265.92 | 5162.1 | 76.07% | 14 | 8.2499 | 26 | 16.1121 | 0.0123 |
| metal | 3 | revised | 392.99 | 6429.1 | 97.22% | 0 | 2.1706 | 11 | 7.3763 | 0.006089 |
| metal | 3 | sharp | 614.05 | 6331.2 | 97.22% | 0 | 2.1715 | 12 | 7.4816 | 0.006089 |
| metal | 3 | default | 56.66 | 1713.3 | 99.38% | 0 | 1.4818 | 6 | 5.7462 | 0.00293 |
| metal | 3 | lean | 36.19 | 1304.6 | 99.39% | 0 | 1.5062 | 6 | 5.7423 | 0.003951 |
| metal | 3 | coarse | 18.56 | 870.1 | 81.40% | 8 | 6.5469 | 22 | 14.4447 | 0.008195 |
| metal | 3 | checked | 838.22 | 2959.1 | 100.00% | 0 | 0.7791 | 4 | 8.6445 | 0.00184 |
| metal | 4 | first | 761.04 | 10476.9 | 88.72% | 4 | 4.1043 | 51 | 13.2320 | 0.008703 |
| metal | 4 | revised | 1028.03 | 12644.3 | 99.61% | 0 | 1.4852 | 10 | 8.2892 | 0.007548 |
| metal | 4 | sharp | 2156.78 | 12503.3 | 99.61% | 0 | 1.4894 | 9 | 8.4265 | 0.007543 |
| metal | 4 | default | 113.65 | 3245.5 | 100.00% | 0 | 0.8440 | 4 | 3.4091 | 0.001499 |
| metal | 4 | lean | 66.02 | 2477.4 | 99.22% | 0 | 2.7307 | 8 | 4.7729 | 0.00336 |
| metal | 4 | coarse | 32.51 | 1432.3 | 94.16% | 0 | 2.2704 | 40 | 6.9809 | 0.005578 |
| metal | 4 | checked | 1943.78 | 6090.9 | 100.00% | 0 | 0.3275 | 0 | 2.2047 | 0.000934 |
| skin | 1.5 | first | 188.52 | 4438.6 | 91.33% | 4 | 3.6213 | 10 | 11.4602 | 0.008095 |
| skin | 1.5 | revised | 745.70 | 6160.2 | 99.54% | 0 | 1.2226 | 5 | 11.7333 | 0.002983 |
| skin | 1.5 | sharp | 739.01 | 6027.7 | 99.38% | 0 | 1.2201 | 5 | 9.6385 | 0.003006 |
| skin | 1.5 | default | 14.72 | 1068.2 | 96.90% | 0 | 2.0368 | 4 | 7.3996 | 0.004526 |
| skin | 1.5 | rim | 23.85 | 609.6 | 100.00% | 0 | 0.9215 | 10 | 9.0672 | 0.003129 |
| skin | 1.5 | denseRim | 35.91 | 1989.3 | 100.00% | 0 | 0.9215 | 10 | 9.0664 | 0.003129 |
| skin | 1.5 | splitRim | 31.58 | 818.0 | 100.00% | 0 | 0.8172 | 4 | 5.8134 | 0.002191 |
| skin | 1.5 | edge | 60.47 | 964.3 | 100.00% | 0 | 0.5299 | 2 | 3.4103 | 0.00191 |
| skin | 1.5 | short | 79.43 | 1049.5 | 99.69% | 0 | 1.0061 | 2 | 7.1623 | 0.002232 |

Ratios divide external time and memory by the matched FULL_WAVE values. A dash means no setting in the preceding table met all six comparisons for both controls.

| Model | GHz | External | FULL_WAVE | Time | Memory |
|:---|---:|:---|:---|---:|---:|
| metal | 1.5 | first | default | 4.10× | 1.96× |
| metal | 1.5 | revised | splitRim | 1.69× | 3.24× |
| metal | 1.5 | sharp | splitRim | 3.55× | 3.21× |
| metal | 3 | first | lean | 7.35× | 3.96× |
| metal | 3 | revised | lean | 10.86× | 4.93× |
| metal | 3 | sharp | lean | 16.97× | 4.85× |
| metal | 4 | first | coarse | 23.41× | 7.31× |
| metal | 4 | revised | default | 9.05× | 3.90× |
| metal | 4 | sharp | default | 18.98× | 3.85× |
| skin | 1.5 | first | default | 12.80× | 4.16× |
| skin | 1.5 | revised | short | 9.39× | 5.87× |
| skin | 1.5 | sharp | splitRim | 23.40× | 7.37× |

## Larger mesh

The [10 GHz metal check](LARGE_PEC.md) compares two solution methods on the *same* mesh. The largest change is 0.00029 dB in band and 0.0016279 dB below. Agreement in linear algebra gives no bound on the spatial error.

## Rebuild the evidence

Run each linked report’s reproduction steps, retaining the raw fields under `scratch` during collection. For `family_samples.npz` use `python -m checks.audit --collect --write` after both [family runs](FAMILY.md#reproduce). Its numeric arrays are indexed by run, look and channel. The angle pairs are azimuth and elevation in degrees. Reference has VV, HH. Baseline adds a reciprocal cross channel. Auto adds VH and HV. Use `np.load(..., allow_pickle=False)`. To rebuild only these two report files from the retained amplitudes, run `python -m checks.audit --write`.
