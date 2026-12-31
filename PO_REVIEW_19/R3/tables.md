# Per-look comparisons by drawing

[Signed levels](levels.csv.gz) · [Totals](summary.csv) · [Each cut](cuts.csv) · [Depth counts](depth.csv) · [Regional totals](region.csv)

Each row includes 432 samples, with quarter turns counted. Absolute error uses the finer ordinary reference. A gain moves from over 3 dB to within 3 dB compared with the plain trial on the same basis. A loss goes the other way. The fine fitted reference is a separate check. A split means that the reference choice changes the verdict. Depth uses the fine ordinary peak on each elevation and polarization cut.

## A at 10 GHz

[T12 by azimuth](A_T12.png) · [G12 by azimuth](A_G12.png)

|Space and fit|Miss|Gain / loss|Fitted miss|Fitted gain / loss|Pass all|Miss all|Split|Median, dB|Max, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|192|0 / 0|192|0 / 0|240|192|0|2.233|26.102|
|T12 W1|0|192 / 0|0|192 / 0|428|0|4|0.145|2.297|
|T12 strong|0|192 / 0|0|192 / 0|428|0|4|0.171|2.106|
|G12 plain|32|0 / 0|28|0 / 0|388|28|16|0.358|9.739|
|G12 W1|0|32 / 0|4|28 / 4|428|0|4|0.197|2.594|
|G12 strong|0|32 / 0|0|28 / 0|428|0|4|0.179|2.285|

The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.

|Space and fit|Az / el|Trial|Fine|Error|Depth|Fitted|Error|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|20° / -60° HH|-9.261|-35.362|+26.102|13.855|-35.576|+26.315|1.369|
|T12 W1|15° / 60° HH|-43.472|-41.175|-2.297|18.233|-40.562|-2.910|1.757|
|T12 strong|15° / 60° HH|-43.281|-41.175|-2.106|18.233|-40.562|-2.718|1.757|
|G12 plain|20° / -60° HH|-25.624|-35.362|+9.739|13.855|-35.576|+9.952|1.369|
|G12 W1|15° / 60° HH|-43.770|-41.175|-2.594|18.233|-40.562|-3.207|1.757|
|G12 strong|15° / 60° HH|-43.460|-41.175|-2.285|18.233|-40.562|-2.898|1.757|

|Depth|Samples|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|
|HH 0–10 dB|188|96|0|0|20|0|0|
|HH 10–20 dB|28|24|0|0|4|0|0|
|VV 0–10 dB|188|44|0|0|0|0|0|
|VV 10–20 dB|28|28|0|0|8|0|0|

## C at 10 GHz

[T12 by azimuth](C_T12.png) · [G12 by azimuth](C_G12.png)

|Space and fit|Miss|Gain / loss|Fitted miss|Fitted gain / loss|Pass all|Miss all|Split|Median, dB|Max, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|144|0 / 0|148|0 / 0|276|144|12|1.546|22.479|
|T12 W1|0|144 / 0|0|148 / 0|428|0|4|0.123|1.882|
|T12 strong|0|144 / 0|0|148 / 0|432|0|0|0.155|1.823|
|G12 plain|40|0 / 0|40|0 / 0|392|32|8|0.255|8.262|
|G12 W1|0|40 / 0|0|40 / 0|428|0|4|0.107|2.675|
|G12 strong|0|40 / 0|0|40 / 0|432|0|0|0.197|1.722|

The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.

|Space and fit|Az / el|Trial|Fine|Error|Depth|Fitted|Error|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|80° / 60° HH|-17.914|-40.393|+22.479|14.760|-41.096|+23.182|1.356|
|T12 W1|85° / 60° VV|-39.142|-37.260|-1.882|18.093|-37.285|-1.857|0.596|
|T12 strong|30° / 60° HH|-40.615|-42.438|+1.823|16.805|-42.978|+2.364|1.100|
|G12 plain|85° / 60° VV|-45.522|-37.260|-8.262|18.093|-37.285|-8.236|0.596|
|G12 W1|85° / 60° VV|-39.935|-37.260|-2.675|18.093|-37.285|-2.650|0.596|
|G12 strong|15° / 60° VV|-42.431|-40.708|-1.722|21.541|-40.809|-1.621|2.538|

|Depth|Samples|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|
|HH 0–10 dB|172|60|0|0|16|0|0|
|HH 10–20 dB|44|40|0|0|20|0|0|
|VV 0–10 dB|180|16|0|0|0|0|0|
|VV 10–20 dB|32|28|0|0|4|0|0|
|VV 20–30 dB|4|0|0|0|0|0|0|
