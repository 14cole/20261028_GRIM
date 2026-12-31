# Per-look comparisons by drawing

[Signed levels](levels.csv.gz) · [Totals](summary.csv) · [Each cut](cuts.csv) · [Depth counts](depth.csv) · [Regional totals](region.csv)

Each row includes 432 samples, with quarter turns counted. Absolute error uses the finer ordinary reference. A gain moves from over 3 dB to within 3 dB compared with the plain trial on the same basis. A loss goes the other way. The fine fitted reference is a separate check. A split means that the reference choice changes the verdict. Depth uses the fine ordinary peak on each elevation and polarization cut.

## D at 3 GHz

[T12 by azimuth](D3_T12.png) · [G12 by azimuth](D3_G12.png)

|Space and fit|Miss|Gain / loss|Fitted miss|Fitted gain / loss|Pass all|Miss all|Split|Median, dB|Max, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|8|0 / 0|8|0 / 0|424|8|0|0.023|9.518|
|T12 W1|8|0 / 0|8|0 / 0|424|8|0|0.020|9.767|
|T12 strong|4|4 / 0|4|4 / 0|424|4|4|0.017|9.947|
|G12 plain|8|0 / 0|8|0 / 0|424|8|0|0.033|12.604|
|G12 W1|8|0 / 0|8|0 / 0|424|8|0|0.024|13.101|
|G12 strong|8|0 / 0|8|0 / 0|424|8|0|0.028|13.862|

The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.

|Space and fit|Az / el|Trial|Fine|Error|Depth|Fitted|Error|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|75° / -60° VV|-70.140|-60.621|-9.518|44.385|-60.806|-9.333|1.586|
|T12 W1|75° / -60° VV|-70.388|-60.621|-9.767|44.385|-60.806|-9.582|1.586|
|T12 strong|75° / -60° VV|-70.568|-60.621|-9.947|44.385|-60.806|-9.762|1.586|
|G12 plain|75° / -60° VV|-73.225|-60.621|-12.604|44.385|-60.806|-12.419|1.586|
|G12 W1|75° / -60° VV|-73.722|-60.621|-13.101|44.385|-60.806|-12.916|1.586|
|G12 strong|75° / -60° VV|-74.483|-60.621|-13.862|44.385|-60.806|-13.677|1.586|

|Depth|Samples|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|
|HH 0–10 dB|184|0|0|0|0|0|0|
|HH 10–20 dB|32|0|0|0|0|0|0|
|VV 0–10 dB|176|0|0|0|0|0|0|
|VV 10–20 dB|32|0|0|0|0|0|0|
|VV 30–40 dB|4|4|4|0|4|4|4|
|VV 40–50 dB|4|4|4|4|4|4|4|

RMS values are relative to unit incident amplitude. Inside counts trials with both held groups improved. Closer also requires a smaller absolute level error. Joint gains and losses count crossings among those with both held groups improved. Root and surface report the median relative norm.

|Space and fit|Body|Fins|Tipward|Inside|Closer|Joint gain / loss|Root|Surface|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0.00229|0.00693|0.00882|0|0|0 / 0|0.0403|0.0000%|
|T12 W1|0.00035|0.00368|0.00437|412|212|0 / 0|0.0403|0.0101%|
|T12 strong|0.00017|0.00315|0.00365|424|212|4 / 0|0.0404|0.0287%|
|G12 plain|0.00233|0.00744|0.00953|0|0|0 / 0|0.0367|0.0000%|
|G12 W1|0.00036|0.00334|0.00390|424|196|0 / 0|0.0368|0.0095%|
|G12 strong|0.00017|0.00263|0.00296|432|212|0 / 0|0.0370|0.0272%|

Assembly used 926.7 CPU seconds including 29.4 for observations. The complete sweep used 49.5 more CPU seconds. The sum was 1030.3 elapsed seconds, with a 4,776 MiB process peak. [Archive](D3.npz) · [Timings](timing.csv)

## D at 5 GHz

[T12 by azimuth](D5_T12.png) · [G12 by azimuth](D5_G12.png)

|Space and fit|Miss|Gain / loss|Fitted miss|Fitted gain / loss|Pass all|Miss all|Split|Median, dB|Max, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0|0 / 0|0|0 / 0|432|0|0|0.063|1.775|
|T12 W1|0|0 / 0|0|0 / 0|432|0|0|0.048|1.729|
|T12 strong|0|0 / 0|0|0 / 0|432|0|0|0.036|1.751|
|G12 plain|0|0 / 0|0|0 / 0|432|0|0|0.061|1.764|
|G12 W1|0|0 / 0|0|0 / 0|432|0|0|0.069|1.688|
|G12 strong|0|0 / 0|0|0 / 0|432|0|0|0.072|1.722|

The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.

|Space and fit|Az / el|Trial|Fine|Error|Depth|Fitted|Error|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|15° / -60° HH|-37.235|-35.460|-1.775|14.254|-35.509|-1.727|0.568|
|T12 W1|15° / -60° HH|-37.189|-35.460|-1.729|14.254|-35.509|-1.681|0.568|
|T12 strong|15° / -60° HH|-37.211|-35.460|-1.751|14.254|-35.509|-1.702|0.568|
|G12 plain|15° / -60° HH|-37.224|-35.460|-1.764|14.254|-35.509|-1.715|0.568|
|G12 W1|15° / -60° HH|-37.148|-35.460|-1.688|14.254|-35.509|-1.639|0.568|
|G12 strong|15° / -60° HH|-37.182|-35.460|-1.722|14.254|-35.509|-1.674|0.568|

