# R1 · Higher integration on two half-taper vehicles

**Raising the triangle integration order left every 3 dB verdict against F871 unchanged, including 28 misses with T12 and 24 with G12 over the two drawings.**

[Method and dimensions](method.md) · [All levels and errors](levels.csv.gz) · [Numerical steps](changes.csv.gz) · [B minus A](paired.csv.gz) · [Timing](timing.csv)

Run `bash PO_REVIEW_17/R1/run.sh` on the review checkout. Audit the saved tables with `python -B PO_REVIEW_17/R1/check.py`. Codex built both the coupled trial and the independent connected quadrilateral controls outside GRIM.

## Fixed 10 GHz test

Keep both half-taper 96 × 8 inch PEC four-fin ogives from [Round 16](../../PO_REVIEW_16/R5). The aft disk radius is 5R/6. The two drawings differ in fin sweep, span, offset, thickness and rotation. Use 13,104 triangles, 18 chord by 12 span by three thickness cells and 168 root edges. The two round ends have 733 meridian intervals through order ±40. Rebuild the full triangle matrix with 12, 36 and 256 integration points in place of 7, 25 and 144. Keep the full-resolution T12 diagonal, L12 circulation and G12 charge-slope spaces fixed.

Azimuth runs from +x toward +y by 5° from 0° through 355°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. Each drawing has 432 samples, 108 distinct. Compare first with F871, the 87,840-quadrilateral full vehicle. S24 increases the span grid from 16 to 24 cells. Two further controls fit interior equations on those grids. Their range measures sensitivity without establishing an absolute bound.

|Drawing and space|Largest integration step, dB|Misses vs F871 below 10 dB down / 10–20 / 20–30|Total / 432|Misses vs S24|Median root step|
|---|---:|---:|---:|---:|---:|
|[A T12](A_T12.png)|0.071|0 / 12 / 4|16|4|1.085%|
|[B T12](B_T12.png)|0.030|4 / 8 / 0|12|4|0.661%|
|[A G12](A_G12.png)|0.235|4 / 8 / 8|20|12|0.371%|
|[B G12](B_G12.png)|0.123|0 / 4 / 0|4|4|0.400%|
|[A L12](A_L12.png)|0.901|24 / 28 / 12|64|76|0.512%|
|[B L12](B_L12.png)|0.064|0 / 16 / 4|20|20|1.140%|

Only four L12 samples on A moved over 0.5 dB. At 20°/+60° HH, L12 went from −59.406 to −60.307 dBsm (−0.901 dB, 32.361 dB below the original trial peak). F871 gives −37.129 dBsm, 11.797 dB down, with a four-control span of 2.531 dB. The higher result misses by −23.177 dB. On the 552 individual levels with four-control spread at most 0.5 dB, T12 and G12 have zero misses against F871 and L12 has eight. The weak responses remain in the totals.

Relative to [the unchanged tab](../../PO_REVIEW_16/R4), T12 gains 264 passes and loses 12 against PO. Against the tab's GHOST option it gains 272 and loses none. The corresponding G12 counts are 264 and eight against PO, 276 and zero against the option. Switching from T12 to G12 gains 16 and loses 12. The quadrature increase itself gains and loses zero on all three spaces. It does leave sizable current disagreements. Median complex differences from F871 on the 152 common root bins range from 37.8% to 80.3%.

[By depth](level_depth.csv) · [By cut](level_cuts.csv) · [Gains and losses](gains.csv) · [A field and root step](A_higher_minus_base.png) · [B field and root step](B_higher_minus_base.png) · [A currents](A_roots.png) · [B currents](B_roots.png)

## How well does the pair rank the drawings?

Use B minus A. Freeze the [ordinary qualification](method.md) at 296 samples, including 200 oblique and 96 broadside. T12 and G12 get all 296 directions right. T12 has no change errors over 3 dB on either ordinary grid. G12 has four on each. L12 gets 288 directions right and misses 44 changes against F871. Without qualification, T12 and G12 give 276 and 272 correct oblique signs out of 288 and miss 28 and 36 oblique changes. The 296 selected samples comprise 74 distinct looks including polarization.

At 80°/+60° HH, F871 gives A −33.677 and B −26.790 dBsm, 8.345 and 3.397 dB below the respective peaks. G12 gives −31.960 and −28.194 dBsm. The level errors of +1.717 and −1.404 dB give a change of +3.767 dB against +6.888 dB, a **−3.121 dB** discrepancy. This one look repeats four times. The four-control spreads are 1.426 and 0.421 dB. Holding all 296 samples fixed and changing the control to the two interior fits gives T12 eight and four change misses, G12 twelve on each.

![Both integration orders against F871 by azimuth](paired_T12.png)

[Paired G12](paired_G12.png) · [Paired L12](paired_L12.png) · [By depth](rank_depth.csv) · [By cut](rank_cuts.csv) · [Reference sensitivity](sensitivity.csv)

### Agreement alone

Demand a common B minus A sign beyond ±0.5 dB from T12 and G12 at both integration orders, with each design's four predictions within a 0.5 dB range. This retains 176/296 eligible samples. All 176 pass even when the two designs choose settings independently and the reference uses any of 16 pairings. The screen also discards 120 eligible comparisons whose directions both spaces got right.

Over all 432 samples, the same test retains 188, including four change misses against F871. At 35°/+60° VV, the predicted changes range from −9.606 to −9.553 dB. F871 gives A −32.532 and B −38.629 dBsm (7.881 and 17.208 dB down), or −6.097 dB. Higher T12 gives −32.436 and −41.989 dBsm, for a change error of −3.457 dB. The four-control spans of 0.399 and 0.814 dB and the failed ordinary qualification limit that comparison. This one pair of drawings cannot validate a general screening rule.

[Joint decisions](joint.csv.gz) · [Counts](joint_counts.csv) · [Separate stability results](robustness.csv)

## Cost and decision

The two higher builds took 1,042.2 and 1,065.1 CPU seconds, 1,299.9 and 1,340.1 seconds elapsed. Relative to the previous builds that adds 311.0 and 304.9 CPU seconds. Peak process memory was 4,937 and 6,396 MiB, within 6 MiB of the earlier peaks. The three solves together added 50.3 and 48.8 CPU seconds, 56.9 and 55.3 elapsed. T12 and L12 use 13,056 unknowns each and G12 uses 15,288. The largest reduced-equation retest was below 7 × 10⁻¹⁵.

Keep both T12 and G12 in the comparison. The cost of the higher rule gave no additional passes on this pair. The earlier large T8 effect concerned a different taper and a more restricted space. Direct singular integration and the two root-only substitutions remain separate tests. No GRIM defect is established here.
