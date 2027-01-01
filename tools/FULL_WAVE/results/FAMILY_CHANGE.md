# Weak-return checks on the full supplied angle grid

Use the [retained fields, timing, processor and reference controls](FAMILY_ANGLE.md). The comparisons here use the same P80 reference and exclude the identical symmetry zeros from dB ratios. There are no additional electromagnetic solves.

## Apply the existing warning tests

Apply the [preselected rules](CALIBRATION.md) to explicit standard and fine runs. The grid called round permits circular resampling in both. Polygon keeps the original surface. These mesh choices and angular interpolation differ from a `verify` call. Use the actual signed changes on the requested axes. The measured errors use only the fine field. Count errors over 3 dB with no corresponding local flag even if the frequency has a global alert. Include flags on accurate samples to show their cost.

| Grid | Group | Rule | Count | ≤1 | >3 | Missed >1 | Missed >3 | Flags on ≤1 |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|
| polygon | main | point | 27563 | 27563 | 0 | 0 | 0 | 8 |
| polygon | main | angular | 27563 | 27563 | 0 | 0 | 0 | 8 |
| polygon | weak | point | 5145 | 5056 | 15 | 73 | 6 | 4 |
| polygon | weak | angular | 5145 | 5056 | 15 | 65 | 2 | 6 |
| round | main | point | 27563 | 27563 | 0 | 0 | 0 | 8 |
| round | main | angular | 27563 | 27563 | 0 | 0 | 0 | 8 |
| round | weak | point | 5145 | 5108 | 9 | 24 | 0 | 3 |
| round | weak | angular | 5145 | 5108 | 9 | 22 | 0 | 4 |

[Every error above 1 dB missed by the point rule](family_quiet.csv). An angular_flag of 1 means the extra angular test caught the sample.

## Test two changes to the fields

Project rotates the scattering matrix to local meridian polarizations, keeps both diagonal terms and discards both cross terms before rotating back. At an axial look use the mean of the two diagonal terms. This would be exact for an ideal round part. A finite polygon has only discrete mirror planes. Order p attempts a complex extrapolation F_f + (F_f − F_c) rᵖ/(1 − rᵖ), where r is the ratio of requested fine and standard edge targets. The meshes can have different edge patterns and the actual convergence rate is unknown. All changes are offline experiments. Neither is applied to the stored solutions.

| Grid | Transform | Method | In band | ≤1 | >3 | Worst dB | Weak | Weak >3 | Weak dB | Complex % | Leakage m |
|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| polygon | none | standard | 27,563 | 99.9311% | 0 | 2.3378 | 5,145 | 40 | 34.742 | 1.0959 | 0.0001415 |
| polygon | project | standard | 27,563 | 99.9311% | 0 | 2.3309 | 5,145 | 38 | 18.264 | 1.0959 | 2.296e-17 |
| polygon | none | fine | 27,563 | 100.0000% | 0 | 0.89772 | 5,145 | 15 | 7.9494 | 0.86268 | 5.825e-05 |
| polygon | project | fine | 27,563 | 100.0000% | 0 | 0.89951 | 5,145 | 13 | 7.0224 | 0.86268 | 2.317e-17 |
| polygon | none | order 1 | 27,563 | 99.9710% | 0 | 2.5447 | 5,145 | 26 | 10.347 | 1.1054 | 0.0002818 |
| polygon | project | order 1 | 27,563 | 99.9746% | 0 | 2.5447 | 5,145 | 18 | 5.8745 | 1.1054 | 2.371e-17 |
| polygon | none | order 2 | 27,563 | 100.0000% | 0 | 0.48288 | 5,145 | 3 | 4.9633 | 0.84733 | 0.0001205 |
| polygon | project | order 2 | 27,563 | 100.0000% | 0 | 0.48288 | 5,145 | 2 | 4.3768 | 0.84733 | 2.337e-17 |
| round | none | standard | 27,563 | 99.9528% | 0 | 2.3156 | 5,145 | 25 | 14.054 | 1.1005 | 6.12e-05 |
| round | project | standard | 27,563 | 99.9528% | 0 | 2.3122 | 5,145 | 21 | 13.49 | 1.1005 | 2.297e-17 |
| round | none | fine | 27,563 | 100.0000% | 0 | 0.88819 | 5,145 | 9 | 4.3206 | 0.35874 | 2.335e-05 |
| round | project | fine | 27,563 | 100.0000% | 0 | 0.88877 | 5,145 | 9 | 4.0999 | 0.35874 | 2.317e-17 |
| round | none | order 1 | 27,563 | 99.9673% | 0 | 2.5786 | 5,145 | 20 | 5.7277 | 1.0965 | 0.0001332 |
| round | project | order 1 | 27,563 | 99.9673% | 0 | 2.5786 | 5,145 | 19 | 6.2665 | 1.0965 | 2.368e-17 |
| round | none | order 2 | 27,563 | 100.0000% | 0 | 0.49998 | 5,145 | 0 | 2.5749 | 0.2253 | 5.698e-05 |
| round | project | order 2 | 27,563 | 100.0000% | 0 | 0.49998 | 5,145 | 0 | 2.6667 | 0.2253 | 2.335e-17 |

[Case by case table](family_change.csv). A projected zero follows from the assumed symmetry and supplies no independent information about accuracy. Keep the original leakage checks.

~~~bash
python -m checks.family_change
~~~
