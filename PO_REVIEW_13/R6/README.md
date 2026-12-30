# R6 · A one-unit rounding difference changes the bounce subdivision

**On a 10 GHz rotation test the tab changed by 1.335 dB when the vehicle and look turned together, and comparing squared distances consistently reduced that discrepancy below 0.000000002 dB.**

[Quarter turns on B](quarter.png) · [Bounces alone](bounce.png) · [Turn the vehicle and look together](rotated.png) · [Levels against the full surface](physical.png)

Run `bash PO_REVIEW_13/R6/run.sh` from the review checkout to extract the [pinned GRIM version](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) and repeat the tab tests. Use `python -B PO_REVIEW_13/R6/check.py` to verify the saved fields offline. The [trial](trial.py) changes the distance calculation in a temporary Python function for the test process only. All application files are unchanged.

## Defect and isolation

Start with 96 × 8 inch PEC [drawing B](../../PO_REVIEW_9/R4), nose along +z, four swept fins at 19° plus quarter turns on a taper. Use 15,072 STL triangles with automatic bounces, azimuth 0° through 355° by 5° from +x toward +y, elevation −60°, 0° and +60° from the waterline, VV and HH. The [observer](probe.py) captures the direct surface field and all multiple reflections and recovers the edge field by complex subtraction. The combined 3, 5 and 10 GHz run reproduces the three separate archived PO amplitudes within 2 × 10⁻¹² m. The triangle coordinates match their quarter-turn partners within 4.24 × 10⁻¹⁴ m.

The body has fourfold symmetry. Each co-polar level must repeat after 90°. Subtract the starting level from the turned level. Depth is below the starting cut's peak at the same elevation and polarization. A miss requires an absolute difference strictly above 3 dB using unrounded values.

|GHz|Azimuth → azimuth at +60°|First → turned dBsm|Depth dB|Change dB|Largest quarter-turn change in bounces alone|
|---|---|---:|---:|---:|---:|
|3|135° → 225° HH|−49.407 → −50.208|28.369|−0.801|1.439 dB|
|5|240° → 330° VV|−29.572 → −29.336|5.976|+0.236|3.641 dB|
|10|60° → 150° VV|−36.990 → −36.203|11.496|+0.787|7.533 dB|

No complete return changes by over 3 dB. Four, zero and eight of 432 samples exceed 0.5 dB at 3, 5 and 10 GHz respectively. Each discrepant direction appears several times in these ordered comparisons. All changes over 0.000001 dB in the total occur at +60°. Surface plus edge alone repeats within 0.000000088 dB. In the multiple-reflection field alone, 0, 4 and 8 samples move over 3 dB. At 10 GHz those eight split 2, 4 and 2 in consecutive 10 dB depth bins starting at the peak. At 40° → 130°/+60° VV the bounce term changes from −49.858 to −57.391 dBsm, −7.533 dB, starting 7.284 dB down.

Reversing triangle storage order changes the full level by less than 0.00000027 dB and leaves the issue intact. Rounding coordinates to 12 decimal places makes the input exactly symmetric and the tab repeats within 0.000000053 dB. That rounding also changes which triangles receive extra rays. It is a diagnostic only.

[Every field and signed change](levels.csv.gz) · [Summary](summary.csv) · [Each cut](cuts.csv) · [By depth](depth.csv) · [Endpoint decisions](trace.csv) · [Time and memory](timing.csv)

## Where the decision flips

