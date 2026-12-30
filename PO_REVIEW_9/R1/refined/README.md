# R1 follow-up · A weak 5 GHz exception

**The reduced solver is 3.508–4.088 dB low against all four fine whole-surface calculations at one repeated look, though the 0.580 dB spread still exceeds the 0.5 dB criterion.**

[Independent levels](control_full_5.png) · [Tab](trial_full_5.png) · [Coupled grids](solvers_full_5.png) · [Bare-field adjustment](adjust_full_5.png) · [Every sample](levels.csv) · [Depth](bands.csv) · [Gains and losses](comparisons.csv) · [Timing](timing.csv)

Run `bash PO_REVIEW_9/R1/refined/run.sh` from this checkout. [The primary report](../README.md) and [solver checks](../AUDIT.md) describe the full-size conductor, earlier meshes, independent implementation by Codex outside GRIM, phases and conventions. No measurement sets an absolute error bound.

I ordered two more whole-body solves after finding the four discrepancies. This is a second, finer screen, reported separately from the original six-level test. Keep all four full-size meshes with at least 20 intervals along the root. Both new runs use the graded integration near slender cells. One raises all baseline orders at 33,360 panels and 66,624 unknowns. The other doubles the angular mesh at the same axial stations, reaching 65,120 panels and 130,048 unknowns. The original C and D have 33,360 and 40,320 panels. D remains nominal. The two additional runs cost 97.98 and 105.47 CPU seconds, with process peaks of 2,139 and 4,261 MiB.

## Where the methods disagree

At 5 GHz, 65° azimuth, −60° elevation, VV, D gives −39.115 dBsm at 21.456 dB below the VV cut peak. C gives −38.844, the higher integration −39.008 and twice the angular resolution −39.424. The same comparison repeats at 155°, 245° and 335° by symmetry.

|Method|dBsm|Method minus D, dB|
|---|---:|---:|
|PO, 14,752 triangles|−34.708|+4.408|
|Tab GHOST option|−23.302|+15.814|
|Reduced, 3,136 band triangles|−42.932|−3.817|
|Coupled, 4,896 band triangles|−41.418|−2.302|
|Coupled, 6,864 band triangles|−41.087|−1.971|
|Reduced plus smooth bare minus coupled bare|−39.582|−0.467|

These four differences are robust to the choice among the finer whole-body grids. They do not qualify as settled truth. The earlier coarser set spanned 2.534 dB at this look. That set included levels closer to the reduced estimate.

## Coverage

The same azimuth 0° through 355° by 5°, −60°/0°/+60° elevation and VV/HH give 432 samples. Of them 420 meet the finer 0.5 dB criterion, including all 240 from the primary check. This adds 180 eligible comparisons without changing the nominal result or dropping any weak sample from the data. Among the 420, PO misses 200, the option 144 and the reduced solver zero. Within 10 dB of peak these counts are 184, 120 and zero of 384. At 10–20 dB down they are 16, 24 and zero of 36. The 12 excluded samples include the four reduced discrepancies over 3 dB. Against D over all 432 the respective counts are 212, 156 and four.

The bare-field adjustment adds 58.65 CPU seconds at 5 GHz and raises the largest process peak from 501 to 1,087 MiB. It moved the four exceptions within 3 dB against all four references but increased absolute error versus D on 188/432. On the 420 screened samples it improved the count over 0.5 dB from 40 to 32 and brought no additional result inside 3 dB. This fixed example alone cannot justify a correction.
