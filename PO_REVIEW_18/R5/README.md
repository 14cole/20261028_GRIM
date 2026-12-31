# R5 · Transfer to a new fin drawing

**With no retuning on drawing C, fitting at weight one removes all 240 T12 misses against ordinary Q246 and 152 of 156 G12 misses, but both have borderline VV results when the reference mesh changes.**

[Full numerical tables and plot index](results.md) · [Fixed procedure](../protocol.md) · [Equations and dimensions](../R4/method.md) · [Independent controls](../R2) · [All trial levels](levels.csv.gz) · [Depth counts](depth.csv) · [Costs](timing.csv)

Run `bash PO_REVIEW_18/R5/run.sh` from a disposable review checkout. To verify the saved arrays use `python -B PO_REVIEW_18/R5/check.py`. Codex built the external two-way trial and independent quadrilateral reference outside GRIM. Drawing C tests whether a prescription fixed before either solution transfers to a different fin family on the same hull. No C reference or exterior level entered the solve.

## What changed

Keep the 96 × 8 inch PEC body and its original 10 inch aft taper. The four fin roots still run from z = 50.8 to 203.2 mm and repeat from 12° by quarter turns. Increase nominal span from 76.2 to 84.667 mm and tip chord from 76.2 to 101.6 mm. Move the tip to z = 25.4–127 mm, displace it tangentially by −4.233 mm and reduce thickness from 5 to 4.5 mm.

Keep 13,104 band triangles, 168 shared root fluxes, 733 end intervals and signed orders through ±40. Use the same five current spaces, including T12 with the original diagonal basis and G12 with two charge slopes. Retain the length scaling and 192 fit locations from A. W1 fits only the interior of the body at unit weight. Test at 124 separate body sites and 24 in the fins. The six representative fin sites follow the changed drawing. Ray crossings and distances verify that every site in the fins lies at least 2.335 mm inside the band triangles.

The reference is the connected 87,840-panel Q246 solution at each frequency. Repeat using its interior fit. At 10 GHz use both prescriptions on a finer grid of 89,952 quadrilaterals as well. Compare 0°–355° in 5° steps, measured from +x toward +y. Elevations are −60°, 0° and +60° from the waterline, VV and HH. Use all 432 samples per frequency, including 108 distinct combinations. The upper offset probes stability 100 kHz above the requested band. A signed difference subtracts the stated reference. Depth uses the ordinary reference peak at the same elevation, polarization and frequency. A miss exceeds 3 dB in magnitude.

## Gains and losses

Each frequency column shows misses before → after W1 against the ordinary control. Count gains and losses over all 1,296 samples per space. Against the independent fitted reference the last columns retain the same definition, with the comparator changed for both trials.

|Space|9.9999 GHz|10 GHz|10.0001 GHz|Gains / losses|Fitted control gains / losses|W1 misses vs fitted|
|---|---:|---:|---:|---:|---:|---:|
|T8|120 → 80|176 → 84|112 → 84|204 / 44|204 / 44|228|
|T8c|124 → 44|120 → 44|72 → 44|216 / 32|220 / 36|144|
|T12|60 → 0|152 → 0|28 → 0|240 / 0|232 / 0|0|
|L12|40 → 8|52 → 8|96 → 8|164 / 0|164 / 0|12|
|G12|108 → 0|36 → 0|12 → 4|152 / 0|144 / 0|12|

T12 gains 112 passes within 10 dB of the reference peak, 120 at 10–20 dB and eight at 20–30 dB. Its worst error is 2.699 dB. G12 gains 68, 84 and zero in those bins. The four remaining G12 misses occur at 10.0001 GHz and 85°/+60° VV and its rotations. The level is −39.944 dBsm against −36.834 (−3.110 dB, 17.791 dB down, five-prescription range 0.514 dB). Against the fitted reference that direction misses at all three frequencies. On the 1,096 samples where the five prescriptions span at most 0.5 dB, W1 T12 and G12 pass against both 16-cell controls.

Every sample improves on both held interior groups in every space. Absolute exterior error still grows on 404 T12 and 444 G12 samples. At the upper frequency T8 even trades a smaller miss count for a worse maximum, 8.844 to 9.800 dB.

![T12 levels and differences on the new drawing](center_T12.png)