[`_Bounces._at_joint`](https://github.com/14cole/20261028_GRIM/blob/153e3a44f76f37cbc9c5ed317077da4fc6289f6e/GRIM_Backend/po/calculation/mesh_estimate.py#L816-L829) decides when to refine a triangle for secondary reflections. A nearby face must rise by over a quarter of the triangle radius. Its squared distance from the centroid must be no greater than the squared radius. The radius is the largest vertex distance from that centroid.

For faces 308, 3818, 7328 and 10838, the closest point on the rising face is exactly the shared vertex that defines the radius. The check verifies this geometrically by projecting the vector from that vertex to the centroid onto the two incident edge vectors. Both dot products are nonpositive. The rising height is 15.663 mm and the radius is 12.181 mm. The height condition is comfortably satisfied. Each distance comparison is an exact tie in real arithmetic, and the inclusive test should accept all four.

The nearest-point routine returns a squared distance by dot product. The other side first takes a norm and later squares it. The residual is +1, −1, +1 and −1 floating-point spacing units respectively at a squared distance of about 0.0001483762 m². The tab therefore emits 1, 3, 1 and 3 starting tubes on the four triangles.

**Trial change.** Compute the squared radius directly as the largest squared displacement using the same dot product reduction as the nearest-point routine. Compare the two squared values. Use the square root only where an actual radius is required. This needs no selected distance tolerance. Only faces 308 and 7328 change their joint flag. The count increases from 12,452 to 12,456 starting tubes. All four equivalent faces now send three tubes. The native and trial direct surface plus edge fields agree to 2 × 10⁻¹² m. The maximum quarter-turn discrepancy of the total drops below 0.000000083 dB.

## Transfer check

A separate [test](transfer.py) uses [drawing A](../../PO_REVIEW_9/R1), 14,752 triangles. Rotate its four fins and the body mesh by 7° about +z, with their dimensions unchanged, and add 7° to the observation azimuths. The resulting sorted grid is 2° to 357° by 5°. Compare it with the original grid after shifting one sample to account for the wrap. Under this rigid motion the true monostatic return is invariant. At 10 GHz, 210° → 217°/+60° VV, the tab goes from −35.171 to −36.506 dBsm (−1.335 dB, 7.740 dB down). The largest 3, 5 and 10 GHz discrepancies are 0.247, 0.445 and 1.335 dB. The trial reduces each below 0.000000003 dB. Unrotated A and [drawing C](../../PO_REVIEW_10/R5), also 14,752 triangles, have no changed flags and reproduce their archived values. This is evidence for correcting a symmetry defect. It does not certify bounce accuracy.

## Comparison with whole-vehicle calculations

Codex built all whole-vehicle reference calculations here outside GRIM. At 3 and 5 GHz use the [Round 9 grids on A](../../PO_REVIEW_9/R1), [B](../../PO_REVIEW_9/R4) and [Round 10 grids on C](../../PO_REVIEW_10/R5). D is nominal. On B it has 40,920 quadrilaterals and 81,744 currents. The original screen requires at most 0.5 dB range among six controls on A and B, four on C. At 10 GHz use one provisional F871 calculation for each of [A](../../PO_REVIEW_12/R2) and [B](../R5/F871.npz), 87,840 panels, 175,584 currents and 264 connected root edges. The 10 GHz comparison here has no second-grid screen. Reference error is unknown. For comparison with those calculations, differences subtract the numerical reference and depth is measured below its azimuth cut peak.

[Every reference comparison](controls.csv.gz) · [Counts](scores.csv) · [Cuts](score_cuts.csv) · [Depth](score_depth.csv) · [Finer 5 GHz check](fine.csv)

|B, GHz|Original → trial misses / 432|Gain / loss|Misses on original screen|Absolute errors better / worse by over 0.000001 dB|
|---|---:|---:|---:|---:|
|3|224 → 224|0 / 0|216 → 216 of 424|40 / 20|
|5|204 → 204|2 / 2|90 → 92 of 288|32 / 28|
|10|150 → 148|2 / 0|Unscreened|38 / 22|

At 5 GHz, 55°/+60° VV, D gives −25.833 dBsm, 9.602 dB down, with 0.473 dB spread. PO goes from −28.832 (−2.999) to −28.839 (−3.006). The two losses are this borderline direction and its half turn. The two gains at 50° and 230° fail the original screen with 0.553 dB spread. On the [finer four-grid selection](../../PO_REVIEW_9/R4/refined) both gains and both losses survive against D, and none occur against any of the other three references. At 10 GHz the two nominal gains are 55° and 235°/+60° VV. F871 gives −30.501 dBsm, 6.574 dB down. PO changes from −27.374 (+3.127) to −27.590 (+2.911). Across B, no 3 dB decision changes at depths of 10 dB or more. No passes are gained or lost on unrotated A, rotated A or C.

B took 7.37 CPU seconds and 204.65 MiB before the change and 6.59 seconds and 204.24 MiB with the trial, each timing captured in a fresh process without the extra geometric audit. Rotated A took 7.48 → 6.87 seconds and 200.93 → 201.13 MiB. These are single Linux runs under shared load. Differences this small do not establish a speed advantage. Keep the squared-distance comparison and the co-rotation test as a targeted correction and regression candidate. The mixed 3 dB counts provide no evidence of a general accuracy improvement.
