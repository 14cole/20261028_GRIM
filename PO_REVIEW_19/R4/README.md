# R4 · Does the interior fit transfer to the shorter hull?

**Weight one improves the junction currents at 5 and 7 GHz but recovers none of the eight level misses on either basis across 1,296 samples per basis against the finer ordinary control.**

[Full results, timing and azimuth plots](tables.md) · [Equations and dimensions](method.md) · [Every level and signed difference](levels.csv.gz) · [Cut counts](cuts.csv) · [Depth counts](depth.csv) · [Checks](qr.csv)

Run `bash PO_REVIEW_19/R4/run.sh` in a review checkout. To verify the archived solves use `python -B PO_REVIEW_19/R4/check.py`. Codex built both the coupled calculation and the separate quadrilateral full-wave control outside GRIM. No PO or tab GHOST result enters this comparison.

## A test on a different hull

Use four fins on a 66 × 8 inch PEC hull with a 10 inch taper, 16 inch tangent ogive, 80.433 mm span and 4.8 mm thick tips. The [test plan](../protocol.md) kept the trial settings from the longer hull. The two coupled spaces share 13,104 triangles, 168 free root fluxes, 493 meridian intervals and 81 signed harmonics. T12 uses the original diagonal basis, G12 adds charge slopes. For each space compare the ordinary surface equations with fits at weights one (W1) and ten (strong). The fits penalize electric field at 192 interior body sites. Check a different 124 body and 24 fin sites.

Each frequency has 432 samples at azimuths 0°–355° by 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. These include 108 distinct samples with three quarter-turn copies each. Retain weak returns. Subtract the ordinary 44,000-panel [independent control](../R2) from the trial and count absolute errors over 3 dB. The alternative controls use an independent W1 fit on the same grid and both prescriptions on a 30,624-panel grid. The four levels give a sensitivity range. Both meshes have 96 circumferential cells and one thickness cell. Absolute physical uncertainty remains unknown.

## Where the answer changes

### 3 GHz

Both W1 fits miss at 40° and 75° on the −60° VV cut, including all quarter turns. They miss against **each of the four** reference choices. At 40° the ordinary fine level is −53.899 dBsm, 37.664 dB below peak. T12 gives −56.986 dBsm (−3.087 dB) and G12 −57.303 (−3.403). The controls span 0.369 dB. Weight ten moves T12 to −56.730 (−2.830) and clears four misses on the fine ordinary grid. The same answer still misses against the coarse ordinary level of −53.588.

At 75° the ordinary fine level is −60.621 dBsm, 44.385 dB down. The four controls span 1.586 dB. G12 goes from −73.225 plain to −73.722 with W1 and −74.483 at weight ten. The errors grow from −12.604 to −13.101 and −13.862 dB. At weight ten **both** held interior groups improve on all 432 G12 entries, while only 212 exterior levels move closer. The median relative junction error changes from 3.67% to 3.70%.

![G12 level and error at 3 GHz](D3_G12.png)

### 5 GHz

Every level is within 3 dB across all four reference choices. The worst direction for all six trials against the primary control is 15°/−60° HH. The control gives −35.460 dBsm, 14.254 dB down, with a 0.568 dB range. T12 W1 gives −37.189 (−1.729 dB), G12 W1 −37.148 (−1.688 dB).

W1 reduces median relative root error from 6.10% to 4.04% for T12 and from 6.66% to 4.21% for G12. The latter improves the held body and fin fields simultaneously in 420 entries, but only 252 of those levels move closer. Median absolute G12 level error increases from 0.061 to 0.069 dB with W1 and 0.072 with weight ten. The 3 dB count alone hides these changes.

![T12 level and error at 5 GHz](D5_T12.png)

### 7 GHz

Every trial passes against ordinary grid b. The choice of reference matters. At **20°/+60° HH** G12 W1 gives −50.449 dBsm against −47.586 on b (−2.863 dB, 21.717 down), −47.427 on fitted b (−3.022) and −41.734 on ordinary a (−8.715). The control range is 5.852 dB. G12 W1 loses four passes against fitted b and clears four misses against ordinary a compared with plain G12. Weight ten keeps the fine fitted error there at −2.795 dB. The [additional grid](../followup.md) tests this sensitivity separately.

G12 W1 reduces the median relative root discrepancy from 86.68% to 9.12% compared with ordinary b. Body and fin RMS at held sites fall from 0.16898 and 0.98418 to 0.00225 and 0.01435. Both held groups improve in every entry but only 224 of 432 exterior levels move closer. The maximum absolute error against ordinary b increases from 1.642 to 2.863 dB. The median scaled surface residual rises from roundoff to 0.0964% of the drive. These changes explain why a better interior check alone cannot settle an exterior comparison.

![G12 level and error at 7 GHz](D7_G12.png)

## Totals across three frequencies

Each row includes 1,296 samples. Count gains and losses against plain on the same basis and with the same reference. Each row counts one solution per sample. A split indicates that at least one of the four controls changes the 3 dB verdict.

|Trial|Miss b|Gain / loss|Miss fitted b|Miss a|Miss all four|Split|
|---|---:|---:|---:|---:|---:|---:|
|T12 plain|8|0 / 0|8|28|8|20|
|T12 W1|8|0 / 0|8|28|8|20|
|T12 weight ten|4|4 / 0|4|28|4|24|
|G12 plain|8|0 / 0|8|32|8|24|
|G12 W1|8|0 / 0|12|28|8|20|
|G12 weight ten|8|0 / 0|8|28|8|20|

[All totals](summary.csv) · [Ordinary grids agree within 0.5 dB](two_mesh.csv) · [Four controls agree within 0.5 dB](stable.csv) · [Region](region.csv) · [Held fields and depth counts](tables.md)

## Implementation checks and resources

The full-size direct column-pivoted QR checks on D at 5 GHz use T12 sector zero at weight one and G12 sector one at weight ten. They recover all 3,264 and 3,822 coordinates in their sectors. Relative errors are below 4.44 × 10⁻¹⁴ for currents, 2.72 × 10⁻¹⁴ for root fluxes and 1.47 × 10⁻¹⁵ for the sector contribution to the outgoing field. The largest estimated condition number across the projected solves is about 1.50 × 10⁶. These checks address the implementation of the discrete equations only.

One shared build took 927–949 CPU seconds including 29.4–30.5 seconds to form and propagate interior observations. The observation maps, drives and incident vectors occupy 80.2 MiB. The entire process peaked at 4,776–4,848 MiB. After the shared setup and plain solves, W1 added 5.03–5.41 CPU seconds for T12 and 6.67–7.71 for G12, including the common filters. Weight ten added another 2.68–2.97 and 3.57–4.04 seconds using those same filters. [Timings](timing.csv) include elapsed times and the separately timed QR checks. The process peaks occurred in assembly. No separate plain-only build was timed. The 7 GHz elapsed time includes a scheduling pause of about 227 seconds on the shared host.

The weight-one effect on exterior levels is much smaller here than on the 96 inch drawings at 10 GHz. Both geometry and frequency changed. Keep the two comparisons separate. No evidence here identifies a GRIM code defect.
