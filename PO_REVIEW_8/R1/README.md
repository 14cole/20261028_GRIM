# R1 · Joint corrections and the return at the seam

**1790bfb6 cleared all 111 thin-contact errors and cut differences over 3 dB on thin parts from 284 to 179 of 1,728, while 153e3a44 restored the slanted edges but cost 11 net looks against GHOST on the reserved round bodies.**

[Signed levels](levels.csv) · [By azimuth cut](cuts.csv) · [Cases](summary.csv) · [Totals](totals.csv) · [Reserved cases](hold.csv) · [Depth](depth.csv) · [Mesh check](density.csv)

Run `bash PO_REVIEW_8/R1/run.sh` from the review checkout. This exports three unchanged snapshots, uses the archived Round 6 and 7 controls, runs the new solves and checks the tables. For saved evidence alone use `python -B PO_REVIEW_8/R1/check.py` with NumPy and pandas. Codex built the outside contours, comparisons, and verification scripts outside GRIM. The modal solver is GRIM's GHOST. The separate 3-D reference is Codex's whole-conductor solver from [Round 6](../../PO_REVIEW_6/R2/README.md). No measurements enter these counts.

A is [41aabfea](https://github.com/14cole/20261028_GRIM/commit/41aabfea436872bfef0e7a5c8cd0489cd7363c6a), B is [1790bfb6](https://github.com/14cole/20261028_GRIM/commit/1790bfb6232d10ba067d3589481c34472f7ba47c) and C is [153e3a44](https://github.com/14cole/20261028_GRIM/commit/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). Each comparison includes every submitted change between snapshots. The CSV names are base, mid and new.

## Accuracy on eight new round bodies

All are PEC, with 40 aligned polygon sides. The 2.4 GHz cases form the first set. The 3.6 GHz cases change the slopes and sizes and were held back. Frequency and shape vary together. Each has 288 samples at azimuth 0° through 355° by 5°, elevation 0° and 13°, VV and HH, one bounce. +x is 0°, +y is 90°, positive elevation points above the waterline. The axis points toward +x. All PO levels use the actual complex copolar field projected into this basis.

|Case|GHz|Triangles pair / outside|A misses|B misses|C misses|One-solid PO misses|
|---|---:|---:|---:|---:|---:|---:|
|C30|2.4|240 / 240|130|130|130|136|
|X42|2.4|240 / 480|123|123|123|130|
|B35|2.4|320 / 320|38|38|38|40|
|F23|2.4|320 / 320|104|90|90|92|
|C53|3.6|240 / 240|51|51|62|57|
|X28|3.6|240 / 480|92|92|92|86|
|B40|3.6|320 / 320|35|35|35|35|
|F36|3.6|320 / 320|61|50|50|48|
|All| | |634|609|620|624|

GHOST comparison plots show levels and signed differences over azimuth for each cut. [C30](plots/modal_C30.png) · [X42](plots/modal_X42.png) · [B35](plots/modal_B35.png) · [F23](plots/modal_F23.png) · [C53](plots/modal_C53.png) · [X28](plots/modal_X28.png) · [B40](plots/modal_B40.png) · [F36](plots/modal_F36.png)

I gave [GHOST](round8.py) the smooth envelope of the two solids directly, preserving the shoulders, crossings and undersides. This bypasses shape recognition in the PO tab. Each [meridian](models.py) uses a tube with an inserted cone (C), a cone protruding partway through the tube wall (X), a two-slope blunt tip (B) or an expanding end (F). At every shared axial position the exterior takes the larger radius. The same contour makes the single polygonal solid. [Checks](check.py) verify volume, winding, closed edges and radii between breaks. The comparison with GHOST includes polygonal approximation and PO model error.

The reference is the 24 elements per wavelength run. Repeating at 12 and 18 gives a maximum level range of 0.348 dB or less over all three runs, 47–154 meridian elements, maximum residual below 3 × 10⁻¹⁵ and maximum condition estimate 83,116. [Solver records](ghost_body.csv). This range measures sensitivity to resolution. Common solver bias and absolute uncertainty remain unknown. Of 620 C misses, 614 exceed 3 dB against all three runs.

B gained 40 looks and lost 15 versus A. C gained 19 and lost 30 versus B. Against A, C gained 59 and lost 45, and the absolute error increased by more than 0.000001 dB on 486. The reserved cases alone went from 239 to 228 to 239 misses in 1,152. The improvement on F36 was canceled by C53. The C53 regression persists at [28, 40 and 64 sides](plots/density_C53.png), with 51 B misses at each density and 64, 62 and 60 C misses, respectively. [C30](plots/density_C30.png) gained six and lost six at each density. [Counts](density_summary.csv) · [Depth and polarization](density_depth.csv)

|Reference depth in dB|Looks|A misses|B misses|C misses|
|---|---:|---:|---:|---:|
|0 to <10|477|43|41|38|
|10 to <20|1,254|260|246|268|
|20 to <30|533|299|292|284|
|30 to <40|38|30|28|28|
|50 to <60|2|2|2|2|

## What the edge tests establish

**Thin contacts.** On the [previous fixtures](../../PO_REVIEW_7/R2/README.md), B and C both passed 401 original queries with 222 positives. The 72 rotated, shifted, thin-lip cases at 1.295–9.644 GHz gave 198 positives among 288 probes. A missed 77 and took the deeper shelf on 34. B and C got every location right and introduced zero false contacts. At 11 lip starts on the 2,500 mm assembly, eight extra 130 mm edges fell to zero. The foil no longer triggers the parallel segment exception under strict NumPy arithmetic. [Contacts](new_contacts.csv) · [Thin lips](new_pressure.csv) · [Short starts](new_short.csv) · [Guard](new_guard.csv)

The 17 prior shapes use a 24-triangle pair and a 28-triangle one-piece PO control at the archived frequencies and elevations, 72 azimuths, VV and HH with one and automatic bounces. Each target frequency agreed when grouped with 1 and 10 GHz. The 11 older shapes stayed at two misses of 3,168. On six thin shapes, B and C gained 180 and lost 75 versus A. Absolute discrepancies grew on 491. Keeping only the 1,547 looks whose control diagonal spread was at most 0.5 dB, the count fell from 212 to 110. Against whole-body EFIE on F and G the count stayed at 339 of 576, or 224 of 412 where the two meshes and EFIE/CFIE formulations span at most 0.5 dB.

* Thin shapes · [H](plots/thin_H.png) · [J](plots/thin_J.png) · [K](plots/thin_K.png) · [L](plots/thin_L.png) · [control](plots/thin_control.png) · [foil](plots/thin_foil.png)
* Original shapes · [between](plots/original_between.png) · [one_mm](plots/original_one_mm.png) · [thick](plots/original_thick.png) · [beyond](plots/original_beyond.png) · [A](plots/original_A.png) · [B](plots/original_B.png) · [C](plots/original_C.png) · [D](plots/original_D.png) · [E](plots/original_E.png) · [F](plots/original_F.png) · [G](plots/original_G.png)
* Whole-body check · [F](plots/whole_F.png) · [G](plots/whole_G.png)

**Slanted cuts.** [Seed 811280](slant8.py) gives 72 oblique prism pairs, 12° to 63° cut angles and shifts along the cut up to 0.2375 mm. I compared the effective length at the left corner against one extrusion width before visibility. The length sums edge length times share times frequency interpolation weight. A, B and C missed the full length by more than 2% on 22, 15 and zero cases. This tests recovery of the long corner. Narrow steps can instead be downweighted, as on 37 one-piece controls. For eight 24-triangle pairs at 1.8, 5.0 and 7.2 GHz, 21° elevation, one bounce, VV and HH, differences over 3 dB from the 28-triangle exterior stayed at 10 of 1,152, all on reserved case S69. No independent full-wave result for these prisms. [Dimensions](new_slants.csv) · [S1](plots/slant_S1.png) · [S4](plots/slant_S4.png) · [S24](plots/slant_S24.png) · [S29](plots/slant_S29.png) · [S39](plots/slant_S39.png) · [S43](plots/slant_S43.png) · [S60](plots/slant_S60.png) · [S69](plots/slant_S69.png)

**Overlapping ends and blunt tips.** In a [64-case sweep](new_rim.csv) I varied the upper end radius relative to the lower from −1 to +3 mm. At X42 and X28 the effective rim at C drops from one full perimeter at zero offset to zero at +0.1 mm. It reappears at sampled offsets of +2 and +1.5 mm respectively. At B35 and B40 it drops out at +0.2 mm through +3 mm. The metric includes circumferential segments within 10 mm of the joint with absolute axial direction cosine below 0.1. Grouping frequencies preserved each target length.

![Effective joint weight by offset](rims.png)

On C30 and C53, C gives 257.346 and 232.239 mm, versus 85.563 and 136.543 mm on the one-piece exterior. X42 and X28 give zero versus 98.216 and 7.519 mm. This sensitivity deserves a regression test. The full-wave data do not establish a universal edge weight. Versus one-piece PO the eight round cases went from 44 to 14 to 19 misses in 2,304. C gained 37 and lost 12 versus A. The largest discrepancy fell from 17.038 to 5.462 dB. These consistency checks cannot establish physical accuracy.

One-solid comparison plots · [C30](plots/round_C30.png) · [X42](plots/round_X42.png) · [B35](plots/round_B35.png) · [F23](plots/round_F23.png) · [C53](plots/round_C53.png) · [X28](plots/round_X28.png) · [B40](plots/round_B40.png) · [F36](plots/round_F36.png)

## Individual looks

Each entry gives dBsm with signed method minus reference in parentheses. Depth is dB below the reference peak for the same case, frequency, bounce choice, elevation and polarization. Spread is the full reference range in dB. For one-solid PO it covers two triangulations only. All misses use absolute difference strictly above 3 dB. [Every look](levels.csv) includes weak returns and values before rounding.

|Case and control|GHz|Az / el, pol|Reference|A|B|C|Depth|Spread|
|---|---:|---|---:|---:|---:|---:|---:|---:|
|J one-piece, one|6.9|90 / 33 VV|−12.992|−3.460 (+9.532)|−13.005 (−0.013)|−13.005 (−0.013)|1.452|0.002|
|J one-piece, auto|6.9|185 / 33 VV|−25.901|−26.521 (−0.620)|−22.364 (+3.536)|−22.364 (+3.536)|14.361|0.002|
|S69 one-piece|7.2|65 / 21 HH|−53.408|−41.964 (+11.444)|−41.964 (+11.444)|−41.964 (+11.444)|53.513|<0.001|
|C30 GHOST|2.4|15 / 0 VV|−21.777|−66.601 (−44.824)|−66.601 (−44.824)|−46.440 (−24.663)|16.983|0.034|
|C53 GHOST|3.6|20 / 0 HH|−17.893|−20.406 (−2.513)|−20.406 (−2.513)|−21.760 (−3.867)|12.299|0.002|
|F36 GHOST|3.6|315 / 13 VV|−35.381|−34.995 (+0.386)|−31.781 (+3.599)|−31.781 (+3.599)|27.952|0.040|
|X42 GHOST|2.4|15 / 13 VV|−41.730|−23.554 (+18.176)|−23.554 (+18.176)|−23.554 (+18.176)|36.865|0.268|

## Cost and decision

Single-worker Linux process times include mesh preparation and fields. The eight round pairs took 13.39, 12.42 and 13.72 CPU seconds for A, B and C, with 30.95, 19.41 and 28.20 seconds elapsed and 208.2, 209.3 and 209.8 MiB process peak. C added 1.30 CPU seconds and 0.5 MiB over B in this run. The 24 GHOST solves used 75.54 CPU seconds, 215.25 seconds elapsed and 849.2 MiB peak. The 72 slanted geometry checks including eight field runs took 5.81, 6.40 and 6.04 CPU seconds, peaking at 136.7, 135.9 and 136.1 MiB. Wall time varied with shared load. [Prior run measurements](prior_cost.csv) include historical process peaks, so they cannot isolate incremental RAM.

Keep the corrected contact search and numerical guard. Retain C53 and the positive-offset transitions as regression cases before changing the weight of restored edges. A recovered edge can improve geometric consistency while moving a look farther from the full-wave reference.
