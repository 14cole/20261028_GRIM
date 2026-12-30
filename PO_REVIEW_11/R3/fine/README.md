# R3 follow-up · Higher resolution with angular blocks on disk

**At 10.05 GHz the 922-interval mesh came within 1.541 dB of the smooth control, yet the weak +60° HH return moved another 1.339 dB from the 789-interval result.**

[9.95 GHz](levels_9.95.png) · [10 GHz](levels_10.png) · [10.05 GHz](levels_10.05.png) · [All signed levels](levels.csv.gz) · [Counts](summary.csv) · [Depth groups](depth.csv) · [Grid changes](attribution.csv) · [Angular contributions](harmonics.csv.gz) · [CPU time and memory](timing.csv)

Use `bash PO_REVIEW_11/R3/fine/run.sh` from the review checkout. The solver uses about 3.82 GB of temporary disk for 789 intervals and 5.22 GB for 922, released at exit. For the saved data run `python -B PO_REVIEW_11/R3/fine/check.py`. Codex built the quadrilateral solver and the storage change outside GRIM. GHOST supplies the direct smooth controls via [R2](../../R2) and [Round 9](../../../PO_REVIEW_9/R5). This comparison has no measurement or absolute error bound.

## Controlled refinement

This follow-up specifically tests the 10.05 GHz weak HH miss in [R3](../README.md), plus the opposite offset at 9.95 GHz. After seeing how far the 10.05 GHz level moved, I added a 922-interval check at that frequency only. This is an exploratory test selected from the earlier results. The 10 GHz B789 field comes from the archived [Round 9 calculation](../../../PO_REVIEW_9/R5/axial) before the storage change. It does not include per-order amplitudes.

The bare PEC hull is 96 inches long and 8 inches across, pointing along +z. Azimuth runs from +x toward +y in 5° steps from 0° to 355°, elevation −60°, 0° and +60° from the waterline, VV and HH. The same 96-sided polygon gains meridian intervals from 657 to 789, with 75,744 panels and 151,392 unknowns at the finer setting. B922 has 88,512 panels and 176,928 unknowns. All three grids use R3's graded baseline integration and all angular harmonics. Signs subtract the smooth GHOST control with eight nominal elements per wavelength. The other smooth control uses ten at both offsets and twelve at 10 GHz. All azimuths on a smooth cut coincide. Depth uses the maximum across elevations at each frequency and polarization. Counts over 3 dB use unrounded absolute differences. Repeated azimuths yield only six distinct smooth responses per frequency.

The [slab calculation](fine.py) assembles at most 96 meridian panels of test functions at once against every source. It shifts one contribution on a shared meridional edge, transforms the interactions by angular index, then adds the rows to separate blocks in a temporary file. Contributions to the same circumferential edge in adjoining slabs sum before factorization. Each solve loads the complete angular block. There is no low-rank approximation or harmonic cutoff.

At 10.05 GHz the 330-interval comparison reproduces [R3's full in-memory assembly](../shell.py) within 1.17 × 10⁻¹⁵ m per order and 2.72 × 10⁻¹⁵ m for the total field. CPU time went from 12.02 to 13.20 seconds and peak process memory from 1,325 to 540 MiB. This checks the storage change on a smaller problem. File caching can still use additional system memory.

## Changes on the weak HH cut

[Gaps between the two finest meshes](last_pair.csv.gz) · [Counts by depth](last_depth.csv)

At azimuth 0° and elevation +60° HH the smooth level, depth below its polarization peak and inter-grid range are shown alongside the polygonal results. Parentheses subtract the nominal smooth control in dB and degrees. Every smooth azimuth cut has 0 dB depth relative to its own maximum.

|GHz|Smooth dBsm|Depth / range dB|B657 dBsm (Δ dB, Δ phase)|B789 dBsm (Δ dB, Δ phase)|
|---|---:|---:|---:|---:|
|9.95|−50.561|68.187 / 0.004|−48.584 (+1.977, −19.14°)|−50.447 (+0.114, −9.25°)|
|10|−47.022|64.672 / 0.004|−48.339 (−1.317, −9.32°)|−47.782 (−0.760, −0.49°)|
|10.05|−47.561|65.225 / 0.003|−55.398 (−7.837, −10.08°)|−50.441 (−2.879, +4.10°)|

B789 was within 3 dB of both smooth controls on all 1,296 samples, yet on this one response it moved −1.863, +0.556 and +4.958 dB from B657. All three changes exceed 0.5 dB. The other five responses changed by at most 0.214 dB. In the 10.05 GHz +60° HH change the order 9 pair contributed 0.406 mm, 64.7% of the summed magnitudes of the changes by order. Order 9 led all four oblique changes at 10.05 GHz but only the HH changes at 9.95 GHz.

Across frequencies B789 gained 72 passes and lost zero relative to B657. Its absolute level error worsened on 288 samples, counting all azimuths. B657 missed 72/216 at 60 to under 70 dB down. Both grids missed zero of 432 under 10 dB, 360 at 40 to under 50 dB and 288 at 50 to under 60 dB. The two new B789 runs together cost 160.32 CPU seconds against 98.29 for B657. Process peaks on these runs were 1,191 versus 5,110 MiB. The original in-memory B789 at 10 GHz took 78.33 CPU seconds and 7,348 MiB. The [timings](timing.csv) cover the new runs only.

## Final check at 10.05 GHz

B922 gave −49.102 dBsm at 0°/+60° HH, a signed error of −1.5405 dB and +5.18° against the smooth control. The change from B789 was +1.339 dB and +1.09°. The other five levels changed by less than 0.054 dB each. B922 reduced absolute level error on all 432 samples, gaining and losing zero 3 dB passes versus B789. Phase error increased on the weak HH response. At both offsets, order 9 led the HH changes on the last refinement. At 10.05 GHz, order 0 led the −60° VV change and order 3 led the +60° VV change. The largest condition estimate on B922 was 1.15 × 10⁶ on order 6, with relative residuals below 2.3 × 10⁻¹³.

This check took 129.05 CPU seconds and 1,384 MiB, an increase of 50.78 seconds and 193 MiB over B789 at the same frequency. The plots focus on B527 and finer. The tables retain B330 for comparison with [R3](../README.md). The summary counts gains, losses and increases in absolute error relative to B657 throughout. The last-pair table compares B657 and B789 at 9.95 and 10 GHz and B789 and B922 at 10.05 GHz.

The two finest grids agree to 0.5 dB on 360/432 samples at each frequency. The remaining 72 each time are repeats of +60° HH. Keep that look unresolved for a 0.5 dB claim. Neither the storage change nor the agreement with a smooth bare hull settles the finned reference.
