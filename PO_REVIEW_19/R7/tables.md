# Three grids on D at 7 GHz

[Report](README.md) · [Complete signed levels](levels.csv.gz) · [All controls](ranges.csv.gz) · [Step counts](steps.csv) · [By cut](steps_cuts.csv) · [By depth](steps_depth.csv)

Each comparison retains 432 samples, including four rotations of 108 distinct combinations. The b − a and c − b steps share a middle grid. Depth is relative to the earlier peak in the same elevation and polarization. A recovery is a b − a change over 3 dB followed by a c − b change within 3 dB at the same look. New misses are the reverse. The last column counts c − b changes over 0.5 dB among the 224 previously close samples.

## Full reference grid changes

|Prescription|Median, dB|Maximum, dB|Over 0.5|Over 3|Recovered|New|Old close, now over 0.5|
|---|---:|---:|---:|---:|---:|---:|---:|
|[plain](grid_plain.png)|0.250 → 0.068|5.852 → 0.523|136 → 4|20 → 0|20|0|0|
|[w0.1](grid_w0.1.png)|0.270 → 0.050|4.062 → 0.606|168 → 8|8 → 0|8|0|0|
|[w1](grid_w1.png)|0.207 → 0.052|3.339 → 0.588|116 → 4|8 → 0|8|0|0|
|[w10](grid_w10.png)|0.230 → 0.052|3.518 → 0.588|100 → 4|4 → 0|4|0|0|
|[half](grid_half.png)|0.187 → 0.044|3.508 → 0.534|120 → 4|8 → 0|8|0|0|
|[bare](grid_bare.png)|0.045 → 0.065|0.458 → 0.216|0 → 0|0 → 0|0|0|0|
|[increment](grid_increment.png)|0.386 → 0.084|11.549 → 1.072|164 → 24|28 → 0|28|0|8|

## Largest absolute grid changes

Range spans the ordinary and W1 total levels on all three grids. For bare and incremental levels it still describes the total connected solution.

|Prescription|Grids|Az / el|First, dBsm|Second, dBsm|Step, dB|Depth, dB|Range, dB|
|---|---:|---:|---:|---:|---:|---:|---:|
|plain|ab|20° / +60° HH|-41.734|-47.586|-5.852|15.460|6.193|
|plain|bc|75° / -60° VV|-32.657|-32.134|+0.523|12.287|3.385|
|w0.1|ab|20° / +60° HH|-43.501|-47.563|-4.062|17.239|6.193|
|w0.1|bc|75° / -60° VV|-32.766|-32.159|+0.606|12.350|3.385|
|w1|ab|20° / +60° HH|-44.087|-47.427|-3.339|17.932|6.193|
|w1|bc|50° / +60° VV|-30.078|-29.490|+0.588|9.486|1.680|
|w10|ab|20° / +60° HH|-43.722|-47.239|-3.518|17.695|6.193|
|w10|bc|20° / +60° HH|-47.239|-47.828|-0.588|21.375|6.193|
|half|ab|20° / +60° HH|-44.177|-47.684|-3.508|17.924|6.193|
|half|bc|50° / +60° VV|-29.991|-29.457|+0.534|9.410|1.680|
|bare|ab|65° / -60° VV|-34.932|-34.474|+0.458|0.000|0.441|
|bare|bc|85° / +60° HH|-50.199|-50.415|-0.216|0.000|1.913|
|increment|ab|75° / -60° VV|-47.698|-36.149|+11.549|27.182|3.385|
|increment|bc|65° / +60° VV|-42.461|-41.389|+1.072|18.820|1.174|

## Interior and root checks

Root changes compare signed flux summed into 40 common bins. Held field RMS and scaled surface residual refer to the second grid. Grid gains and losses count crossings of 3 dB relative to the ordinary step on that pair.

