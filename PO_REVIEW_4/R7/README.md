# R7 · Wider cylinder with three unevenly spaced fins

**On this held-out body, 820 of 821 screened levels stayed within 0.5 dB of the nominal 3D reference, and the only discrepancy over 3 dB across all 864 samples occurred where the references span 7.35 dB.**

[3 GHz levels](cut_three_3.png) · [5 GHz levels](cut_three_5.png) · [3 GHz modes](orders_three_3.png) · [5 GHz modes](orders_three_5.png) · [All signed differences](levels.csv) · [By polarization](summary.csv) · [Depth](depth.csv) · [Mode sensitivity](modes.csv) · [Costs](resources.csv)

Codex built the [geometry variation](irregular.py), [3D whole-body reference](../R2/REFERENCE.md) and [external coupling trial](../R2) outside GRIM. This uses the same c7edff98 GHOST operators as R2. No coefficients or mode settings were adjusted on this body. The radius increases from 20 to 30 mm at the same length of 60 mm. Three identical swept PEC sheets start at 0°, 90° and 210° around z. The unequal spacings remove cyclic symmetry. All roots extend from 0 to 20 mm in z. The tips lie 20 mm farther out and span −15 to −4 mm in z.

At both 3 and 5 GHz use azimuths 0° to 355° every 5° from +x toward +y, elevations 0°, 15°, 35° up from the waterline, VV and HH. The nominal n = 4 reference has 4,128 triangles, 6,168 unknowns and two independent current combinations per junction edge. The screen keeps the original ≤0.5 dB spread across n = 3 (2,304 triangles) and n = 4 with both choices of diagonal. The coupled calculation retains 80 GHOST meridian elements, eight azimuthal pulses per signed mode, 384 fin triangles, 24 root edges and a 552-unknown reduced system. The primary cap remains 48. The blocked control sets all root flux coefficients to zero with field coupling active. All dB differences use test minus whole-body EFIE. Depth is relative to the peak of the corresponding reference azimuth cut.

## Results before follow-up

| GHz and pol | Screened / 216 | Blocked over 3 dB | Coupled over 3 dB | Coupled over 0.5 dB, all | Absolute error increased |
|---|---:|---:|---:|---:|---:|
| 3 HH | 190 | 69 | 1 | 5 | 5 |
| 3 VV | 204 | 74 | 0 | 5 | 3 |
| 5 HH | 213 | 5 | 0 | 4 | 19 |
| 5 VV | 214 | 51 | 0 | 0 | 1 |

* Compared with blocking root current, the coupled solve recovered 198 of 199 misses and lost zero. All 158 screened misses were recovered. Miss counts by successive 10 dB bands were 138 → 0 of 779, 53 → 0 of 77, 7 → 0 of seven and 1 → 1 of one. Of the 821 screened looks, 806 were within 0.5 dB of **all four** reference solutions. Only one of the eight samples more than 20 dB down passed the numerical screen.
* The relative L2 difference in the complex field versus the nominal reference was 1.42% at 3 GHz and 0.96% at 5 GHz. Differences in the individual root fluxes were 8.36% and 7.71%. Moving from 48 to 64 orders changed levels by up to 0.093 and 0.022 dB. At order 48, doubling the meridian elements and using the explicit jump with scaled pulses changed levels by up to 0.377 and 0.391 dB. The latter test **increased** the number of screened discrepancies over 0.5 dB from one to four at 5 GHz.

| Look | Whole EFIE dBsm | Blocked dBsm | Coupled dBsm | Coupled Δ dB | Below peak dB | Spread dB |
|---|---:|---:|---:|---:|---:|---:|
| 3 GHz, 0° / 15° HH | −50.528 | −22.001 | −47.409 | +3.119 | 34.616 | 7.351 |
| 5 GHz, 250° / 35° HH | −40.482 | −37.667 | −41.087 | −0.605 | 16.252 | 0.487 |

![Held-out 3 GHz patterns](cut_three_3.png)
![Held-out 5 GHz patterns](cut_three_5.png)

## Two finer grids after the test

[3 GHz follow-up](followup_three_3.png) · [5 GHz follow-up](followup_three_5.png)

Both examples prompted a further solve with 6,480 whole-body triangles and 9,690 unknowns (n = 5, both diagonals), plus the corresponding 600 fin triangles and 100 meridian elements through order 48. These extra grids leave the original pass rule and counts unchanged. In the follow-up plots the difference curves still use the original reference. The CSV also gives direct differences against both new grids.

At 3 GHz, 0° / 15° HH the two finer whole-conductor levels are −48.901 and −46.860 dBsm. The finer coupled result is −48.131 dBsm, +0.769 and −1.271 dB relative to them. The 2.040 dB diagonal spread still prevents a firm verdict at the original null.

At 5 GHz, 250° / 35° HH the two finer whole-conductor levels are −40.713 and −40.740 dBsm. The new coupled result is −41.135 dBsm, −0.422 and −0.395 dB relative to them. All 821 originally screened looks are within 0.422 dB against **both** n = 5 grids when the coupled mesh is refined as well. This follow-up cannot erase the original −0.605 dB miss or prove absolute accuracy. The solver and reference share triangle operators and both still use EFIE.

## Cost and reproduction

On the shared four-core host with one worker, the primary n = 4 coupled sweeps through 64 took 23.74 and 27.14 seconds at 3 and 5 GHz, respectively, including the blocked control and intermediate orders. Peak process RSS was 604.4 MiB. The corresponding nominal full solves took 34.48 and 32.94 seconds, peaking at 2,398.3 MiB. The n = 5 coupled sweeps took 40.7 and 45.0 seconds at up to 1,042.4 MiB. Each n = 5 full solve took 101.5–102.6 seconds at up to 5,816.8 MiB. Costs exclude file output and plotting.

Run `bash PO_REVIEW_4/R7/run.sh` in the review checkout with the [R2 dependencies](../R2/REFERENCE.md). Rebuild the tables and figures alone with `python -B PO_REVIEW_4/R7/evaluate.py`. The script changes the external R2 fixture in the review process only. The same settings were used for the 3 GHz and 5 GHz comparisons. Finer-grid comparisons are additional diagnostics, outside the original sample selection.
