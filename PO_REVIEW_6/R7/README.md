# R7 · A 96 × 8 inch rocket at 3, 5 and 10 GHz

**Both tab settings missed 20 of 52 numerically stable oblique samples at 3 GHz, and no oblique samples passed the full stability test at 5 or 10 GHz.**

[Every level and signed error](levels.csv) · [All cuts](all_cuts.csv) · [First check](primary_cuts.csv) · [Extra meshes](extra_cuts.csv) · [All checks](strict_cuts.csv) · [Same looks at all three frequencies](common_cuts.csv) · [Depth and sensitivity](sensitivity.csv) · [Solver cost](timing.csv) · [Tab cost](tab.csv)

## The test

Codex built the [external comparison](long.py) using the [coupled four-sector solver](../R6) and unmodified GHOST operators. The two application runs use the 596312f7 estimator and a 14,752-triangle connected STL. The mixed solver here is a candidate reference. The whole-vehicle double-equation check on [smaller bodies](../R5) does not establish accuracy at this size. There is no independent full-size 3-D solution, measurement or bound on physical error.

The axis follows +z from the tail disk to the tip. The 10 inch aft taper expands from two-thirds to the full 4 inch radius. The cylinder ends at 72 inches and a 24 inch tangent ogive closes the nose. Four solid fins, centered at 12°, 102°, 192° and 282°, each replace a 3.75° strip of skin between 2 and 8 inches from the tail. Each tip is 5 mm thick, spans axial positions 16.93 to 93.13 mm and extends 76.2 mm radially past the middle root chord. The fin meshes share current elements with the taper. All surfaces are perfectly conducting. The azimuths run from +x toward +y, 0° to 355° by 5°, elevations −60°, 0° and +60° from the waterline, VV and HH. Each frequency has 432 samples with fourfold repeats.

Grid n uses 16n circumferential intervals, 5n on the taper, 31n on the cylinder and 12n on the ogive. The band contains the roots plus one row of wall at each end. Grids 2, 3, 4 and 5 have 848, 1,696, 3,136 and 4,896 band triangles and 1,304, 2,592, 4,768 and 7,424 unknowns, respectively. Keep orders −24 through +24 at 3 and 5 GHz and −40 through +40 at 10 GHz.

**Nominal** means grid 4 throughout. Its peak on each azimuth cut defines depth. All dB differences subtract nominal unless explicitly compared with grid 5. A look passes if the maximum minus minimum of the comparison levels is at most 0.5 dB. The first test includes grids 2–4 and grid 4 with eight fewer orders per side. The second adds reversed grid 3 diagonals and grid 5. The final test also doubles the meridian subdivision parameter on the two round end pieces alone at grid 4, and at grid 3 for 10 GHz. The triangular band and seams stay fixed for those additional solves. Neither tab output enters selection.

| GHz | First → extra → final passes | PO / option misses over 3 dB, final | Levels and signed differences |
|---|---:|---:|---|
| 3 | 232 → 208 → 196 | 20 / 20 | [Tab](app_long_3.png) · [Grids](grid_long_3.png) · [Refinement](extra_long_3.png) · [Meridian](meridian_long_3.png) |
| 5 | 144 → 144 → 144 | 0 / 0 | [Tab](app_long_5.png) · [Grids](grid_long_5.png) · [Refinement](extra_long_5.png) · [Meridian](meridian_long_5.png) |
| 10 | 124 → 120 → 116 | 0 / 0 | [Tab](app_long_10.png) · [Grids](grid_long_10.png) · [Refinement](extra_long_10.png) · [Meridian](meridian_long_10.png) |

The tab and meridian plots mark the final failures with crosses. The grids and refinement plots mark the corresponding earlier tests. In the CSV files, `screened`, `screened6` and `screen_all` identify the stages, respectively. The first test is the one used in [totals](totals.csv). All final passes are less than 10 dB down.

## Does PO improve with frequency?

Only 116 directions and polarizations pass at all three frequencies. Every one is broadside. Both methods stay inside 3 dB on all 116. Median absolute differences at 3, 5 and 10 GHz are 0.233, 0.121 and 0.289 dB for PO, and 0.087, 0.115 and 0.514 dB with the option. There is no monotonic improvement in PO on those common samples. This cannot answer the off-broadside question.