|Prescription|Grids|Gain / loss|Median root step|Over 10%|Over 10% with level within 0.5 dB|Held body|Held fin|Surface|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|plain|ab|0 / 0|52.71%|416|280|0.03305|0.06362|0.000000|
|plain|bc|0 / 0|6.51%|144|144|0.01542|0.02081|0.000000|
|w0.1|ab|12 / 0|17.03%|360|192|0.00842|0.02119|0.000086|
|w0.1|bc|0 / 0|3.02%|20|20|0.00407|0.01066|0.000036|
|w1|ab|16 / 4|14.36%|352|236|0.00308|0.01124|0.000304|
|w1|bc|0 / 0|2.52%|0|0|0.00170|0.00567|0.000223|
|w10|ab|16 / 0|13.52%|332|244|0.00242|0.00988|0.000466|
|w10|bc|0 / 0|2.56%|0|0|0.00140|0.00449|0.000334|
|half|ab|16 / 4|15.38%|360|240|0.00421|0.01209|0.000249|
|half|bc|0 / 0|2.57%|0|0|0.00253|0.00662|0.000175|

## Testing the old flags

Each flag uses only a and b. Compare the matching grid step or the four-control level range with 0.5 dB. The outcome uses only the next c − b step. [Both thresholds](flags.csv) · [Old close subset](steps_ab_close.csv) · [All six close](steps_abc_close.csv)

|Method|Flag source|Target, dB|Flagged|Over target|Hits|False alarms|Misses|Correct clears|Max unflagged, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|plain|ab_step|0.5|136|4|4|132|0|296|0.442|
|plain|ab_step|3.0|136|0|0|136|0|296|0.442|
|plain|ab_range|0.5|208|4|4|204|0|224|0.290|
|plain|ab_range|3.0|208|0|0|208|0|224|0.290|
|w1|ab_step|0.5|116|4|4|112|0|316|0.302|
|w1|ab_step|3.0|116|0|0|116|0|316|0.302|
|w1|ab_range|0.5|208|4|4|204|0|224|0.183|
|w1|ab_range|3.0|208|0|0|208|0|224|0.183|
|w10|ab_step|0.5|100|4|4|96|0|332|0.423|
|w10|ab_step|3.0|100|0|0|100|0|332|0.423|
|w10|ab_range|0.5|208|4|4|204|0|224|0.365|
|w10|ab_range|3.0|208|0|0|208|0|224|0.365|

## Frozen coupled trials

All six trial fields come directly from [R4](../R4/D7.npz). Each error is trial minus reference. Choose either ordinary or W1 as the reference, then change only its grid from b to c. The last column counts misses on c among the 224 previously close samples. [All levels](trials.csv.gz) · [Counts](trials.csv) · [By cut](trials_cuts.csv) · [By ordinary depth](trials_depth.csv) · [By W1 depth](trials_fit_depth.csv)

|Trial|Control|Maximum, dB|Over 0.5|Over 3|Recovered|New|Old close, over 3|
|---|---:|---:|---:|---:|---:|---:|---:|
|[T12 plain](T12_plain_ref.png)|ordinary|1.895 → 1.604|56 → 44|0 → 0|0|0|0|
|[T12 plain](T12_plain_fit.png)|W1|1.719 → 1.568|52 → 44|0 → 0|0|0|0|
|[T12 W1](T12_W1_ref.png)|ordinary|2.011 → 1.721|56 → 24|0 → 0|0|0|0|
|[T12 W1](T12_W1_fit.png)|W1|2.094 → 1.594|48 → 32|0 → 0|0|0|0|
|[T12 strong](T12_strong_ref.png)|ordinary|1.727 → 1.507|52 → 24|0 → 0|0|0|0|
|[T12 strong](T12_strong_fit.png)|W1|1.885 → 1.386|48 → 28|0 → 0|0|0|0|
|[G12 plain](G12_plain_ref.png)|ordinary|1.642 → 1.879|84 → 68|0 → 0|0|0|0|
|[G12 plain](G12_plain_fit.png)|W1|1.791 → 1.948|88 → 68|0 → 0|0|0|0|
|[G12 W1](G12_W1_ref.png)|ordinary|2.863 → 2.643|80 → 40|0 → 0|0|0|0|
|[G12 W1](G12_W1_fit.png)|W1|3.022 → 2.523|60 → 40|4 → 0|4|0|0|
|[G12 strong](G12_strong_ref.png)|ordinary|2.636 → 2.417|80 → 44|0 → 0|0|0|0|
|[G12 strong](G12_strong_fit.png)|W1|2.795 → 2.296|68 → 36|0 → 0|0|0|0|

