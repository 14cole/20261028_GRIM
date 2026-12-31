# R2 · Whole-vehicle checks on drawing C

**Verdict.** On drawing C the interior fit stabilizes the root current, trades four gains for four losses at 0.5 dB on span refinement, and changes no verdict at 3 dB.

[Geometry and equations](method.md) · [Levels](levels.csv.gz) · [By elevation and polarization](counts_cuts.csv) · [By depth](counts_depth.csv) · [Root fluxes](roots.csv.gz) · [Cost](timing.csv)

Run `bash PO_REVIEW_18/R2/run.sh` in a disposable review checkout. To check the saved archives and tables without new solves use `python -B PO_REVIEW_18/R2/check.py`. Codex built this independent numerical reference outside GRIM. The four fins and body are solved together with a quadrilateral electric field integral equation.

## New fin drawing, unchanged hull

Keep the 96 × 8 inch PEC body and 10 inch aft taper of [drawing A](../../PO_REVIEW_17/R3). Four roots repeat from 12° by quarter turns, z = 50.8 to 203.2 mm. Drawing C changes nominal span to 84.667 mm, tip limits to 25.4–127 mm, tangential tip offset to −4.233 mm and tip thickness to 4.5 mm. The bare body and root footprints are unchanged.

![Local grid of the first fin with the six held fin sites](geometry.png)

Rebuild the whole conductor at 9.9999, 10 and 10.0001 GHz with Q246 integration. The upper point is a numerical diagnostic just above the requested band. Grid F871 uses 96 circumferential cells and 871 meridian intervals with 32 × 16 × 1 fin cells, giving 87,840 quadrilaterals and 175,584 physical flux unknowns. At 10 GHz repeat on S24 with 24 span cells, 89,952 quadrilaterals and 179,808 unknowns. Both retain the same 264 shared root segments.

Use 0° through 355° by 5° from +x toward +y. Elevations are −60°, 0° and +60° from the waterline, VV and HH. These give 432 samples, 108 distinct by symmetry. Keep weak returns. Each change is second minus first, with depth below the first peak of the same elevation and polarization cut. The ordinary solution tests the surface equations. W1 fits 192 interior body sites at weight one in addition to the scaled surface equations. The two prescriptions are compared separately.

## Frequency steps

|Comparison|Ordinary median / max, dB|W1 median / max, dB|Over 0.5 dB, ordinary → W1|Over 3 dB, ordinary → W1|
|---|---:|---:|---:|---:|
|[10 GHz to −100 kHz](down.png)|0.0116 / 0.474|0.00147 / 0.059|0 → 0|0 → 0|
|[10 GHz to +100 kHz](up.png)|0.0108 / 0.134|0.00147 / 0.058|0 → 0|0 → 0|
|[Low to high](across.png)|0.0208 / 0.513|0.00294 / 0.117|4 → 0|0 → 0|

The largest low-to-high change is at **15°/+60° VV**. The ordinary field goes from **−42.350 to −42.863 dBsm** (−0.513 dB, 23.269 dB down). The five interior prescriptions span 2.128 and 2.611 dB at the endpoints. This one direction and its three rotations are the only four steps over 0.5 dB and the only samples more than 20 dB down. Of the 356 ordinary low-frequency returns less than 10 dB down, none move by more than 0.213 dB. The remaining 72 in the 10–20 dB bin move by at most 0.320 dB.

Fitting both endpoints recovers those four comparisons inside 0.5 dB. Fitting only the upper point raises the count outside 0.5 dB from four to 44, with 40 losses and no gains. No 3 dB verdict changes in these frequency tests. Even when both ends are fitted the largest complex amplitude change increases slightly from 1.940 to 1.948 mm. The [bare](across_bare.png) and [connected minus bare](across_increment.png) results are retained separately for the ordinary solve.

![All three elevation cuts and both polarizations across the 200 kHz interval](across.png)

## Interior and junction checks

Of the 432 ordinary root vectors, **64 move over 10% from low to high**. All 64 of those levels move at most 0.5 dB. The median change in the 264 signed complex fluxes is 4.947%, with a maximum of 23.829%. The sector that changes sign on a quarter turn accounts for 72.45% of the squared change, versus 27.39% for the invariant sector. With W1 the median is 0.044% and the maximum 0.087%. A smooth exterior level alone can hide substantial changes of current.

At 10 GHz on F871, W1 lowers mean per-look component RMS from 0.07045 to 0.00758 at 124 held body sites and from 0.15358 to 0.02807 at 24 held fin sites. The mean scaled surface equation residual rises from the numerical floor to 0.000395. Across the endpoints, RMS changes in the **complex** interior residual fall from 0.03432 to 0.000149 in the body and from 0.06580 to 0.000205 in the fins. The same-frequency W1 shift exceeds 0.5 dB in 40 samples at each frequency, and 3 dB in none.

[Low weight study](fit_low.png) · [Center weight study](fit_center.png) · [Upper weight study](fit_high.png) · [S24 weight study](fit_S24.png) · [Root summary](root_changes.csv) · [Interior RMS at 10 GHz](held.png) · [All held records](probes.csv.gz) · [Complex changes](probe_steps.csv)

## Span refinement at 10 GHz

Changing only the span from 16 to 24 cells moves the ordinary level by a median 0.0255 dB and W1 by 0.0292 dB. Both stay within 3 dB at **432/432**. Each exceeds 0.5 dB at one distinct direction and its rotations. In both cases the exceptions lie 10–20 dB below peak. Holding the first ordinary field fixed and fitting only S24 raises the number outside 0.5 dB from four to 28.

