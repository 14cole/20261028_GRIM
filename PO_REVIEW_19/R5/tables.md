# Per-look comparisons by drawing

[Signed levels](levels.csv.gz) · [Totals](summary.csv) · [Each cut](cuts.csv) · [Depth counts](depth.csv) · [Regional totals](region.csv)

Each row includes 432 samples, with quarter turns counted. Absolute error uses the finer ordinary reference. A gain moves from over 3 dB to within 3 dB compared with the plain trial on the same basis. A loss goes the other way. The fine fitted reference is a separate check. A split means that the reference choice changes the verdict. Depth uses the fine ordinary peak on each elevation and polarization cut.

## S at 5 GHz

[T12 by azimuth](S5_T12.png) · [G12 by azimuth](S5_G12.png)

|Space and fit|Miss|Gain / loss|Fitted miss|Fitted gain / loss|Pass all|Miss all|Split|Median, dB|Max, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0|0 / 0|0|0 / 0|432|0|0|0.050|1.804|
|T12 W1|0|0 / 0|0|0 / 0|432|0|0|0.035|1.749|
|T12 strong|0|0 / 0|0|0 / 0|432|0|0|0.032|1.777|
|G12 plain|0|0 / 0|0|0 / 0|432|0|0|0.067|1.794|
|G12 W1|0|0 / 0|0|0 / 0|432|0|0|0.066|1.713|
|G12 strong|0|0 / 0|0|0 / 0|432|0|0|0.079|1.753|

The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.

|Space and fit|Az / el|Trial|Fine|Error|Depth|Fitted|Error|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|15° / -60° HH|-37.188|-35.384|-1.804|14.457|-35.429|-1.760|0.594|
|T12 W1|15° / -60° HH|-37.134|-35.384|-1.749|14.457|-35.429|-1.705|0.594|
|T12 strong|15° / -60° HH|-37.162|-35.384|-1.777|14.457|-35.429|-1.733|0.594|
|G12 plain|15° / -60° HH|-37.179|-35.384|-1.794|14.457|-35.429|-1.750|0.594|
|G12 W1|15° / -60° HH|-37.097|-35.384|-1.713|14.457|-35.429|-1.669|0.594|
|G12 strong|15° / -60° HH|-37.138|-35.384|-1.753|14.457|-35.429|-1.709|0.594|

|Depth|Samples|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|
|HH 0–10 dB|188|0|0|0|0|0|0|
|HH 10–20 dB|28|0|0|0|0|0|0|
|VV 0–10 dB|176|0|0|0|0|0|0|
|VV 10–20 dB|40|0|0|0|0|0|0|

RMS values are relative to unit incident amplitude. Inside counts trials with both held groups improved. Closer also requires a smaller absolute level error. Joint gains and losses count crossings among those with both held groups improved. Root and surface report the median relative norm.

|Space and fit|Body|Fins|Tipward|Inside|Closer|Joint gain / loss|Root|Surface|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0.03195|0.01058|0.01114|0|0|0 / 0|0.0497|0.0000%|
|T12 W1|0.00082|0.00699|0.00727|428|276|0 / 0|0.0408|0.0392%|
|T12 strong|0.00040|0.00663|0.00701|432|224|0 / 0|0.0410|0.0841%|
|G12 plain|0.03582|0.01222|0.01308|0|0|0 / 0|0.0581|0.0000%|
|G12 W1|0.00088|0.00685|0.00735|420|260|0 / 0|0.0431|0.0385%|
|G12 strong|0.00041|0.00606|0.00666|428|220|0 / 0|0.0432|0.0834%|

Assembly used 926.1 CPU seconds including 30.1 for observations. The complete sweep used 51.4 more CPU seconds. The sum was 1336.1 elapsed seconds, with a 4,831 MiB process peak. [Archive](S5.npz) · [Timings](timing.csv)

## O at 5 GHz

[T12 by azimuth](O5_T12.png) · [G12 by azimuth](O5_G12.png)

|Space and fit|Miss|Gain / loss|Fitted miss|Fitted gain / loss|Pass all|Miss all|Split|Median, dB|Max, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0|0 / 0|0|0 / 0|432|0|0|0.056|1.973|
|T12 W1|0|0 / 0|0|0 / 0|432|0|0|0.053|1.926|
|T12 strong|0|0 / 0|0|0 / 0|432|0|0|0.044|1.955|
|G12 plain|0|0 / 0|0|0 / 0|432|0|0|0.066|1.966|
|G12 W1|0|0 / 0|0|0 / 0|432|0|0|0.074|1.890|
|G12 strong|0|0 / 0|0|0 / 0|432|0|0|0.072|1.936|

The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.

|Space and fit|Az / el|Trial|Fine|Error|Depth|Fitted|Error|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|15° / -60° HH|-38.395|-36.423|-1.973|15.399|-36.483|-1.913|0.696|
|T12 W1|15° / -60° HH|-38.348|-36.423|-1.926|15.399|-36.483|-1.865|0.696|
|T12 strong|15° / -60° HH|-38.377|-36.423|-1.955|15.399|-36.483|-1.895|0.696|
|G12 plain|15° / -60° HH|-38.389|-36.423|-1.966|15.399|-36.483|-1.906|0.696|
|G12 W1|15° / -60° HH|-38.313|-36.423|-1.890|15.399|-36.483|-1.830|0.696|
|G12 strong|15° / -60° HH|-38.358|-36.423|-1.936|15.399|-36.483|-1.876|0.696|