## Changing the coupled fit on each grid

For each choice of reference, gains and losses count 3 dB crossings on the same look relative to the ordinary trial in that space. Strong uses weight ten. The final columns count agreement across the six numerical control levels.

|Space|Variant|Grid|Ordinary gain / loss|W1 gain / loss|Pass all six|Miss all six|Split|
|---|---:|---:|---:|---:|---:|---:|---:|
|T12|plain|b|0 / 0|0 / 0|412|0|20|
|T12|plain|c|0 / 0|0 / 0|412|0|20|
|T12|W1|b|0 / 0|0 / 0|412|0|20|
|T12|W1|c|0 / 0|0 / 0|412|0|20|
|T12|strong|b|0 / 0|0 / 0|412|0|20|
|T12|strong|c|0 / 0|0 / 0|412|0|20|
|G12|plain|b|0 / 0|0 / 0|408|0|24|
|G12|plain|c|0 / 0|0 / 0|408|0|24|
|G12|W1|b|0 / 0|0 / 4|412|0|20|
|G12|W1|c|0 / 0|0 / 0|412|0|20|
|G12|strong|b|0 / 0|0 / 0|412|0|20|
|G12|strong|c|0 / 0|0 / 0|412|0|20|

## Largest coupled discrepancies against c

|Space|Variant|Control|Az / el|Ref, dBsm|Trial, dBsm|Error, dB|Depth, dB|Range, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12|plain|ref|10° / -60° HH|-35.438|-37.042|-1.604|16.822|0.546|
|T12|plain|fit|45° / +60° VV|-42.526|-40.958|+1.568|22.040|3.457|
|T12|W1|ref|15° / -60° HH|-35.161|-36.882|-1.721|16.545|0.495|
|T12|W1|fit|20° / +60° HH|-47.926|-49.521|-1.594|22.126|6.193|
|T12|strong|ref|20° / +60° HH|-47.806|-49.312|-1.507|22.030|6.193|
|T12|strong|fit|20° / +60° HH|-47.926|-49.312|-1.386|22.126|6.193|
|G12|plain|ref|80° / +60° HH|-38.272|-36.393|+1.879|12.497|3.833|
|G12|plain|fit|80° / +60° HH|-38.341|-36.393|+1.948|12.541|3.833|
|G12|W1|ref|20° / +60° HH|-47.806|-50.449|-2.643|22.030|6.193|
|G12|W1|fit|20° / +60° HH|-47.926|-50.449|-2.523|22.126|6.193|
|G12|strong|ref|20° / +60° HH|-47.806|-50.222|-2.417|22.030|6.193|
|G12|strong|fit|20° / +60° HH|-47.926|-50.222|-2.296|22.126|6.193|

## Depth of the c discrepancies

Miss counts over 3 dB for the six frozen trials. Bins include their lower limits. The W1 bins use W1 peaks and levels. [By cut](trials_cuts.csv)

|Control|Pol|Depth, dB|Per trial|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|ref|HH|0–10|180|0|0|0|0|0|0|
|ref|HH|10–20|32|0|0|0|0|0|0|
|ref|HH|20–30|4|0|0|0|0|0|0|
|ref|VV|0–10|192|0|0|0|0|0|0|
|ref|VV|10–20|20|0|0|0|0|0|0|
|ref|VV|20–30|4|0|0|0|0|0|0|
|fit|HH|0–10|180|0|0|0|0|0|0|
|fit|HH|10–20|32|0|0|0|0|0|0|
|fit|HH|20–30|4|0|0|0|0|0|0|
|fit|VV|0–10|192|0|0|0|0|0|0|
|fit|VV|10–20|20|0|0|0|0|0|0|
|fit|VV|20–30|4|0|0|0|0|0|0|
