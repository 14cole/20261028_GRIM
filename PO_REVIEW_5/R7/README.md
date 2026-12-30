# R7 · Can a sheet replace these solid fins?

**The zero-thickness approximation changed 362 of 2,592 levels by more than 3 dB. Among the 2,378 samples that passed both reference screens, 281 exceeded 3 dB and 254 did so for every mesh and equation pairing.**

[Every level and signed difference](levels.csv) · [By shape and polarization](summary.csv) · [By depth](depth.csv) · [Costs](costs.csv) · [Analysis](compare.py)

| Fin set | 3 GHz | 5 GHz |
|---|---|---|
| One | [Levels and differences](one_3.png) | [Levels and differences](one_5.png) |
| Swept pair | [Levels and differences](pair_3.png) | [Levels and differences](pair_5.png) |
| Four swept | [Levels and differences](four_3.png) | [Levels and differences](four_5.png) |

## Comparison

Codex built both whole-conductor numerical references outside GRIM. This tests the effect of changing the **physical model**. Both use direct full-wave electric field integral equations (EFIE) for their nominal values. No fields from PO or GHOST enter the score. The earlier [Round 4 sheet](../../PO_REVIEW_4/R2/REFERENCE.md) has zero thickness and a conducting T junction. The [solid reference](../R1/README.md) has parallel side faces 5.221 mm apart, end and tip faces, and a complete root perimeter around an opening in the body. The sheets and solids share a 60 mm long, 40 mm diameter PEC cylinder, the same blade placements, axial root and tip coordinates, and nominal spans. At 3 and 5 GHz the thickness corresponds to 0.052 and 0.087 free-space wavelengths.

The n = 4 sheet meshes have 3,872 triangles on one fin and 4,128 on the pair and four-fin cases. The solid meshes have 4,064, 4,704 and 4,704 triangles, respectively. The code checks the actual cylinder triangles to 11 decimal places in meters. Of the sheet cylinder's 3,744 triangles, only the buried 32 per blade disappear. Every other body triangle is identical. The nominal solid tip lies 0.1711 mm closer to the axis because the span is measured from the root chord instead of the cylinder tangent. An extra one-fin test isolates this small difference in tip placement.

For each geometry and frequency we retain 72 azimuths, 0° through 355° in steps of 5° from +x toward +y, elevations 0°, 15° and 35° above the waterline, VV and HH. A look's depth is relative to the solid peak of its azimuth cut at that elevation and polarization. All signed differences here are sheet minus solid in dB. A miss exceeds 3 dB in magnitude. A joint screen requires ≤0.5 dB spread in each reference family separately. The sheet supplies four EFIE grids (n = 3 and 4 with two diagonal choices). The solid supplies six solutions (EFIE and CFIE on n = 3 with both diagonals and n = 4 standard). The two extra solid checks on n = 4 reversed stay outside that fixed screen. Numerical spreads cannot detect all shared errors. Absolute uncertainty remains unknown.

## Results

Each row covers 432 samples. The two right columns give the screened samples with discrepancies over 3 dB for the nominal pair and for all 24 comparisons.

| Shape · GHz | VV over 3 / 216 | HH over 3 / 216 | Screened | Nominal over 3 | Every pair over 3 |
|---|---:|---:|---:|---:|---:|
| One · 3 | 0 | 2 | 404 | 2 | 2 |
| One · 5 | 35 | 27 | 374 | 29 | 24 |
| Pair · 3 | 0 | 12 | 414 | 4 | 4 |
| Pair · 5 | 52 | 62 | 390 | 90 | 76 |
| Four · 3 | 28 | 92 | 432 | 120 | 112 |
| Four · 5 | 8 | 44 | 364 | 36 | 36 |

In the two swept cases outside the single-fin pilot, the standard sheet missed 298/1,728. On the joint screen it missed 250/1,600 and 228 of those exceeded 3 dB on every pairing. The four-fin geometry had fewer misses at 5 GHz than 3 GHz. The pair had more. Geometry and angle matter even with identical thickness and frequency.