|Largest absolute step|Azimuth, elevation, polarization|F871 → S24, dBsm|Signed step, dB|Depth, dB|Five-prescription ranges at F871 / S24, dB|
|---|---|---:|---:|---:|---:|
|Ordinary|30°, −60°, HH|−34.394 → −33.770|+0.624|16.082|1.165 / 0.551|
|W1|45°, −60°, HH|−33.993 → −34.539|−0.546|15.768|0.850 / 0.375|

On the same refinement, the number of root changes over 10% falls from **220 to zero**. All 220 have ordinary exterior changes within 0.5 dB. The ordinary median and maximum root changes are 10.05% and 40.54%. With W1 they fall to 2.69% and 5.07%. At the 12 independent sites nearest the tips, mean component RMS falls from 0.17061 to 0.03045 on F871. [Inner and tipward sites](tipward.png) · [Site groups and sectors](probe_sectors.csv)

![Levels and change under span refinement](span.png)

A 0.5 dB flag on the ordinary F871 three-frequency range **misses all four** ordinary mesh changes above 0.5 dB and raises four false alarms. The five-prescription range at 10 GHz catches all four but raises 64 false alarms. The ordinary-to-W1 shift also catches all four and raises 36 false alarms. On the W1 refinement the frequency range flags zero and misses four, and the other two checks give the same counts as before. With no mesh step over 3 dB, detection at 3 dB remains untested. These counts measure span sensitivity alone. [Screens by look](screen.csv.gz) · [Hits and false alarms](screen_counts.csv)

## Can the two drawings be ranked?

At 10 GHz compare the four matched numerical controls on A and C. All agree on the direction of the C minus A change in **432/432** samples. Relative to the ordinary F871 change, 16 S24, 60 fitted F871 and 52 fitted S24 changes differ by more than 0.5 dB. None differ by more than 3 dB. Pairing the controls independently for the two designs produces four samples with discrepancies over 3 dB, all over 20 dB below C's peak. The maximum discrepancy is 3.275 dB.

At **15°/+60° VV** on F871, A returns **−38.418 dBsm** and C returns **−42.824 dBsm**, 14.218 and 23.766 dB down. The signed change is **−4.406 dB**. The ordinary S24 result is −4.434 dB. W1 gives −1.480 and −1.599 dB. Thus even on a pair passing the ordinary grid test, the matched change can move by **+2.926 dB**. Across all 16 combinations the change ranges from −4.828 to −1.130 dB. The direction is much more repeatable here than the amount.

|10 GHz selection|Samples|Largest discrepancy from ordinary F871 change across all 16 combinations, dB|
|---|---:|---:|
|All|432|3.275|
|Ordinary pair qualifies|296|3.275|
|Both pairs qualify and agree in direction|288|3.275|
|Ordinary pair and complex field checks pass|216|1.601|
|Both pairs, complex checks and all 16 signs beyond ±0.5 dB pass|212|1.601|
|Both pairs agree and each drawing's four levels span at most 0.5 dB|204|0.751|

[Selection rules](method.md) · [Every control and mask](paired.csv.gz) · [Totals](paired_counts.csv) · [By cut](paired_counts_cuts.csv) · [By depth](paired_counts_depth.csv)

![Levels on A and C and paired change with shading for the complete numerical range](paired.png)

Applying the same center selections at the frequency offsets gives no sign reversals under either prescription. Across all samples the largest departure from the 10 GHz change is 0.876 dB ordinary and 0.088 dB fitted. Four ordinary samples and zero fitted samples exceed 0.5 dB. None exceed 3 dB. The full three-frequency ranges reach 1.122 and 0.176 dB. [Levels and changes](neighbor_pairs.png) · [Paired data](neighbor_pairs.csv.gz) · [Counts](neighbor_counts.csv) · [By depth](neighbor_counts_depth.csv)

## Cost and limits

|Q246 run|CPU seconds|Elapsed seconds|Peak RSS, MiB|Matrix files, GB|
|---|---:|---:|---:|---:|
|[9.9999 GHz](low.npz)|276.3|297.4|1,960.5|8.284|
|[10 GHz](center.npz)|266.4|299.7|1,960.4|8.284|
|[10.0001 GHz](high.npz)|308.5|327.8|1,960.6|8.284|
|[10 GHz S24](S24.npz)|396.0|451.2|2,763.5|11.108|

Single-thread Linux runs used shared hardware. The [timings](timing.csv) include assembly, solves and interior diagnostics. They exclude compilation, archive writing and postprocessing. Refining the center adds 129.6 CPU seconds, 151.5 elapsed seconds and 803.1 MiB of peak RSS. After the reciprocal tables exist, the final closure checks and small fits cost 0.067–0.086 CPU seconds per run with no new RSS peak. The larger cost of forming those tables is included in the full solves. A separate plain-only timing on C is unavailable.

The [compact physical QR check](compact.csv) on 624 panels and 1,152 fluxes used 8.24 CPU seconds, 10.29 elapsed seconds and 225 MiB. Over all five prescriptions the largest relative differences are 3.03 × 10⁻¹⁴ for exterior amplitude and 4.19 × 10⁻¹⁴ for root fluxes. At full size the bare hull reproduces A at all frequencies. The independent compression test is below 2.39 × 10⁻¹⁰ in relative norm and the surface solve residual below 1.81 × 10⁻¹³. All 85 representative interior sites pass the [geometric check](sites.csv) on both grids, with at least 2.308 mm clearance.

These results support the implementation of the discrete equations. Absolute reference error remains unknown. At 10 GHz C's four controls span as much as 2.513 dB, with 48 samples spanning over 0.5 dB and none over 3 dB. The two grids share their body, chord, thickness and integration rules. Only the center has a second span grid. Use W1 as a sensitivity check pending stronger evidence of exterior accuracy. These numerical results establish no GRIM code defect or measured performance guarantee.
