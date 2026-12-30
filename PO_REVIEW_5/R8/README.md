# R8 · Held-out cylinder with three thinner swept fins

**Keeping the R2 coupling and reference screen fixed, the mixed solver came within 0.5 dB of nominal whole-body EFIE on all 729 screened looks and within 0.5 dB of all six reference solutions on 708.**

[All 864 signed comparisons](levels.csv) · [Blocked-root baseline](totals.csv) · [By cut](summary.csv) · [Depth](depth.csv) · [PO baseline](tab/totals.csv) · [Tab cuts](tab/summary.csv) · [Tab depth](tab/depth.csv) · [Current and cost](diagnostics.csv) · [Tab cost](tab/timing.csv)

| GHz | Root control, VV and HH | Mode check, VV and HH | Tab, VV and HH |
|---|---|---|---|
| 3 | [Blocked and connected](root_three_3.png) | [16 and 32](coupled_three_3.png) | [PO and PO with GHOST](tab_three_3.png) |
| 5 | [Blocked and connected](root_three_5.png) | [16 and 32](coupled_three_5.png) | [PO and PO with GHOST](tab_three_5.png) |

## Test fixed before scoring

The [new target](target.py) changes the radius from 20 to 30 mm, uses three equally spaced blades starting at 17° and halves each opening angle from 15° to 7.5°. The cylinder still spans z = −30 to +30 mm. The solid PEC fins at 17°, 137° and 257° have parallel sides 3.924 mm apart, 20 mm span past the root chord, root z = 0 to 20 mm and tip z = −15 to −4 mm. Each buried strip is removed. The geometry remains small and rotationally symmetric. At 3 GHz the PO estimator flags an electrical length of 0.86 wavelengths.

Codex built the [whole-conductor reference](../R1) and [mixed exterior solver](../R2) outside GRIM. Neither is a measurement. Both use the same triangular fin geometry. Whole-body n = 3 and n = 4 have 2,664 and 4,704 triangles, respectively, with 3,996 and 7,056 unknowns. The mixed run at n = 4 keeps 1,920 triangles, 2,928 local unknowns, 60 shared root edges and 38 meridian elements. Both ring seams, at −2.5 and +22.5 mm, have one extra wall row. The final modal limit is 32. The control enforces zero normal current through the fin root at the same limit. It leaves both ring seams connected.

For each of 3 and 5 GHz, take 72 azimuths from 0° to 355° by 5°, from +x toward +y, elevations 0°, 15° and 35° up from the waterline, VV and HH. Count symmetry repeats. Use n = 4 whole EFIE as nominal. Keep samples with a range ≤0.5 dB across electric and combined field equations on the n = 4 grid, n = 3 and n = 3 with reversed diagonals. The additional reversed n = 4 pair leaves both the screened count and the count agreeing with every reference unchanged. Plots mark rejected samples with crosses. All differences use trial minus nominal and depth below the nominal azimuth peak at the same frequency, elevation and polarization. A miss exceeds 3 dB in magnitude.

## Screened samples

| GHz · pol | Kept / 216 | PO misses | PO with GHOST | Root blocked | Root connected | Largest connected error, dB |
|---|---:|---:|---:|---:|---:|---:|
| 3 · VV | 216 | 84 | 75 | 27 | 0 | 0.028 |
| 3 · HH | 117 | 60 | 45 | 18 | 0 | 0.051 |
| 5 · VV | 210 | 18 | 18 | 66 | 0 | 0.142 |
| 5 · HH | 186 | 54 | 32 | 81 | 0 | 0.373 |

Releasing the root constraint recovered **192 screened looks**, 93 VV and 99 HH. On all looks the gain was 264. There were no 3 dB losses. Six absolute errors grew, all ending below 0.029 dB. Against the nominal field, all 864 coupled samples stayed within 0.407 dB. The reference varies by up to 3.080 dB. Six unscreened looks disagree with at least one primary reference by more than 3 dB, all HH, 10–20 dB down. No numerical spread here bounds absolute physical error.

[The submitted tab paths](run_tab.py) use the [R6 driver](../R6/tab.py), automatic bounces and the n = 4 exterior through STL at 47475c63. On the holdout, selecting the GHOST option gained 112 screened looks and lost 66, giving 216 → 170 misses. That net improvement reverses the aggregate direction in R6. Across all 864 samples the option recovered 129 and lost 75. The external coupled calculation had 170 fewer screened misses than the GHOST option. This comparison tests method limits on small targets. There is no evidence for the same gain on a full vehicle.

