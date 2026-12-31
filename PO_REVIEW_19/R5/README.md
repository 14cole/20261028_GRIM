# R5 · Does agreement identify the bad levels?

**A 0.5 dB limit on the spread across both bases and both weights catches all eight ordinary-control misses with 44 false alarms, but the eight misses are just two distinct directions on one hull.**

[Full results and azimuth plots](tables.md) · [Flag definitions](method.md) · [Every level](levels.csv.gz) · [Depth](depth.csv) · [All decisions](screen.csv.gz) · [Hit and false alarm counts](agreement.csv)

Run `bash PO_REVIEW_19/R5/run.sh` in the review checkout. Check the saved runs with `python -B PO_REVIEW_19/R5/check.py`. Codex built the two-way coupled trial and the independent quadrilateral references outside GRIM. The flags are a study only.

## Three single changes at 5 GHz

On the 66 × 8 inch PEC hull with four fins, S increases span by 2.117 mm, O increases tangential tip offset by 1.058 mm and K moves the forward tip 2.117 mm forward. Keep the same [coupled settings](../R4/method.md) on all drawings. Use 13,104 belt triangles and 81 harmonics with 493 meridian intervals on the ends. T12 has the original diagonal basis. G12 adds two charge slopes. Compare plain, weight one (W1) and weight ten (strong) separately.

Keep 432 entries per case, azimuth 0°–355° by 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. Each case includes 108 distinct combinations and three rotated copies. A miss means an absolute error over 3 dB. Subtract the [ordinary 44,000-panel control](../R2) for the main score. Repeat with its interior fit and both prescriptions on a 30,624-panel grid. Depth is below the peak of the ordinary finer control on each cut. The range across the four controls measures sensitivity to these choices. Absolute uncertainty remains unknown.

Every trial on S, O and K passes all 1,296 samples against the finer ordinary control. The W1 and stronger fits have **zero gains and zero losses** relative to plain. All S and O trials pass all four controls. On K, every G12 setting misses four levels against each fitted control. The reference choice matters at 25°/+60° VV and its quarter turns.

|W1 sample|Az / el|Trial, dBsm|Control, dBsm|Error, dB|Depth, dB|Control range, dB|
|---|---|---:|---:|---:|---:|---:|
|S T12|15° / −60° HH|−37.134|−35.384|−1.749|14.457|0.594|
|O T12|15° / −60° HH|−38.348|−36.423|−1.926|15.399|0.696|
|K G12|25° / +60° VV|−50.677|−48.249|−2.428|28.103|1.056|

At that K direction the finer fitted control gives −47.613 dBsm, making the W1 error **−3.063 dB**. Weight ten moves the trial to −50.812, worsening its error to −3.198 dB. This is a numerical disagreement. Neither the stronger fit nor the comparison between the two references settles the physical level.

![K levels and differences for G12 at 5 GHz](K5_G12.png)

## How many misses can be found without a reference?

Include the original [three D calculations](../R4) for **2,592 samples** in each test. A flag rejects predictions when the level spread exceeds the stated threshold. The complex rule also rejects a relative complex difference above 0.05594. W1 compares T12 with G12 at one weight. Both includes the predictions at weights one and ten on both spaces. No reference data enter the flag.

A hit flags a group where at least one member misses the finer ordinary control. A false alarm flags a group where every member passes. The last column instead tests for unflagged failures against **any** of the four controls. Flag counts change with the tested group. See [by elevation and polarization](agreement_cuts.csv) and [by depth](agreement_depth.csv).

|Group|Limit|Accepted|Hits of 8|False alarms|Missed failures|Unflagged failures against any control|
|---|---|---:|---:|---:|---:|---:|
|Plain|0.5 dB|2,524|4|64|4|12|
|W1|2 dB|2,588|4|0|4|28|
|W1|0.5 dB|2,564|4|24|4|12|
|W1|Complex and 0.5 dB|2,548|4|40|4|8|
|Weight ten|0.5 dB|2,560|4|28|4|12|
|Both|2 dB|2,588|4|0|4|28|
|Both|0.5 dB|2,540|8|44|0|4|
|Both|Complex and 0.5 dB|2,512|8|72|0|0|

At **40°/−60° VV, 3 GHz**, W1 gives −56.986 and −57.303 dBsm against −53.899, 37.664 dB below peak. The two bases differ by 0.317 dB with relative complex difference 0.0370. Both miss **all four controls**. Adding weight ten widens the spread to 0.573 dB and the complex difference to 0.0647. The second failing direction, 75°/−60° VV, is caught even at 2 dB. Every ordinary failure is in those two directions and their rotations.

![The W1 gap and signed errors at 3 GHz](D3_W1_agreement.png)

Of the 44 false alarms from the combined 0.5 dB rule, 32 occur on D at 7 GHz, four on O and eight on K at 5 GHz. Even among the 2,216 samples where the four references agree within 0.5 dB, this rule flags eight good groups along with the four failures. The W1 rule alone accepts all 2,216, including those four failures. The test compares current spaces on the same mesh. It does not test agreement between two independent meshes.

The additional phase-sensitive comparison catches the remaining disagreement with the coarser controls at 80°/+60° HH on D at 7 GHz. The four fitted trials span only 0.186 dB there but the complex difference is 0.1150. The [third grid](../R7) passes every 7 GHz level. A prediction that fails against the coarse control can still pass on both finer grids.

### Retrospective check on the 96 inch drawings

Apply the same rules separately to [the 10 GHz results](../R3) on A and C. Both drawings were already known. The combined 0.5 dB rule accepts 696 of 864 and the added complex condition accepts only 524. Every fitted trial passes ordinary Q192 so all 168 and 340 flags respectively are false alarms by this definition. At 15°/+60° HH on A the level spread is 0.489 dB, the complex difference 0.0888. The latter flags the fitted-reference disagreement missed by the level rule. [All retrospective decisions](earlier.csv.gz) · [Counts](earlier_counts.csv)

The four-prediction rule warrants a new test on weak returns from unrelated hulls. Its apparent perfect detection on the new hull rests on two independent directions by symmetry, and it rejects many passing predictions on the longer drawings. It cannot certify an individual level or a design order. No GRIM code defect follows from these tests.

## Cost on the new hull

Each [fresh process](profile19.py) on O reads the same matrix files, projects and factors one basis, solves all four sectors for 108 incident columns and reconstructs the return. The comparisons with the archived outputs agree to within 4.88 × 10⁻¹⁶ relative complex norm. These [single runs](isolated.csv) include mapped arrays in peak RSS. The observed differences include host and timing variation.

|Space|Plain, CPU s / MiB|W1, CPU s / MiB|Weight ten, CPU s / MiB|
|---|---:|---:|---:|
|T12|10.24 / 1,147|11.99 / 1,207|12.12 / 1,207|
|G12|16.15 / 1,297|20.76 / 1,350|19.14 / 1,350|

Over plain this adds 1.75 or 1.88 CPU seconds for T12 and 4.61 or 2.99 for G12. Peak increases were about 61 and 54 MiB respectively. The shared build on O took 931.4 CPU seconds, including 29.4 to form and propagate observation rows, and peaked at 4,831 MiB. The observation arrays use 80.2 MiB. A flag requiring both spaces needs both projections and solves. Use the [shared-run timings](timing.csv) when both weights are computed together. The comparison itself needs no new field solve. No separate plain-only build was timed.
