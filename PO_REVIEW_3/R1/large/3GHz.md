# R1 · 3 GHz on the 96 × 8 in example

**The two-equation screen retained 68 of 288 looks, and PO differed from all four full-wave calculations by more than 3 dB on the same ten retained looks.**

This is a partial numerical reference. [Geometry, field normalization, equations and storage](METHOD.md) · [All levels and signed errors](levels_3.csv) · [Depth counts](depth_3.csv) · [By elevation and polarization](cuts_3.csv) · [Cost and conditioning](cost_3.csv)

Codex built the external fourfold solver for the complete faceted PEC vehicle. PO uses the original 3,664 triangles with default bounces at c7edff98. The 3 GHz cuts use azimuth 0° to 355° by 5°, elevation 0° and 15°, VV and HH. Signed differences are PO minus finest electric-field integral equation (EFIE). Depth is relative to that EFIE cut peak. The main screen, as in [the measured almond study](../README.md), requires the full range across EFIE and combined-field integral equation (CFIE) on the two finest meshes to be at most 0.5 dB. No measurement of the finned vehicle is available.

## Sensitivity to the choice of reference

| Comparison | Samples with range ≤0.5 dB | Of these, PO vs fine EFIE over 3 dB |
|---|---:|---:|
| EFIE on 24,776 and 36,928 triangles | 208 | 104 |
| Both equations on those two meshes | 68 | 10 |
| Also require EFIE on 17,168 triangles | 47 | 3 |

The median absolute change on the last two EFIE meshes fell to 0.225 dB from [3.60 dB in Round 2](../../../PO_REVIEW_2/R4/README.md). Its 90th percentile and maximum are 1.031 and 2.390 dB. The median CFIE mesh change was 0.403 dB. Changing the equation alone on the finest mesh moved the median by 0.491 dB. The range across both equations on the two finest meshes has median 1.146, 90th percentile 3.192 and maximum 10.161 dB. These are observed numerical differences. Agreement cannot exclude shared error.

At 160°/0° VV, fine EFIE gave −14.426 dBsm, 26.026 dB down, barely 0.013 dB from the preceding EFIE result. CFIE on the same two meshes gave −17.859 and −16.632. Their combined range of 3.447 dB excludes this sample. PO was −22.190 (−7.765 dB vs fine EFIE).

## What PO missed

Among 68 retained looks PO was within 3 dB of all four solutions on 55, outside all four on 10, and inside the threshold for only some solutions on three. Against fine EFIE alone it missed 2/25 VV and 8/43 HH. All ten were low estimates. At 350°/15° HH, EFIE gave −9.801 dBsm at 22.466 dB down, CFIE −9.878 and PO −20.590 (−10.788 dB). The four-value range was 0.137 dB. At 165°/15° HH, EFIE gave −2.576 dBsm at 15.241 down, CFIE −2.654, PO −6.191 (−3.615 dB) with a 0.163 dB range.

| Depth | Screened PO misses | Other disagreements |
|---|---:|---:|
| 0 to <10 dB | 0/10 | 0/2 |
| 10 to <20 | 4/22 | 6/10 |
| 20 to <30 | 6/23 | 56/82 |
| 30 to <40 | 0/12 | 70/110 |
| 40 to <50 | 0/1 | 10/16 |
| Total | 10/68 | 142/220 |

The 220 excluded samples include 126 of 139 at least 30 dB down. The retained subset is biased toward stronger returns. Its miss rate cannot be extended to the whole cut. The total disagreement with fine EFIE is 152/288.

![3 GHz full-size levels and signed differences](cuts_3.png)

## Cost and repeat

The 36,928 triangles give 55,392 RWG unknowns. The median and maximum edges were 0.114 and 0.201 wavelengths. The finest EFIE and CFIE runs took 650.4 and 975.1 s with peak process memory of 6,870 and 9,844 MiB. The smallest reciprocal condition estimates were 2.91 × 10⁻⁶ and 3.05 × 10⁻⁴. Three workers per call on a shared four-core Linux machine, with overlapping jobs. These are wall times for individual solves under load. Run them sequentially for reproduction.

Run `bash PO_REVIEW_3/R1/large/run.sh 3` from the review root. For the saved fields only use `python -B PO_REVIEW_3/R1/large/compare.py 3`.
