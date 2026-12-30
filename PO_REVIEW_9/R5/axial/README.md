# R5 follow-up · Axial spacing on the bare hull at 10 GHz

**With 789 meridian intervals both integration rules put all bare levels within 0.765 dB of direct GHOST, yet the weakest HH level still spans 1.093 dB over the four finer calculations.**

[Base orders](base_bare_10.png) · [Higher orders](high_bare_10.png) · [Signed levels and phase](levels.csv) · [Depth](depth.csv) · [Errors](summary.csv) · [Cost](timing.csv)

Run `bash PO_REVIEW_9/R5/axial/run.sh` from this checkout. Codex built the external quadrilateral electric-field solver and the control inputs outside GRIM. The comparison uses the [R5 smooth GHOST fields](../README.md) from the combined-field equation at 683 and 1,019 intervals. The latter is nominal. Their level ranges are below 0.029 dB, with maximum phase difference 0.335°. They do not bound shared bias or effects of the polygonal approximation. No physical measurement is available.

## A controlled refinement

Remove the fins from the 96 × 8 inch PEC hull. Hold the 96 angular cells fixed and increase axial resolution to 32, 40 or 48 intervals over the original 152.4 mm root length. The whole contour uses 527, 657 or 789 intervals. Nominal root spacing falls from 4.763 through 3.810 to 3.175 mm at a 29.979 mm wavelength. At each mesh use [graded integration](../../R1/AUDIT.md) with baseline Gauss orders 2/4/6 or 3/5/8. All calculations retain every angular index. The 32 baseline field comes from the filled shell before the four fin contributions in R5. Its timing includes the fin solve. The other five runs contain the bare shell only.

Azimuth is 0° through 355° by 5° from +x toward +y, elevation −60°, 0° or +60° from the waterline, VV and HH, nose along +z. There are only six distinct responses for the exact smooth shape. Counts retain azimuths to test numerical variation. Signed differences subtract smooth GHOST. Each smooth cut has 0 dB depth below its own peak. The depth groups below use the peak across all three elevations at that polarization.

|Meridian intervals|Panels / currents|Base max oblique error, dB / degrees|Higher max oblique error, dB / degrees|Max level change with order|Base / higher CPU seconds|Bare peak MiB|
|---|---:|---:|---:|---:|---:|---:|
|527|50,592 / 101,088|1.890 / 50.71|5.619 / 35.67|7.509 dB|From R5 / 81.19|3,305 higher|
|657|63,072 / 126,048|1.321 / 9.32|1.418 / 10.64|0.197 dB|53.17 / 122.83|5,110|
|789|75,744 / 151,392|0.765 / 2.08|0.684 / 8.86|0.439 dB|78.33 / 175.80|7,348|

For 0° azimuth, +60° elevation HH, nominal is −47.018 dBsm, 64.667 dB below the HH maximum, with 0.004 dB smooth range. At 527 intervals the base and higher levels are −45.127 (+1.890 dB) and −52.636 (−5.619). At 789 intervals they are −47.782 (−0.765) and −47.343 (−0.325). Only the 527 higher-order calculation missed 3 dB, at all 72 azimuths of that one response. There were zero misses among the other 360 samples in the 0–10, 40–50 and 50–60 dB depth groups. Across the four 657 and 789 solutions this same HH response alone exceeds a 0.5 dB range.

The 789 baseline run adds 25.16 CPU seconds and 2,238 MiB to the 657 run. Neither misses 3 dB. The oblique count over 0.5 dB falls from 144 to 72. Increasing integration order on the finest grid costs another 97.48 seconds with little extra peak memory, trades one 0.5 dB failure for another and raises the maximum phase discrepancy from 2.08° to 8.86°. On the coarser 527 mesh, integration alone can change a level by 7.509 dB. The evidence supports refining spacing and checking phase as well as level. The finned case remains unresolved.