|Depth|Samples|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|
|HH 0–10 dB|180|0|0|0|0|0|0|
|HH 10–20 dB|32|0|0|0|0|0|0|
|HH 20–30 dB|4|0|0|0|0|0|0|
|VV 0–10 dB|172|0|0|0|0|0|0|
|VV 10–20 dB|32|0|0|0|0|0|0|
|VV 20–30 dB|12|0|0|0|0|0|0|

RMS values are relative to unit incident amplitude. Inside counts trials with both held groups improved. Closer also requires a smaller absolute level error. Joint gains and losses count crossings among those with both held groups improved. Root and surface report the median relative norm.

|Space and fit|Body|Fins|Tipward|Inside|Closer|Joint gain / loss|Root|Surface|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0.03188|0.01405|0.01497|0|0|0 / 0|0.0607|0.0000%|
|T12 W1|0.00082|0.00688|0.00717|424|264|0 / 0|0.0403|0.0390%|
|T12 strong|0.00040|0.00646|0.00682|432|224|0 / 0|0.0403|0.0842%|
|G12 plain|0.03569|0.01556|0.01676|0|0|0 / 0|0.0667|0.0000%|
|G12 W1|0.00087|0.00688|0.00740|420|252|0 / 0|0.0421|0.0382%|
|G12 strong|0.00041|0.00600|0.00658|432|220|0 / 0|0.0422|0.0836%|

Assembly used 931.4 CPU seconds including 29.4 for observations. The complete sweep used 49.7 more CPU seconds. The sum was 1141.7 elapsed seconds, with a 4,831 MiB process peak. [Archive](O5.npz) · [Timings](timing.csv)

## K at 5 GHz

[T12 by azimuth](K5_T12.png) · [G12 by azimuth](K5_G12.png)

|Space and fit|Miss|Gain / loss|Fitted miss|Fitted gain / loss|Pass all|Miss all|Split|Median, dB|Max, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0|0 / 0|0|0 / 0|432|0|0|0.062|1.722|
|T12 W1|0|0 / 0|0|0 / 0|432|0|0|0.055|1.679|
|T12 strong|0|0 / 0|0|0 / 0|432|0|0|0.036|1.706|
|G12 plain|0|0 / 0|4|0 / 0|428|0|4|0.073|2.515|
|G12 W1|0|0 / 0|4|0 / 0|428|0|4|0.071|2.428|
|G12 strong|0|0 / 0|4|0 / 0|428|0|4|0.080|2.563|

The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.

|Space and fit|Az / el|Trial|Fine|Error|Depth|Fitted|Error|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|15° / -60° HH|-37.031|-35.309|-1.722|14.349|-35.359|-1.672|0.684|
|T12 W1|15° / -60° HH|-36.988|-35.309|-1.679|14.349|-35.359|-1.629|0.684|
|T12 strong|15° / -60° HH|-37.015|-35.309|-1.706|14.349|-35.359|-1.656|0.684|
|G12 plain|25° / 60° VV|-50.763|-48.249|-2.515|28.103|-47.613|-3.150|1.056|
|G12 W1|25° / 60° VV|-50.677|-48.249|-2.428|28.103|-47.613|-3.063|1.056|
|G12 strong|25° / 60° VV|-50.812|-48.249|-2.563|28.103|-47.613|-3.198|1.056|

|Depth|Samples|T12 plain|T12 W1|T12 strong|G12 plain|G12 W1|G12 strong|
|---|---:|---:|---:|---:|---:|---:|---:|
|HH 0–10 dB|192|0|0|0|0|0|0|
|HH 10–20 dB|24|0|0|0|0|0|0|
|VV 0–10 dB|180|0|0|0|0|0|0|
|VV 10–20 dB|28|0|0|0|0|0|0|
|VV 20–30 dB|8|0|0|0|0|0|0|

RMS values are relative to unit incident amplitude. Inside counts trials with both held groups improved. Closer also requires a smaller absolute level error. Joint gains and losses count crossings among those with both held groups improved. Root and surface report the median relative norm.

|Space and fit|Body|Fins|Tipward|Inside|Closer|Joint gain / loss|Root|Surface|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T12 plain|0.03066|0.01133|0.01184|0|0|0 / 0|0.0497|0.0000%|
|T12 W1|0.00082|0.00687|0.00717|420|276|0 / 0|0.0404|0.0389%|
|T12 strong|0.00040|0.00646|0.00682|432|232|0 / 0|0.0405|0.0840%|
|G12 plain|0.03435|0.01302|0.01379|0|0|0 / 0|0.0589|0.0000%|
|G12 W1|0.00087|0.00681|0.00730|416|256|0 / 0|0.0420|0.0381%|
|G12 strong|0.00041|0.00596|0.00653|432|212|0 / 0|0.0421|0.0833%|

Assembly used 921.7 CPU seconds including 30.1 for observations. The complete sweep used 48.6 more CPU seconds. The sum was 1128.5 elapsed seconds, with a 4,824 MiB process peak. [Archive](K5.npz) · [Timings](timing.csv)
