# R2 follow-up · Reverse only the two refined strips

**Reversing the two outer strips alone moved zero of 288 oblique samples by over 3 dB, while subsequently reversing the inner wall and fins moved 184.**

[Levels and signed differences](strip_full_10.png) · [Tab settings](tab_full_10.png) · [Each sample](levels.csv) · [Two stages of the reversal](paths.csv) · [Depth](bands.csv) · [Cost](cost.csv) · [Root change](root.csv)

Run `bash PO_REVIEW_9/R2/strips/run.sh` in the review checkout. Codex built the coupled full-wave comparison outside GRIM using GHOST for the two round sections. This is a controlled numerical intervention on the same [R2 rocket](../README.md), with no measurement or independent whole-surface truth. Its purpose is to identify where the sensitivity remains after subdividing both end strips.

## One change

The 96 × 8 inch PEC body has four swept fins on the aft taper. The 10 GHz exterior calculation uses 7,632 band triangles, 11,544 band current unknowns, 733 meridian intervals, modes through ±40 and the original high integration rule. At either side of the roots there are three rows of triangles between a circular interface and the end of the root interval. The [new mesh](mesh.npz) exchanges the diagonals on the 576 quadrilaterals in the [blue strips](../strips.png), including both the 38.1–50.8 mm and 203.2–215.9 mm intervals. The [check](check.py) verifies the same planar cover and the same area. Exactly 1,152 triangles change. The interior wall and fins are unchanged.

The three stages are A, original diagonals throughout, B, both outer strips reversed, and C, all diagonals reversed. A and C are the saved three-row calculations from R2. This gives a path A → B → C. The first change isolates sensitivity to the two strips when the rest of the mesh uses original diagonals. The remaining change combines the inner wall and all fins on the reversed strips. Interactions can depend on order, so counts do not add.

Azimuth 0° to 355° by 5° runs from +x toward +y. Elevation is −60°, 0° or +60° from the waterline, with VV and HH, nose on +z. The four 90° sectors repeat. The overview uses A as the numerical candidate, with level 10 log₁₀(4π |F|²) dBsm for field F in meters. Signed differences subtract A. Depth is dB below A's peak on the same cut and polarization. Shifts strictly greater than 3 dB in magnitude count, including weak returns.

## Results

|Oblique comparison|Over 3 dB, VV / 144|Over 3 dB, HH / 144|Median / maximum absolute change, dB|
|---|---:|---:|---:|
|B minus A, outer strips only|0|0|0.119 / 2.838|
|C minus B, inner wall and fins|92|92|4.184 / 14.727|
|C minus A, all diagonals|92|100|4.004 / 14.807|

B stayed within 0.5 dB of A on 256 of 288 oblique samples. At broadside, all 144 stayed within 0.0012 dB. The oblique root-mean-square complex field change was 0.986 mm for B minus A versus 19.783 mm for C minus A. Their ratio was 4.98%. The earlier [root-current pattern](../pattern.csv) accounts for only 4.18% of the squared root-current change on held azimuths. Changing the cap from ±32 to ±40 on B moved every level by less than 0.009 dB.

|Az / el, pol|A dBsm|Depth / range dB|B dBsm (Δ dB)|C dBsm (Δ dB)|
|---|---:|---:|---:|---:|
|65° / 0° HH|+17.022|2.486 / 0.202|+17.022 (+0.001)|+16.850 (−0.172)|
|45° / +60° HH|−25.157|3.005 / 16.164|−25.141 (+0.016)|−35.169 (−10.012)|
|15° / +60° HH|−39.859|17.707 / 18.974|−42.697 (−2.838)|−28.482 (+11.377)|

The A-to-B comparison had zero shifts over 3 dB in each depth group, 368 samples below 10 dB depth, 60 from 10 to under 20 and four from 30 to under 40. At 15°/+60° HH, the 14,752-triangle PO estimate was −40.176 dBsm (−0.317 dB) and the GHOST option was −45.499 (−5.640). The 18.974 dB range at that look prevents using the apparent match as proof of accuracy.

## Uncertainty and cost

Adding B at both caps to the 17 R2 levels left all 144 broadside and zero of 288 oblique samples within 0.5 dB across all 19 controls. Only eight oblique samples passed across the ten newly refined controls alone. Absolute uncertainty is unknown. Across all 432 samples PO and the tab option miss 164 and 148 respectively against A, including weak levels. Both miss zero on the 144 passing the full screen.

B took 303.26 CPU seconds, 349.92 elapsed seconds and 3,003 MiB peak, 6.80 CPU seconds and 23 MiB above A in these single-worker runs under shared load. This is a sensitivity check without a proposed replacement field or physical gain. The next useful comparison would vary the inner wall and fin mesh separately, leaving both three-row strips fixed.
