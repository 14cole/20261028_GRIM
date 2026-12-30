# R1 · 5 GHz on the 96 × 8 in example

**At 5 GHz only 39/288 looks met the two-equation numerical screen. PO missed three of those against all four reference calculations, including the two HH broadside peaks.** The evidence does not establish a general improvement with frequency.

[Method, solver and memory model](METHOD.md) · [All levels and signed differences](levels_5.csv) · [Counts by depth](depth_5.csv) · [By elevation and polarization](cuts_5.csv) · [Cost and conditioning](cost_5.csv)

Codex ran the external fourfold full-wave solver on the entire bare conductor. GRIM PO used the original 3,664 triangles with automatic bounces. The nose is at +y. Azimuths 0°–355° by 5°, elevations 0° and 15°, VV and HH. Signed differences are PO minus finest EFIE. Depth uses the peak over azimuth at fixed elevation and polarization.

## How much of the reference survives?

| Numerical range ≤0.5 dB | Retained | PO vs finest EFIE over 3 dB |
|---|---:|---:|
| EFIE on 24,776 and 36,928 triangles | 121 | 43 |
| EFIE on those two meshes plus 17,168 | 40 | 14 |
| EFIE and CFIE on 24,776 and 36,928 | 39 | 3 |
| All five calculations | 21 | 1 |

The third row is the same test as at [3 GHz](3GHz.md). Only 21 samples occur in both the second and third rows. The last EFIE mesh change had median 0.734 dB, 90th percentile 2.605 and maximum 10.360. The four-solution range had median 2.093, 90th percentile 6.585 and maximum 14.346 dB. The finest grid has a median edge length of 0.190 wavelength, maximum 0.335. Shared discretization or quadrature error remains possible. This is a partial numerical reference with no measured error bound.

At 0° and 180° azimuth, elevation 0° HH, fine EFIE and CFIE both gave +10.528 dBsm, at peak, with range 0.161 dB across the four included solutions. PO gave +5.960 (−4.567 dB). The coarsest EFIE mesh gave +9.826, so neither sample passes the stricter all-five range test. Both directions are related by symmetry.

At 20°/15° HH, fine EFIE gave −10.965 dBsm, 26.947 dB down, CFIE −11.080, PO −17.241 (−6.276 dB). The range including the coarsest mesh was 0.447 dB. At 95°/0° VV, PO was within 3 dB of fine EFIE, but the reference spread was 14.346 dB. There is no defensible pass or fail at that angle.

Of the 39 retained, 34 are within 3 dB of every included solution and three are more than 3 dB away from all four. Two are within 3 dB of fine EFIE but disagree with at least one other calculation. The nominal counts are 0/18 VV and 3/21 HH. Across the entire cut 151/288 differ from fine EFIE by over 3 dB. Of those, 148 lie outside the screen.

| Depth | Screened misses | Other disagreements |
|---|---:|---:|
| 0 to <10 dB | 2/11 | 0/2 |
| 10 to <20 | 0/15 | 2/9 |
| 20 to <30 | 1/11 | 29/46 |
| 30 to <40 | 0/2 | 66/118 |
| 40 to <50 | — | 46/67 |
| 50 to <60 | — | 4/6 |
| 60 to <70 | — | 1/1 |

![5 GHz levels and signed differences](cuts_5.png)

## Matched 3 and 5 GHz comparisons

Of 288 common angle and polarization samples, only 25 pass the two-equation screen at both frequencies. Six misses at 3 GHz moved inside 3 dB and three other samples moved out. Absolute error fell on 12/25. Including the coarsest mesh in the screen at both frequencies leaves 16 samples with one miss apiece. None of these subsets establishes the behavior of the full cut. The [10 GHz experiment](10GHz.md) has only two EFIE grids. Adding that weaker test to the main screen leaves just three samples, all HH.

| Matched polarization | Count | 3 GHz misses | 5 GHz misses | Smaller absolute error at 5 GHz |
|---|---:|---:|---:|---:|
| VV | 9 | 2 | 0 | 5 |
| HH | 16 | 4 | 3 | 7 |
| Total | 25 | 6 | 3 | 12 |

[Matched rows](matched.csv) · [Sensitivity to the choice of screen](matched_counts.csv)

![Both frequencies and their signed differences with shared looks marked](matched.png)

## Repeat

The finest mesh has 55,392 unknowns. With two workers the 5 GHz EFIE took 516.2 s, peak RSS 6,963 MiB including a 2,926 MiB disk-backed sector matrix. CFIE took 480.4 s with four workers, peak 9,841 MiB. Times reflect differing thread counts and host load. Minimum reciprocal condition estimates were 9.03 × 10⁻⁷ and 3.79 × 10⁻⁴.

From the review root with the R1 dependencies run `bash PO_REVIEW_3/R1/large/run.sh 5 && python -B PO_REVIEW_3/R1/large/matched.py`. This uses three workers per solve by default, and the saved 3 and 10 GHz cuts for matching. Allow 3 GiB of temporary disk for the fine EFIE sector matrix. To rescore all saved fields run `python -B PO_REVIEW_3/R1/large/compare.py 3 5 10 && python -B PO_REVIEW_3/R1/large/matched.py`.