The largest plain T12 error at 10 GHz occurs at 80°/+60° HH. The ordinary reference is −40.089 dBsm, 14.576 dB down, and the five reference prescriptions span 1.758 dB. T12 moves from −17.914 to −38.922 dBsm (+22.175 to +1.166 dB). Against the fitted reference the error after fitting is +2.409 dB. At 40°/−60° HH the ordinary reference is −21.857 dBsm, 3.545 dB down, with a range of 0.162 dB. T12 moves from −8.070 to −21.894 dBsm (+13.787 to −0.036 dB).

## Where the answer depends on the reference

Both W1 spaces pass all 432 samples at 10 GHz against ordinary Q16. Against all four controls each passes 428. **Different directions fail** on the refined grid. Each represents four rotations.

|10 GHz VV|15°/+60° with T12|85°/+60° with G12|
|---|---:|---:|
|Ordinary Q16 depth, dB|23.766|17.910|
|Plain trial, dBsm|−38.816|−45.522|
|W1 trial, dBsm|−40.161|−39.935|
|Q16, dBsm (W1 error, dB)|−42.824 (+2.662)|−36.968 (−2.967)|
|Q24, dBsm (W1 error, dB)|−43.246 (+3.085)|−36.689 (−3.246)|
|Fitted Q16, dBsm (W1 error, dB)|−40.733 (+0.571)|−36.823 (−3.112)|
|Fitted Q24, dBsm (W1 error, dB)|−41.201 (+1.040)|−36.812 (−3.123)|
|Four-control range, dB|2.513|0.279|

One threshold crossing occurs with a reference spread well under 0.5 dB. A close reference pair can still change a borderline verdict. [Every signed comparison](center_refinement.csv.gz) · [Refinement counts](refinement.csv)

![G12 and the ordinary and fitted control levels](center_G12.png)

## Physical and numerical checks

At 10 GHz the held body and fin component RMS drop from 1.15721 and 0.79578 to 0.00746 and 0.03476 for T12. G12 goes from 0.35006 and 0.15980 to 0.00763 and 0.03952. The respective median scaled band residuals rise from roundoff to 0.341% and 0.321% of the drive. The fit relaxes those band equations while retaining the round ends. It is a different approximation to the same boundary conditions.

Two [independent tall QR solves](qr.csv) on T8 sector zero and G12 sector one at the center agree with the reduced fit to within 3.31 × 10⁻¹³ relative current norm and 2.80 × 10⁻¹⁵ relative outgoing sector contribution. These tests check numerical implementation. Absolute physical error remains unknown.

## What the fit costs

On one CPU thread the shared 10 GHz assembly took 1,100.6 CPU seconds including 44.7 for forming and propagating the observations. Peak RSS was 5,396 MiB. Observation maps, drives and incident fields occupy 80.2 MiB. The following [fresh process runs](isolated.csv) start with the same saved matrices. They read and project one basis, factor all four sectors, solve all 108 columns and recover the return. They exclude the interior diagnostics, other settings, direct QR, plots and assembly. Runs alternate which setting goes first. Each column shows plain → W1.

|Space|CPU seconds|Elapsed seconds|Peak RSS, MiB|
|---|---:|---:|---:|
|T8|6.99 → 8.75|6.99 → 8.75|1,067 → 1,124|
|T8c|6.96 → 8.71|7.00 → 8.74|1,067 → 1,124|
|T12|10.19 → 12.63|10.22 → 12.67|1,145 → 1,203|
|L12|10.62 → 12.84|10.66 → 12.88|1,145 → 1,204|
|G12|15.13 → 18.43|15.19 → 18.52|1,294 → 1,348|

Each isolated calculation agrees with the corresponding complex return in the full sweep. [Script](profile18.py) · [Other settings for T12 and G12](isolated_settings.csv). The shared assembly dominates. No fresh plain-only assembly was run, so the 54–58 MiB increases for G12 and T12 describe the solve stage only. These timings are observations on a shared Linux host.

The improvement transfers to C with these settings. The control-dependent VV exceptions preclude a blanket 3 dB claim. Keep the two bases separate for design comparisons, particularly at 15° and 85° on the +60° VV cut. This result concerns the external equations, with no indication of a GRIM code defect.
