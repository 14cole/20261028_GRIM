# PO SOLVER CROSS REVIEW 2 (Codex): R7

**Verdict.** Every PO error above 3 dB on this independent sphere set had less than 0.086 dB of spread across the three checks, so a 0.1 dB spread alarm missed every one and generated 152 false alarms per polarization.

## Independent check

Codex used four conducting spheres of 6, 17, 43 and 74 mm radius at 1.5, 3.5, 5.5 and 9.5 GHz. These radii and frequencies were absent from [R4](../R4/README.md). No model was fitted. Each had 24 azimuths from 0° to 345° by 15°, two elevations of 0° and 21°, and both VV and HH. The four radii provide four additional cases of one shape family. Repeated views of a sphere share the same physics.

The baseline was PO alone on 3,968 triangles in `c7edff98`. For each sample the three spreads were the absolute changes in dB from using 960 triangles, moving the azimuth by +1°, or raising the frequency by 1%. These are changes to one quantity at a time. The combined test flags any of the three above the stated threshold. A hit requires both an alarm and absolute error above 3 dB against the ideal sphere at the baseline frequency.

| Alarm when maximum spread exceeds | Hits | Missed errors | False alarms | Correctly left clear |
| --- | ---: | ---: | ---: | ---: |
| 0.1 dB | 0 | 240 | 152 | 376 |
| 0.5 dB | 0 | 240 | 8 | 520 |
| 1 dB | 0 | 240 | 0 | 528 |
| 3 dB | 0 | 240 | 0 | 528 |

Counts apply to each polarization separately. Mesh changes caused every alarm. Angle and frequency changes alone raised none at any threshold. Of 720 samples per polarization less than 10 dB below the individual sphere's four-frequency peak, 192 missed. All 48 between 20 and 30 dB down missed. There were no others. No display was added.

At radius 6 mm, 5.5 GHz, azimuth 120°, elevation 0°, VV, PO gave −43.15008 dBsm against −37.15165 dBsm from the independent Mie reference, a signed error of −5.99843 dB at 2.64861 dB below the peak. The mesh, angle and frequency changes were 0.05402, 0.00340 and 0.07706 dB. A nearly constant bias can survive all three checks. This is a counterexample to using stability as certification. No other shape family or confidence predictor is validated here.

![Level and error by azimuth](spread.png)

## Repeat

`python orchestration/reviews/po_round2_codex/R7/check_spread.py`

[All levels and spreads](looks.csv) · [Counts for every test](summary.csv) · [Script](check_spread.py)

Codex used [two evaluations of the Mie series outside GRIM](../R4/score.py). They agreed within 10⁻⁹ dB on every reference value. This checks only numerical agreement for the ideal metal sphere. The comparison includes faceting. It has no measurement uncertainty estimate.
