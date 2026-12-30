# R10 · A square duct with two turns

**Automatic recovered five one-bounce misses and lost three passes on 244 settled mouth-sector samples, leaving 123 over 3 dB from Codex's full-wave reference.**

| GHz | Settled / total | One-bounce misses | Automatic misses |
|---|---:|---:|---:|
| 1 | 70/70 | 54 | 56 |
| 3 | 62/70 | 8 | 9 |
| 5 | 60/70 | 53 | 50 |
| 10 | 52/70 | 10 | 8 |

Automatic missed 74/128 settled VV and 49/116 settled HH samples. By depth, it missed 106/204 within 10 dB of the peak and 17/40 from 10 to 20 dB down. All four samples at 20–30 dB down failed the reference screen. Including unsettled rows, both settings missed 136/280. Requiring both PO settings to be mesh-stable as well as the reference left 209 samples, with 103 misses for one bounce and 102 for Automatic.

At 5 GHz, 70° azimuth, 0° elevation, HH, the 1,404-triangle EFIE gave −23.3171 dBsm, 4.0615 dB below peak. The last EFIE movement was 0.0472 dB and the range across both formulations and both meshes was 0.3287 dB. The 624-triangle PO results were −28.7961 dBsm (−5.4790 dB) for one bounce and −29.2388 dBsm (−5.9217 dB) for Automatic.

At 10 GHz and the same look the 2,496-triangle EFIE gave −36.0528 dBsm, 19.4091 dB below peak. The last EFIE movement was 0.0521 dB and the four-level range was 0.2733 dB. PO gave −30.8212 dBsm (+5.2317 dB) and −30.8015 dBsm (+5.2513 dB), respectively.

The fine PO sweep took 0.57 s for one bounce and 6.49 s for Automatic, which reached its 50-reflection cap. Process peak rose from 93.25 to 93.94 MiB over those two runs. Absolute error increased on 131/244 settled samples. The additional 10 GHz full-wave check took 18.66 s and peaked at 998 MiB. The test shows a method limitation on this control. It identifies no new code defect.

![Level and error across the waterline at 5 GHz](bend_5.png)

## Test geometry

The conducting block is 40 × 30 × 30 mm, centered at the origin. A 10 × 10 mm square opening faces +x. From the mouth at x = 20 mm the cavity runs 10 mm straight, shifts 5 mm toward +y over the next 10 mm and runs another 10 mm straight to a flat conducting termination. All sections normal to x have the same dimensions. This gives two 26.565° turns and a lateral offset. The geometry is a small piecewise planar S bend. Its enclosed conducting volume is 33,000 mm³. The script verifies that volume and the full-wave mesh routine requires every edge to be paired with opposite orientations.

At 1, 3, 5 and 10 GHz the opening spans only 0.033, 0.100, 0.167 and 0.334 free-space wavelengths. The first cutoff of an empty uniform straight square guide of this width would be about 15 GHz. The termination, turns, rim and exterior all contribute to the result. It is a whole-object test of a small cavity. It cannot characterize a large propagating duct, attribute the errors solely to the turns or establish an effective treatment of general inlets.

## Calculation and screening

Codex built the independent closed-surface reference outside GRIM in [the earlier review](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). It uses RWG edge currents, a dense electric-field equation (EFIE) and an equal-weight combined equation (CFIE). These share geometry, some quadrature and radiation code. There are no measurements. GRIM c7edff98 supplies only the PO results. Its round-body detector returned no outline for either mesh, as expected.

Each of 78 parallelograms is split into 2n² triangles. At n = 1, 2, 3 the surfaces have 156, 624 and 1,404 triangles with 234, 936 and 2,106 unknowns. Another 10 GHz run at n = 4 uses 2,496 triangles and 3,744 unknowns because only 20/70 mouth samples passed the initial check at that frequency. The surface is identical at every subdivision.

The reference is the finest EFIE at each frequency. A sample settles if the **entire range** of EFIE and CFIE on the two finest grids is at most 0.5 dB. This range is an uncertainty indicator, with no guarantee against shared errors. Each PO run uses all four frequencies together, 0° to 355° azimuth from +x toward +y every 5°, elevation 0°, VV and HH. The mouth sector has positive x component, excluding 90° and 270°. PO uses n = 2, with n = 1 for sensitivity. Both stable also requires at most 0.5 dB of PO movement. Signed error is PO minus EFIE. Depth uses the frequency's largest reference over both polarizations and the complete azimuth sweep. A miss is strictly over 3 dB in absolute value. Crosses mark references outside the 0.5 dB screen. All rows remain available.

[1 GHz](bend_1.png) · [3 GHz](bend_3.png) · [5 GHz](bend_5.png) · [10 GHz](bend_10.png) · [Per-look levels](levels.csv) · [Counts and depths](counts.csv)

## Repeat

Run from the repository root with Linux, CPython, g++, the GRIM dependencies and Git. The script retrieves the pinned reference source from this repository if needed and builds in temporary storage. No GRIM code changes are required.

```sh
bash PO_REVIEW_2/R10_bend/repeat.sh
```

To replay just the analysis, run `python PO_REVIEW_2/R10_bend/analyze.py`. Wall times are single observations on a shared machine, one worker per solve. Peak memory is the resident high-water mark through each row.

[Full-wave fields](reference.csv) · [Additional refinement](reference10.csv) · [Diagnostics](diagnostics.csv) · [Additional diagnostics](diagnostics10.csv) · [PO fields](tab.csv) · [Timings](costs.csv)