At 3 GHz the remaining 52 final passes are oblique. Each tab setting misses 12/28 HH and 8/24 VV against nominal. Switching the option on gains and loses zero looks under the 3 dB rule, with absolute differences increasing on 60 of all 196 final passes at 3 GHz. All 20 PO misses exceed 3 dB against every control. Twelve option misses do so. The other eight depend on which control is chosen.

| GHz · az / el / pol | Grid 4 dBsm | PO dBsm (Δ dB) | Option dBsm (Δ dB) | Depth / full range, dB |
|---|---:|---:|---:|---:|
| 3 · 125° / +60° VV | −26.770 | −36.107 (−9.337) | −54.327 (−27.556) | 3.772 / 0.424 |
| 5 · 135° / 0° HH | +15.390 | +14.930 (−0.460) | +14.945 (−0.445) | 0.027 / 0.149 |
| 10 · 65° / 0° HH | +16.976 | +17.541 (+0.565) | +17.923 (+0.947) | 2.552 / 0.411 |
| 10 · 115° / +60° VV, unstable | −3.855 | −34.990 (−31.134) | −33.830 (−29.974) | 0.000 / 59.635 |

Counting all levels without screening gives 188 / 160, 196 / 144 and 256 / 256 PO / option differences over 3 dB at 3, 5 and 10 GHz. Substituting grid 5 gives 188 / 172, 216 / 164 and 280 / 280. The [depth table](sensitivity.csv) keeps the weak levels. For instance, at 10 GHz in the 10–20 dB band, PO differs by over 3 dB on 4/24 against grid 4 and 24/24 against grid 5. Treat those as disagreements between calculations.

## Which numerical change matters?

| GHz | Max change at lower mode limit, dB | Grid 4 → 5 median / max absolute dB | Finer end pieces only, median / max absolute dB | Finer end pieces over 0.5 dB |
|---|---:|---:|---:|---:|
| 3 | 0.0012 | 0.041 / 1.003 | 0.070 / 1.759 | 16 |
| 5 | 0.0034 | 0.195 / 7.605 | 0.370 / 9.671 | 172 |
| 10 | 0.0467 | 4.522 / 28.215 | 3.937 / 54.476 | 284 |

Mode changes are rounded upward. At the unstable 10 GHz example the end-piece refinement alone moved −3.855 to −58.331 dBsm (−54.476 dB). Grid 5 gave −11.864. At grid 3 the 10 GHz end-piece refinement had a median absolute effect of 7.935 dB. Thus the fixed fin mesh can coexist with large errors from longitudinal discretization. Grid 5 also has a longest band edge of 0.546 wavelengths at 10 GHz. Refining only the body cannot demonstrate convergence of that band. I would refine the meridian and band independently before judging the tab on the oblique cuts.

## Cost

PO and the option each ran all three frequencies together, requiring 8.75 → 220.95 CPU seconds, 24.89 → 598.60 elapsed seconds and 199 → 2,018 MiB peak. Across all 1,296 raw levels the option gained 128 within 3 dB and lost 48. These raw counts depend on an unstable reference. Grid 4 took 68.95, 69.98 and 82.03 CPU seconds with a largest peak of 1,666 MiB. Grid 5 took 151.44, 131.92 and 179.55 CPU seconds, with a largest peak of 3,432 MiB. Doubling the grid 4 end-piece subdivision took 117.14, 119.22 and 153.02 CPU seconds with a largest peak of 3,227 MiB.

The grid 5 peak at 5 GHz was 3.60 decimal GB, about 9.5% above the [R6 planning value](../R6/capacity.csv) of 3.285 GB. The 32 and 64 GB projections need headroom and a check on actual hardware. Linux, single-threaded runs under variable load.

Run `bash PO_REVIEW_6/R7/run.sh` from the review checkout with Git, g++, GRIM and GHOST requirements, SciPy, pandas and Matplotlib 3.7+. Use `python -B PO_REVIEW_6/R7/score.py` to replay all stored fields.
