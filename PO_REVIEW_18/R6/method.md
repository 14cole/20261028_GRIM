# Weight, site and frequency checks

[Fixed plan](../protocol.md) · [Surface equations and controls](../R4/method.md) · [Analysis](check.py) · [Plots](variants18.py)

## Matched alternatives

Take all 77,760 trial levels from [drawing A](../R4/levels.csv.gz) and [drawing C](../R5/levels.csv.gz). Use both original meshes unchanged at 9.9999, 10 and 10.0001 GHz. There are 432 samples per frequency and 1,296 across the three. Each group of 432 includes only 108 distinct samples by fourfold symmetry. The upper offset is a diagnostic just above the requested band.

|Setting|Weight|Interior data used in fit|
|---|---:|---|
|plain|0|None|
|weak|0.1|192 body locations|
|W1|1|192 body locations|
|strong|10|192 body locations|
|half|1|96 body locations, omitting the second set rotated by 15°|
|near|1|192 body locations plus three points inside each fin at 3/8 span|

Three components enter at each location. None of the 124 held body sites or 12 tipward sites at 6/8 span enter any fit. Keep only these two groups for comparing all settings. In particular, using all the fin sites to judge **near** would credit the method for points it fitted. Compute component RMS over sites, rotations and incident columns with incident electric amplitude one. For each individual sample also compare its own two held RMS values. Require both to decrease strictly to count an interior improvement.

Use 0°–355° azimuth by 5°, elevations −60°, 0° and +60°, VV and HH. Trial error equals level minus ordinary Q246 at the same frequency. Fit error subtracts the separately fitted quadrilateral control. Compare to each separately. A miss exceeds 3 dB in absolute magnitude. Depth uses the ordinary Q246 peak on the same polarization and elevation cut. Bins include the lower endpoint. No angular or frequency averaging enters a verdict.

## What each file counts

* [Sensitivity](sensitivity.csv), [cuts](sensitivity_cuts.csv) and [depth](sensitivity_depth.csv) compare each trial with **plain** in the same current space. A gain means a prior miss becomes a pass. A loss means the reverse. A joint hit or failure is a gain or loss while both held groups improve. [Control agreement](stable.csv) retains every look where all five quadrilateral prescriptions on 16 span cells lie within a 0.5 dB range.
* [Settings](settings.csv.gz), [totals](options.csv), [by frequency](options_freq.csv), [cuts](options_cuts.csv) and [depth](options_depth.csv) compare every alternative with **W1**. The signed shift subtracts W1. Weight agreement requires the entire range from the weak, W1 and strong calculations to be at most 0.5 dB. The column `W1_miss_despite_weight_agreement` always tests W1 and repeats across settings for a given look. Count it once.
* [Steps](changes.csv.gz), [totals](step.csv), [cuts](step_cuts.csv) and [depth](step_depth.csv) compare 10 GHz to each neighbor, then low to high. A positive change means the second return is larger. A step error subtracts the same signed change in Q246. The first ordinary Q246 cut sets the depth. A physical change can exceed 3 dB even with perfect numerical agreement. Count large steps and discrepancies separately.
* [Center flags](screen.csv.gz), [totals](alarms.csv), [cuts](alarms_cuts.csv) and [depth](alarms_depth.csv) flag a center sample if the trial levels at the three frequencies span over 0.5 dB. A hit is a flagged center discrepancy above 3 dB. A false alarm is a flag for a passing center level. A missed detection is an unflagged center discrepancy over 3 dB. Also count unflagged samples with a miss at **any** of the three frequencies. This is a diagnostic study only.

## Computing cost

Use the times for [A](../R4/timing.csv) and [C](../R5/timing.csv). Assembly and the probes are paid once per frequency and drawing. Each basis then needs its own projection and LU. Weak, W1 and strong share the same response decomposition. W1 includes that work and the three scalar filters. The recorded weak and strong times measure additional solves and checks after W1. Changing sites requires another decomposition. The isolated C costs in [R5](../R5/isolated.csv) run only one choice per fresh process after the matrix build. Postprocessing these saved results requires no new electromagnetic solves.

Codex built both the coupled trial and quadrilateral reference outside GRIM. They solve different finite surface systems with the same physical model. Both can share errors. Additional prescriptions and meshes test numerical sensitivity and give no bound on the true error.

## Additional center check

This [exploratory check](center18.py) asks whether a group of coupled calculations agreeing to 0.5 dB identifies a reliable **W1** result. The three groups are the two W1 bases T12 and G12, both bases at weights 0.1, 1 and 10, then both bases at all five fitted settings. Flag a sample if the maximum minus the minimum coupled level exceeds 0.5 dB in that group. Always score the original T12 and G12 W1 pair. Count one sensitive sample if either W1 level misses any of the four 10 GHz controls by over 3 dB. This conservative criterion includes splits between controls. It is not a confirmed physical failure. Also retain any trial missing all four and both trials missing all four. Compare [individual samples](center_agreement.csv.gz), [totals](agreement.csv), [depths](agreement_depth.csv) and [cuts](agreement_cuts.csv). No flag is used to select a setting.
