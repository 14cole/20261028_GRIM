# R6 · PO and the existing GHOST option on the finite fins

**The option recovered 333 misses over 3 dB but lost 366 screened samples, helping the single fin at both frequencies and worsening the four-fin case at both.**

[All levels and signed differences](levels.csv) · [Overall](totals.csv) · [By shape and polarization](summary.csv) · [Depth](depth.csv) · [Timing and solver messages](timing.csv)

| Case | GHz | Screened | PO misses | Option misses | Gained / lost | Azimuth cuts |
|---|---:|---:|---:|---:|---:|---|
| One fin | 3 | 404 | 121 | 94 | 84 / 57 | [VV and HH](tab_one_3.png) |
| One fin | 5 | 376 | 133 | 94 | 71 / 32 | [VV and HH](tab_one_5.png) |
| Pair | 3 | 414 | 80 | 164 | 30 / 114 | [VV and HH](tab_pair_3.png) |
| Pair | 5 | 390 | 184 | 144 | 68 / 28 | [VV and HH](tab_pair_5.png) |
| Four | 3 | 432 | 112 | 120 | 44 / 52 | [VV and HH](tab_four_3.png) |
| Four | 5 | 364 | 104 | 151 | 36 / 83 | [VV and HH](tab_four_5.png) |

[The driver](tab.py) calls the normal mesh estimator at the [submitted PO revision](https://github.com/14cole/20261028_GRIM/tree/47475c6356cc33a910cb4a419c90cafe2df011e0), through the same STL import, automatic bounces, both frequencies together and saved GRIM fields. The one-worker setting limits execution only. Each STL is the full n = 4 external PEC surface in meters. All cuts use the [R1 shapes](../R1), 4,064 triangles for one rectangular fin and 4,704 for two swept wings or four fins, azimuths 0° through 355° by 5°, elevations 0°, 15° and 35°, VV and HH. The reference is Codex's external 3D whole-conductor EFIE at n = 4, with a six-solution range of at most 0.5 dB for the screened comparisons. This range cannot bound shared error.

The option replaces the bare-body contribution. Both tab settings estimate the extra return from fins. Neither uses the external full-wave coupled solver. The estimator explicitly flagged the small electrical size at 3 GHz, from 0.60 to 0.89 wavelengths. These are connection test pieces. Their errors cannot establish an error rate or trend for full-size vehicles.

## Results

Using trial minus nominal in dB, a miss exceeds 3 dB in magnitude. Screened VV misses rose from 346 to 375 of 1,173. HH rose from 388 to 392 of 1,207. The option was outside 3 dB against every one of the six reference solves on 723 screened samples, compared with 686 for PO. On all 2,592 samples PO missed 885 and the option 920. The numbers of misses in successive 10 dB depth bands were 693 → 750 of 2,323, 162 → 142 of 239 and 30 → 28 of 30. The depth is below the nominal azimuth peak at the same shape, frequency, elevation and polarization.

| GHz · case · az / el / pol | EFIE dBsm | PO dBsm | Δ dB | Option dBsm | Δ dB | Depth dB | Spread dB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5 · four · 30° / 35° HH | −31.924 | −48.452 | −16.528 | −32.173 | −0.249 | 10.173 | 0.378 |
| 3 · pair · 280° / 35° HH | −28.479 | −29.905 | −1.427 | −38.008 | −9.530 | 7.646 | 0.358 |
| 3 · one · 95° / 35° HH | −30.150 | −31.999 | −1.849 | −61.409 | −31.259 | 6.860 | 0.929 |

The third row failed the reference screen, but all six disagree with the option by at least 30.38 dB. Opposite outcomes on the two swept cases argue against a rule based only on frequency or fin count. No implementation defect is inferred from these absolute errors.

![Swept pair at 3 GHz](tab_pair_3.png)

## Cost and reproduction

Three complete two-frequency runs used 37.49 CPU seconds with PO and 53.90 with the option, an extra 16.42 seconds. Elapsed totals were 84.06 and 122.68 seconds on a shared four-core host. Peak process RSS was 155.1 and 192.0 MiB. Timings include reading STL and writing GRIM. They exclude Python startup and generating STL.

Run `bash PO_REVIEW_5/R6/run.sh` from the review root on Linux with Git, the application's Python environment, pandas and Matplotlib 3.7+. The script obtains 47475c63 by hash if needed, exports to scratch, runs the two tab paths and compares the resulting complex fields against the archived R1 solves. Run `python -B PO_REVIEW_5/R6/evaluate.py` for analysis alone. The NPZ amplitude axes are azimuth, elevation, frequency and polarization.
