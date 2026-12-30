# PO SOLVER CROSS REVIEW 3 (Codex) · R4 · Closed resin aircraft

**GRIM cannot represent the unbacked resin target, and replacing it with metal changes the measured level by more than 3 dB on 1,811 of 2,166 samples in band.**

The physical control is unusually useful. [Kelley et al., step 3](https://doi.org/10.47037/2020.ACES.J.351173) measured the printed aircraft, coated the models with conductive silver paint and measured them again. The 9.1875 in closed PRIME aircraft is uncoated resin in Austin IVB and metallized in IVA. The authors refer to the design as EXPEDITE-RCS in their paper.

For the **uncoated** model, UT Austin’s independent ARCHIE-AIM calculation differed from measurement by more than 3 dB on 97 of 2,166 samples (4.5%). It missed none of the 745 samples less than 10 dB below peak. Of the 97 misses, 88 were at least 20 dB down. The metallized measurement differed by more than 3 dB even on 560 of those 745 strong samples.

| GHz and azimuth plots | UT resin calculation, VV / HH | Metallized measurement, VV / HH |
|---|---:|---:|
| [2.58](IVB_2.58.png) | 9 / 0 | 339 / 314 |
| [5.12](IVB_5.12.png) | 21 / 11 | 315 / 278 |
| [7](IVB_7.png) | 23 / 33 | 293 / 272 |
| **In band, per 1,083** | **53 / 44** | **947 / 864** |
| [10.25, supplemental](IVB_10.25.png) | 45 / 30 | 267 / 257 |

Each frequency row counts absolute differences strictly over 3 dB out of 361 samples per polarization. Differences are the indicated level minus the IVB resin measurement. At 7 GHz and broadside, even the sign of the measured change depends on polarization.

| Azimuth | Elevation | Pol. | Resin dBsm | dB below peak | UT resin dBsm | UT Δ dB | Metallized dBsm | Metal Δ dB |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 90° | 0° | VV | −25.622 | 2.640 | −25.983 | −0.361 | −20.739 | +4.884 |
| 90° | 0° | HH | −25.408 | 4.930 | −25.274 | +0.133 | −35.937 | −10.529 |
| 135° | 0° | VV | −49.293 | 26.310 | −53.579 | −4.286 | −32.789 | +16.504 |

[All levels and signed differences](IVB_levels.csv) · [Misses by depth, including weak returns](IVB_depth.csv) · [Source inventory](../../PO_REVIEW_2/R5/inventory.csv)

## What the comparison tests

- **Model support.** IVB is a homogeneous dielectric with relative permeability 1. UT specifies relative permittivity 2.96 − 0.0963j, 2.91 − 0.0860j, 2.90 − 0.0822j and 2.88 − 0.0785j in the table’s frequency order. [GRIM’s material input](https://github.com/14cole/20261028_GRIM/blob/c7edff98ee165cc1e925faa015015b7656e497e1/GRIM_Backend/docs/PO_SOLVER.md#L235-L239) describes surface impedance over metal. It cannot model transmission through this solid dielectric. GHOST also needs a body of revolution. No PO, GHOST or Codex full-wave result is assigned to IVB. The measured metal control quantifies the cost of changing the physical target. There is no GRIM defect or remedy claim here.
- **Reference and mesh.** The UT Austin team provides both the measurements (`meas.m1`) and the separate frequency-domain integral-equation calculations (`ref`). They are external to GRIM. The published numeric cuts and problem sheet do not identify a specific ARCHIE-AIM mesh or its convergence error. No new mesh is needed to compare these archived results. The [earlier GRIM run](../../PO_REVIEW_2/R5_aircraft/README.md) used the metallized IVA target only.
- **Uncertainty.** There is one physical IVB model in the archive and no per-angle uncertainty column. The paper’s ±1 dB illustration in Fig. 3 concerns a different, approximately 18.4 in model at 7 GHz HH. It supplies no bound for these 9.1875 in data. The calculated differences include measurement and material uncertainty as well as any numerical error. Agreement with a calculation used to support the measurement campaign cannot independently establish instrument accuracy.
- **Grid.** Azimuth runs from +x at 0° through +y at 90° to −x at 180°, elevation 0°, VV and HH separately. Every second 0.25° observation lands exactly on the 0.5° computation grid. There is no angle fitting, calibration, interpolation, weak-level clipping or averaging. Depth is below the peak of each measured IVB frequency and polarization cut. The 10.25 GHz data are excluded from in-band counts.

## Repeat

Run from the review branch using the pinned GRIM revision `c7edff98ee165cc1e925faa015015b7656e497e1`, Python with NumPy and Matplotlib, and access to raw.githubusercontent.com.

```bash
python -B PO_REVIEW_3/R4/austin.py IVB
```

The script checks the [UT Austin license](AUSTIN_LICENSE.txt) before downloading the [authors’ pinned release](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks/Problem%20IV-PRIME%20Aircrafts), verifies SHA-256 digests, and regenerates both CSVs and the four figures. No additional restrictions are imposed. The in-band totals exclude 10.25 GHz even though the script reproduces that cut too.

![Resin aircraft, 7 GHz](IVB_7.png)
