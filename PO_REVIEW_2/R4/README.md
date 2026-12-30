# R4 · The full-size reference did not converge

**The fourfold solver ran all three frequencies, but the calculations do not establish whether PO improves with frequency.** The putative reference moved by more than the entire 3 dB target on the median sample, even at 3 GHz.

| GHz | Median last movement | 90th percentile | Worst | Last two within 0.5 dB | All three within 0.5 dB | PO vs final mesh over 3 dB |
|---|---:|---:|---:|---:|---:|---:|
| [3](cuts_3.png) | 3.60 | 11.50 | 20.89 | 41/288 | 11/288 | 186/288 |
| [5](cuts_5.png) | 5.50 | 13.80 | 30.96 | 12/288 | 1/288 | 238/288 |
| [10](cuts_10.png) | 7.33 | 19.53 | 39.76 | 11/288 | 0/288 | 283/288 |

The last column is disagreement between two estimates. Counting these as physical PO misses would mislead. Only HH appears among the 12 samples passing the three-mesh screen. Even that screen cannot exclude shared discretization error or an interior resonance.

At 3 GHz, 5° azimuth and 0° elevation VV, successive EFIE levels were +3.969, −1.034 and −1.032 dBsm. PO gave −9.806 dBsm (−8.774 dB relative to the last mesh, 12.742 dB below its peak). The final movement of 0.002 dB hides a 5.003 dB range. At 15°/0° HH the levels were −6.791, −6.380 and −6.528 dBsm. PO gave −12.536 (−6.009 dB at 23.634 down). The last change was 0.148 dB and the total range was 0.411 dB. Three of the eleven at 3 GHz disagreed by more than 3 dB.

[All samples](levels.csv) · [Summary](summary.csv) · [Depth and polarization](depth.csv)

## Experiment

Scale GRIM's [uncoated example](../../GRIM_Backend/po/example/README.md) by 1.6 along +y and 4/3 in the other directions. Length 96 in, body diameter 8 in, four fins. GRIM's actual PO calculation at c7edff98 uses the original 3,664 triangles at the new dimensions, default bounces, a separate call per frequency, azimuths 0° to 355° in steps of 5°, elevations 0° and 15°, VV and HH. Depth uses the maximum of the last EFIE cut over azimuth for each frequency, elevation and polarization. Signed differences are PO minus final EFIE. The figures show all three meshes and PO, then the differences from the finest calculation.

Codex built the [cyclic electric-field integral equation solver](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell) outside GRIM. It shares the Exodus reader. Before scaling, bisect edges longer than 48 mm, 30 mm, or 48 mm followed by a second pass at 35 mm. This keeps the faceted surface and yields 7,440, 10,000 and 14,712 triangles. The second and third meshes are not nested. The meshes have 11,160, 15,000 and 22,068 electric-current unknowns. The solver checks quarter-turn connectivity, keeps the signs of rotated basis functions and solves all four azimuthal symmetry blocks. The largest block has 5,517 unknowns.

| GHz | Final median / maximum edge in wavelengths | Final EFIE wall s | Peak MiB | Minimum block reciprocal condition estimate | PO wall s |
|---|---:|---:|---:|---:|---:|
| 3 | 0.282 / 0.560 | 214.8 | 3,652 | 3.00 × 10⁻⁶ | 9.3 |
| 5 | 0.469 / 0.933 | 178.3 | 3,652 | 1.09 × 10⁻⁶ | 16.4 |
| 10 | 0.939 / 1.866 | 166.6 | 3,651 | 4.25 × 10⁻⁸ | 17.2 |

One BLAS thread, 16 GiB Linux guest with concurrent work. EFIE includes native compilation. Differences in run times between frequencies do not measure solver scaling. The edge lengths make underresolution explicit. Good reciprocity cannot rule it out.

Even one additional uniform subdivision of each final triangle into four would require 88,272 edge unknowns. The current implementation's complex-double array of one sector against the full mesh would take 31.17 decimal GB by itself. This exceeds the available memory before factorization, and finer meshes would still require a convergence test. No compressed solve was validated here. Absolute uncertainty remains unknown.

Run `bash PO_REVIEW_2/prior.sh R4` from this branch on Linux with g++, project dependencies and Exodus support. Replay only the comparisons with `python PO_REVIEW_2/R4/analyze.py`.