| Depth | Samples | Over 3 dB | Screened | Screened over 3 | Every pair over 3 among screened |
|---|---:|---:|---:|---:|---:|
| 0 to <10 dB | 2,323 | 197 | 2,185 | 168 | 156 |
| 10 to <20 dB | 239 | 137 | 189 | 109 | 94 |
| 20 to <30 dB | 30 | 28 | 4 | 4 | 4 |

| Case · GHz | Az / el / pol | Sheet dBsm | Solid dBsm | Δ dB | Depth dB | Spread sheet / solid dB |
|---|---|---:|---:|---:|---:|---:|
| Four · 3 | 305° / 0° HH | −24.650 | −18.678 | −5.972 | 1.152 | 0.259 / 0.241 |
| One · 5 | 40° / 35° HH | −54.522 | −40.144 | −14.377 | 14.273 | 0.335 / 0.339 |
| Pair · 5 | 340° / 35° VV | −34.559 | −42.859 | +8.299 | 20.316 | 0.123 / 0.307 |
| Pair · 5 | 165° / 35° VV | −36.202 | −52.513 | +16.311 | 29.970 | 0.174 / 1.286 |

The last row fails the solid screen. The 24 differences on that sample still range from +15.006 to +16.466 dB. The first row illustrates that large discrepancies also occur near a peak.

![One fin at 5 GHz](one_5.png)

## Tip placement and scope

The [additional calculation](adjusted.py) shortens a single sheet to match the outermost radius of the solid at its tip. The root stays centered on the same cylinder. Mesh connectivity and all axial coordinates stay fixed. This control tests the sensitivity to that 0.1711 mm radial offset.

Matching the tip [recovered one sample and spoiled six](tip_depth.csv) over the two frequencies at n = 4. The miss count rose from 2 to 6 at 3 GHz and from 62 to 63 at 5 GHz. At 5 GHz, 40° / 35° HH the shortened sheet gives −54.483 dBsm instead of −54.522, still −14.338 dB below the solid. The original length difference does not explain this discrepancy.

A weak null was more sensitive to the outer radius. At 3 GHz, 105° / 0° HH, the n = 4 sheet rose from −46.231 to −43.235 dBsm, +2.996 dB. The nominal solid is −46.765 dBsm, 27.134 dB down, and the six solid calculations span 3.569 dB. This sample fails the screen. At n = 3 the largest sheet-only changes at 3 and 5 GHz were 2.947 and 0.717 dB, respectively. Their n = 4 counterparts were 2.996 and 0.639 dB.

Use a finite-thickness reference for these parts. The test changes the current path around the perimeter, the tip, the side faces and the exposed area of the cylinder together. There is no separate attribution of each change and no established cutoff thickness for other geometries.

## Cost and reproduction

The nominal n = 4 sheet solves used 5,800 or 6,168 unknowns and took 33.5–43.1 elapsed seconds per geometry and frequency, up to 2,383.1 MiB peak process memory. The solid solves used 6,096 or 7,056 unknowns, 23.1–156.8 seconds and up to 2,671.9 MiB. They include the second equation and exploit symmetry on the pair and four-fin targets. Those different methods and shared-host conditions prevent inferring the incremental cost of thickness alone.

The four matched-tip control solves added 72.83 CPU and 88.61 elapsed seconds. Their peak process memory reached 2,104.8 MiB. The control uses the same EFIE as the original sheet. Its own mesh sensitivity is available from n = 3 and 4, separately from the original joint screen.

Run `bash PO_REVIEW_5/R7/run.sh` from the review root on Linux with the [R1 dependencies](../R1/README.md). This uses the saved whole-conductor fields from Round 4 and this round and rebuilds the matched-tip control. The script changes the external sheet fixture only within the control process. Recompute only tables and plots with `python -B PO_REVIEW_5/R7/compare.py`.