|Depth|Samples|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|
|HH 0–10 dB|188|0|0|0|0|0|0|
|HH 10–20 dB|28|0|0|0|0|0|0|
|VV 0–10 dB|176|0|0|0|0|0|0|
|VV 10–20 dB|32|0|0|0|0|0|0|
|VV 20–30 dB|8|0|0|0|0|0|0|

RMS values are relative to unit incident amplitude. Inside counts trials with both held groups improved. Closer also requires a smaller absolute level error. Joint gains and losses count crossings among those with both held groups improved. Root and surface report the median relative norm.

|Space and fit|Body|Fins|Tipward|Inside|Closer|Joint gain / loss|Root|Surface|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0.03189|0.01411|0.01503|0|0|0 / 0|0.0610|0.0000%|
|T12 W1|0.00082|0.00687|0.00716|424|276|0 / 0|0.0404|0.0390%|
|T12 strong|0.00040|0.00645|0.00681|432|228|0 / 0|0.0405|0.0841%|
|G12 plain|0.03572|0.01564|0.01684|0|0|0 / 0|0.0666|0.0000%|
|G12 W1|0.00087|0.00688|0.00739|420|252|0 / 0|0.0421|0.0382%|
|G12 strong|0.00041|0.00600|0.00658|432|220|0 / 0|0.0422|0.0836%|

Assembly used 949.2 CPU seconds including 30.0 for observations. The complete sweep used 81.4 more CPU seconds. The sum was 1099.0 elapsed seconds, with a 4,829 MiB process peak. [Archive](D5.npz) · [Timings](timing.csv)

## D at 7 GHz

[T12 by azimuth](D7_T12.png) · [G12 by azimuth](D7_G12.png)

|Space and fit|Miss|Gain / loss|Fitted miss|Fitted gain / loss|Pass all|Miss all|Split|Median, dB|Max, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0|0 / 0|0|0 / 0|412|0|20|0.159|1.895|
|T12 W1|0|0 / 0|0|0 / 0|412|0|20|0.150|2.011|
|T12 strong|0|0 / 0|0|0 / 0|412|0|20|0.177|1.727|
|G12 plain|0|0 / 0|0|0 / 0|408|0|24|0.201|1.642|
|G12 W1|0|0 / 0|4|0 / 4|412|0|20|0.186|2.863|
|G12 strong|0|0 / 0|0|0 / 0|412|0|20|0.210|2.636|

The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.

|Space and fit|Az / el|Trial|Fine|Error|Depth|Fitted|Error|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|10° / -60° HH|-37.042|-35.147|-1.895|16.541|-35.528|-1.514|0.430|
|T12 W1|15° / -60° HH|-36.882|-34.871|-2.011|16.265|-35.239|-1.643|0.370|
|T12 strong|20° / 60° HH|-49.312|-47.586|-1.727|21.717|-47.427|-1.885|5.852|
|G12 plain|80° / 60° HH|-36.393|-38.035|+1.642|12.167|-38.184|+1.791|3.833|
|G12 W1|20° / 60° HH|-50.449|-47.586|-2.863|21.717|-47.427|-3.022|5.852|
|G12 strong|20° / 60° HH|-50.222|-47.586|-2.636|21.717|-47.427|-2.795|5.852|

|Depth|Samples|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|
|HH 0–10 dB|184|0|0|0|0|0|0|
|HH 10–20 dB|28|0|0|0|0|0|0|
|HH 20–30 dB|4|0|0|0|0|0|0|
|VV 0–10 dB|192|0|0|0|0|0|0|
|VV 10–20 dB|20|0|0|0|0|0|0|
|VV 20–30 dB|4|0|0|0|0|0|0|

RMS values are relative to unit incident amplitude. Inside counts trials with both held groups improved. Closer also requires a smaller absolute level error. Joint gains and losses count crossings among those with both held groups improved. Root and surface report the median relative norm.

|Space and fit|Body|Fins|Tipward|Inside|Closer|Joint gain / loss|Root|Surface|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0.03314|0.10867|0.09940|0|0|0 / 0|0.1370|0.0000%|
|T12 W1|0.00213|0.01253|0.01197|432|220|0 / 0|0.0909|0.0978%|
|T12 strong|0.00102|0.01193|0.01167|432|228|0 / 0|0.0919|0.2054%|
|G12 plain|0.16898|0.98418|0.90105|0|0|0 / 0|0.8668|0.0000%|
|G12 W1|0.00225|0.01435|0.01268|432|224|0 / 0|0.0912|0.0964%|
|G12 strong|0.00103|0.01374|0.01225|432|220|0 / 0|0.0924|0.1960%|

Assembly used 945.7 CPU seconds including 30.5 for observations. The complete sweep used 49.3 more CPU seconds. The sum was 1464.6 elapsed seconds, with a 4,848 MiB process peak. [Archive](D7.npz) · [Timings](timing.csv)
