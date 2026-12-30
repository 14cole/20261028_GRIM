# R1 · 10 GHz on the 96 × 8 in example

**The 10 GHz full-wave result is unresolved. Two refinements differed by 5.75 dB at the median, and only 15/288 samples moved by 0.5 dB or less.**

[Geometry, solver, axes, memory model and uncertainty](METHOD.md) · [Levels](levels_10.csv) · [Counts by depth](depth_10.csv) · [By elevation and polarization](cuts_10.csv) · [Costs and conditioning](cost_10.csv)

Codex ran the external fourfold EFIE solver on 17,168 and 24,776 triangles at 10 GHz. The unchanged GRIM PO result has 3,664 triangles. All use azimuths 0° to 355° by 5°, elevations 0° and 15°, VV and HH. No CFIE or measurement is available here. The median and maximum edges on the finer mesh are 0.520 and 0.865 wavelengths. This is too coarse to trust the current representation and integration over a panel.

- At 240°/0° HH, the coarse result was +16.369 dBsm and the finer one −13.428, a −29.797 dB change. The latter is 31.947 dB below its cut peak. PO gave −22.331 (−8.903 dB against finer EFIE).
- At 0°/0° HH the two EFIE levels were +18.617 and +18.519 dBsm, only 0.098 dB apart. PO gave +15.414 (−3.106 dB against finer EFIE, 0 dB down). Agreement of these two coarse solutions cannot establish physical error.

The 90th percentile absolute mesh change was 18.220 dB. The [previous grids](../../../PO_REVIEW_2/R4/README.md) gave 7.33 dB at the median and 19.53 dB at the 90th percentile. Neither grid sequence establishes a reference. The 15 near-agreements include 4 VV and 11 HH, of which 3 VV and 10 HH differ from PO by over 3 dB.

| Depth of finer EFIE | PO vs finer EFIE over 3 dB |
|---|---:|
| 0 to <10 dB | 12/20 |
| 10 to <20 | 95/103 |
| 20 to <30 | 112/126 |
| 30 to <40 | 29/32 |
| 40 to <50 | 7/7 |
| All | 255/288 |

The table measures disagreement between two calculations. No count of physical PO misses or frequency trend follows. Wall times were 77.0 and 301.3 s with two workers under concurrent load, peak 1,854 and 3,430 MiB. Even the optimistic all-edges-at-most-λ/10 example in the [storage calculation](storage.csv) would need over 1,000 GiB for this in-memory EFIE implementation and the full set of loads. No universal accuracy criterion is assumed.

![Each level and signed difference at 10 GHz](cuts_10.png)

Run `THREADS=2 bash PO_REVIEW_3/R1/large/run.sh 10` on Linux. To rescore the stored fields only run `python -B PO_REVIEW_3/R1/large/compare.py 10`.
