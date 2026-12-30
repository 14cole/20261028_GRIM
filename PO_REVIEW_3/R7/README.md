# R7 · Outline and narrow strip regression trials

**The outline trial recovered the known body radius to within 1% on all 120 new cases and the edge trial retained all 176 deliberately challenged tip segments, while only the outline trial gained samples at the 3 dB repeatability threshold.**

Codex built these tests outside GRIM. They run isolated copies of two functions in memory at c7edff98. [The generator](../../PO_REVIEW_2/R11/shapes.py) supplies exact cylinder radii and tip endpoints. For the field trials the physical change is exactly zero. Absolute electromagnetic uncertainty is unknown. None of the following tests compares two different radar looks or estimates full-wave accuracy.

## Outline choice

A meridian through an attachment can win the area score even when its maximum radius is twice that of the cylinder. [The trial](geometry.py) keeps the original axis candidates. For each candidate it discards meridians whose peak exceeds the median peak among valid meridians by more than the existing outline allowance (0.001 times mesh size). Then it repeats the stock scoring. This assumes that most cuts do not go through protrusions. It can fail if many attachments cover most directions, or if a smaller contour masks a real feature. It uses only maximum radius in this first filter. That does not validate the entire contour.

| Cases | Radius errors >1%, stock → trial | Missing known tip segments, stock → trial |
|---|---:|---:|
| 34 previous failures | 31 → 0 | 3 → 0 of 426 |
| 44 other previous cases | 0 → 0 | 0 → 0 of 350 |
| Held out, seeds 1000–1119 | 5 → 0 | 0 → 0 of 1,168 |

The largest absolute held-out radius error fell from 14.298% to 0.327%. Cases 52 and 39 motivated the two tests. The other old cases include all old failures and every twentieth case outside that set. To check for rejection of real shoulders, [nine separate controls](collars.csv) on 24-, 48- and 96-sided cylinders include continuous raised rings 2, 15 or 50 mm high. Both searches recovered each true outer radius to floating-point precision.

The [field check](cuts.py) changed only the first angle in the meridian search by 15°. It held the radar and input mesh fixed, calling the actual GHOST option at 1 GHz. Bare metal, automatic bounces, azimuth 0° through 348° by 12°, elevations 0° and 15°, VV and HH. The last column measures the change introduced by the trial at the original search angle. This is distinct from sensitivity to the starting angle.

| Case | Faces | True / stock / trial radius, mm | Largest search-angle change, stock → trial | >3 dB stock → trial | Trial vs stock >3 dB |
|---|---:|---:|---:|---:|---:|
| [52](cuts_52.png) | 768 | 54.346 / 110.840 / 54.346 | 0.672 → <0.000001 | 0 → 0 | 74/120 |
| [372](cuts_372.png) | 768 | 48.967 / 100.250 / 48.967 | 0.239 → <0.000001 | 0 → 0 | 73/120 |
| [1012](cuts_1012.png) | 592 | 65.472 / 70.908 / 65.472 | 9.169 → <0.000001 | 6 → 0 | 6/120 |

Case 1012 was the first radius failure in the held-out set. At 48°/0° VV the original level was −31.389468 dBsm, 28.880 dB below peak. The offset search gave −40.558019 (−9.168551 dB) and the geometric radius. The trial gave −40.558019 at both offsets. It recovered three VV and three HH comparisons with no losses. Three were 20–30 dB down and three were 30–40 dB down. The other two cases demonstrate how a stable result can have the wrong outline. The 153 total movements over 3 dB between methods warrant an independent full-wave check before adopting this filter.

## Edge classification

The strip rule can replace the normal of a thin interior subdivision with a normal across a real bend. The [second trial](geometry.py) protects a triangle when two neighboring faces agree with its original normal to within 1° each. Case 39 and both other old failures recovered their missing segments. The raw edge count fell by three in total. We checked the specific endpoints, allowing reversal and a maximum difference of one millionth of mesh length per coordinate. The trial could retain a real, narrow modeling artifact. The tip checks cannot certify every other edge.

[Forty new regular meshes](subdivision.csv), even seeds 1200 through 1278, start with 352 known tip segments. For one tip segment per attachment, [insert one interior point](subdivide.py) in its outer panel at a distance of 0.4 times the strip threshold based on body length. Area, volume and original tip endpoints remain fixed. Stock lost all 176 challenged segments and added a net 176 raw edges. The trial retained all 352 segments and the original total raw edge count. Both classifiers passed on every original unsplit mesh.

At 3 GHz with automatic PO bounces, 13° elevation and the same azimuths and channels, [case 1200](split_1200.png) had 1,088 → 1,096 triangles and [1216](split_1216.png) had 720 → 724. Their maximum changes under subdivision fell from 1.387 and 0.081 dB to below 0.000001 dB each. Zero of 120 changed more than 3 dB in either method. At 36°/13° HH on case 1200 the unsplit level was −41.620350 dBsm at 43.007 dB down. Stock moved to −40.233794 (+1.386556 dB) and the trial stayed at −41.620350.

## Cost and repeat

One worker under variable load. On all 198 original cases the outline search took 157.1 s stock and 112.1 s in the trial. Shape construction took 5.8 s each, 91.0 MiB cumulative process peak. The six stock and six trial GHOST calls took 138.5 and 85.1 s in total, peak 319.5 MiB. For the eight PO subdivision solves the total times were 10.74 s stock and 11.97 s trial, peak 127.8 MiB. The memory figures are process maxima across paired tests. They do not isolate incremental cost.

[Geometry rows](geometry.csv) · [Counts](geometry_summary.csv) · [Field levels and signed changes](levels.csv) · [By depth](depth.csv) · [GHOST costs](cost.csv). Depth bins use the stock peak over azimuth at fixed elevation and polarization. Both stock and trial depths are saved for each sample.

Run `bash PO_REVIEW_3/R7/run.sh` from the review root with the R2 dependencies. To regenerate the figures from the saved complex fields, run `python -B PO_REVIEW_3/R7/report.py`.