| Depth / scope | Samples | PO >3 | Option >3 | Blocked >3 | Connected >3 |
|---|---:|---:|---:|---:|---:|
| 0 to <10 dB / all | 792 | 264 | 207 | 207 | 0 |
| 10 to <20 dB / all | 72 | 51 | 54 | 57 | 0 |
| 0 to <10 dB / screened | 708 | 210 | 164 | 186 | 0 |
| 10 to <20 dB / screened | 21 | 6 | 6 | 6 | 0 |

| GHz · az / el / pol | Method | Trial dBsm | EFIE dBsm | Δ dB | Depth dB | Range dB |
|---|---|---:|---:|---:|---:|---:|
| 3 · 135° / 35° VV | Blocked | −34.607 | −27.912 | −6.696 | 8.459 | 0.055 |
| 3 · 135° / 35° VV | Connected | −27.926 | −27.912 | −0.014 | 8.459 | 0.055 |
| 5 · 125° / 35° HH | Blocked | −24.361 | −37.129 | +12.768 | 10.064 | 0.433 |
| 5 · 125° / 35° HH | Connected | −37.470 | −37.129 | −0.341 | 10.064 | 0.433 |
| 5 · 270° / 35° HH | Connected | −37.033 | −36.660 | −0.373 | 9.595 | 0.292 |
| 5 · 75° / 35° HH | Connected | −42.501 | −42.907 | +0.406 | 15.842 | 2.849 |
| 3 · 265° / 35° HH | PO | −29.772 | −19.529 | −10.243 | 1.403 | 0.433 |
| 3 · 265° / 35° HH | Option | −25.089 | −19.529 | −5.560 | 1.403 | 0.433 |
| 5 · 190° / 35° VV | PO | −34.680 | −30.730 | −3.950 | 6.301 | 0.392 |
| 5 · 190° / 35° VV | Option | −40.347 | −30.730 | −9.617 | 6.301 | 0.392 |

![Three swept fins at 5 GHz](root_three_5.png)

## Independent checks and resources

* The [dense and cyclic checks](rotation.csv) on a 1,152-triangle n = 2 mesh at 3 GHz differ by at most 1.56 × 10⁻¹¹ dB, with relative L2 differences below 2.2 × 10⁻¹³ for fields and 6.2 × 10⁻¹³ for root coefficients. All cyclic orders are retained.
* The [three equivalent azimuths](symmetry.csv) in each of 288 groups should give the same level. Maximum within-group ranges are 2.5 × 10⁻¹¹ dB or less for whole EFIE and below 3.8 × 10⁻⁹ dB for the mixed calculation. The tab reaches 0.1545 dB in PO and 0.3360 dB with the option. This accounts for counts that are not multiples of three. The source of the tab asymmetry remains open.
* At 3 and 5 GHz the mixed field has relative L2 discrepancies of 0.34% and 0.93% against n = 4 whole EFIE. Root discrepancies are 4.68% and 2.24% versus EFIE, 21.68% and 13.22% versus CFIE. The two reference equations differ at the root by 16.96% and 11.88% relative to EFIE. The field is much better established than the local current.
* Changing the retained limit from 16 to 32 moved levels by at most 0.0211 dB at 3 GHz and 0.0077 dB at 5 GHz. Root discrepancies varied nonmonotonically. Relative reduced-system residuals at 32 stayed below 7 × 10⁻¹⁵. The estimated 1-norm condition numbers reached 5.40 × 10⁴ in the band and 2.40 × 10⁵ on the end pieces.

| Both frequencies | CPU s | Sum of wall s | Peak process MiB |
|---|---:|---:|---:|
| PO | 12.55 | 12.56 | 142.3 |
| PO with GHOST | 17.07 | 17.09 | 186.1 |
| Mixed, including root and seam controls | 78.64 | 92.52 | 806.2 |
| Threefold whole surface, both equations, nominal grid | 54.00 | 69.31 | 1,258.8 |

The mixed calculation used 61.57 more CPU seconds and 620.1 MiB more peak memory than the tab option. It also used 24.63 more CPU seconds than the cyclic reference while saving 452.6 MiB at peak. Single-thread runs on a shared Linux machine include different checks and I/O. Timing excludes startup. The mixed run includes the order 8, 16 and 24 solves. The whole reference uses threefold symmetry. These times do not establish a general speed advantage.

Run `bash PO_REVIEW_5/R8/run.sh` from the review checkout with the dependencies of [R1](../R1) and [R6](../R6). Use `python -B PO_REVIEW_5/R8/evaluate.py` to rebuild tables and plots from the stored complex arrays. The root_zero array blocks the root, while the separate blocked array cuts the ring seams. Only root_zero is used for the blocked column here. The main tables use blocked as baseline and the tab subdirectory uses PO.
