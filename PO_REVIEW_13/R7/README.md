# R7 · A narrow change 28 kHz above 10 GHz

**At 10.000028 GHz the polygonal ±6 contribution exceeds the smooth +60° VV control by 23.329 dB, and direct integration confirms the excursion at two far orders.**

[Frequency scan](scan.png) · [Azimuth cuts at +28 kHz](azimuth.png) · [Frequency data](scan.csv) · [Points with smooth comparisons](sampled.csv) · [Depth by frequency sample](depth.csv) · [Azimuth data](azimuth.csv) · [Depth at +28 kHz](az_depth.csv) · [Independent checks](audit.csv) · [Timing](timing.csv)

Run `bash PO_REVIEW_13/R7/run.sh` in the review checkout or verify the saved data with `python -B PO_REVIEW_13/R7/check.py`. Codex built the single-pair driver, projected far integrals, scan and magnetic calculation outside GRIM. The smooth electric and combined controls use the pinned GHOST operators. All are numerical. The test concerns a complex angular contribution to the **bare hull**. It cannot determine the total by itself.

## Locate and independently check the change

Keep [R1's 96 × 8 inch PEC drawing A](../R1), 871 × 96 bare wall with 167,136 currents, 1,741 per angular block. Use angular pair ±6 only, drive and observation order 4. Q246 and Q346 have far order 2 and 3, near 4 and singular 6. Also assemble Q446 directly at 10 GHz and at the Q346 sampled maximum. The nose points along +z. The scan is at 0° azimuth from +x, elevations −60°, 0° and +60° from the waterline, VV and HH. At +28 kHz evaluate the whole azimuth range from 0° to 355° by 5° toward +y, retaining the 432 samples. Depth uses the peak of the smooth pair across elevations for that polarization. The smooth hull is rotationally symmetric. A miss uses the unrounded absolute level difference strictly above 3 dB.

The [frequency calculation](scan.py) assembles five matrices per rule at −5, −1, 0, +1 and +5 MHz. Remove the leading axial propagation phase with exp(i Δk |zᵢ − zⱼ|) using axial edge locations, interpolate those matrix entries by a fourth-degree polynomial, then put back the phase. Evaluate the drive directly and factor a new matrix at every sampled frequency. The solution and condition number are never interpolated. The scan includes a 20 kHz grid over ±500 kHz, extra points for comparison, then a local 2 kHz grid over ±24 kHz around the largest coarse condition estimate per rule. Each rule has 81 distinct frequencies. The two local refinement bands differ.

At an unused frequency of 9.9995 GHz both matrices agree with direct assembly to within 1.52 × 10⁻¹⁴ in relative Frobenius norm. The [direct far integrator](../R1/project.cpp) also rebuilt Q346 at the selected offset of +28 kHz. Across 13 checks including interpolation nodes the worst relative discrepancy is 1.44 × 10⁻¹¹ in the complex response and 3.01 × 10⁻¹⁰ in the condition estimate. The checks support the scan at those samples. They do not bound error between them.

|Rule|Highest sampled condition estimate|Offset at maximum|At +28 kHz|
|---|---:|---:|---:|
|Q246|194,389|+106 kHz|189,667|
|Q346|16,238,902|+28 kHz|16,238,902|
|Q446|Only two samples| |13,962,155|

For Q346 the estimated one-norm condition is above eight million from +20 to +34 kHz on the sampled grid. At −1 and +1 MHz it is 66,256 and 70,029. Its +60° VV coefficient norm rises from 5,095 at the center to 33,648 at +28 kHz. Linear residuals remain below 6 × 10⁻¹⁴. The peak location is a sampled value. These observations establish numerical sensitivity and do not identify a physical resonance.

## Compare with smooth calculations

Use the [R2 controls](../R2) at 11 frequencies plus a separate [smooth solve](smooth.py) exactly at the offset found on the polygon. The 1,019-interval combined and electric controls and the 1,480-node independent magnetic calculation span at most 0.02047 dB and 0.555° at that offset.

|0° azimuth, +28 kHz|Combined dBsm|Depth / spread dB|Q246 dBsm (Δ)|Q346 dBsm (Δ)|Q446 dBsm (Δ)|
|---|---:|---:|---:|---:|---:|
|+60° VV|−43.815|55.005 / 0.015|−46.201 (−2.386)|−20.485 (+23.329)|−21.725 (+22.089)|
|+60° HH|−45.144|53.891 / 0.020|−45.809 (−0.665)|−31.159 (+13.986)|−32.202 (+12.942)|

Q346 phase errors are +82.224° and +61.684°. At 10 GHz Q346 was −42.138 dBsm (+1.677) in VV and −52.532 (−7.388) in HH. The corresponding smooth nominal levels change by under 0.0002 dB over the 28 kHz step. The peak remains sensitive to integration, with the VV level changing by −1.240 dB from Q346 to Q446 at this frequency.

At +28 kHz Q246 has zero misses in 432 pair samples. Q346 loses every one of the 144 samples 50–60 dB down with zero gains. Each is a repetition of VV or HH at +60°. Both settings have zero misses among 144 samples under 10 dB down and 144 at 20–30 dB. For the distinct 0° samples with smooth comparisons, Q246 misses 0/66, Q346 3/72 and Q446 3/12. The denominators differ because only Q346's local scan contains the precise peak and Q446 is a two-frequency check. The single-frequency azimuth table gives the matched Q246 comparison at +28 kHz.

Q246 and Q346 scans cost 80.70 and 81.34 CPU seconds, about 556 MiB each after assembly. The 13 direct checks including matrix construction took 52.85 and 209.99 CPU seconds respectively, with the center runs reusing R1. The separate direct Q446 at +28 kHz took 83.53 CPU seconds and 180 MiB. The three smooth calculations there took 46.12 CPU seconds together, about 1,199 MiB peak. This is an external reference diagnostic. A coarser setting's smaller discrepancy here cannot justify adopting it as a remedy.
