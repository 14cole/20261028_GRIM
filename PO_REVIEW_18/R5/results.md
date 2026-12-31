# Drawing C · paired results

[Interpretation](README.md) · [Level data](levels.csv.gz) · [Individual cuts](cuts.csv) · [Every depth](depth.csv) · [All QR checks](qr.csv)

Counts include all 432 samples per frequency. Each quarter turn repeats one of 108 distinct combinations. Pairs are ordinary coupled → W1. The default comparison is the independent, ordinary 16-span-cell Q246 reference. A gain moves inside ±3 dB and a loss moves outside. The fitted comparison uses the same independent mesh with its own weight-one interior fit. Both columns use signed trial minus reference before thresholding.

## Misses and transitions

|GHz and space|Ordinary misses|Gain / loss|Fitted misses|Gain / loss|W1 misses both|Median error, dB|Max error, dB|
|---|---:|---:|---:|---:|---:|---:|---:|
|[9.9999 · T8](low_T8.png)|120 → 80|56 / 16|100 → 76|44 / 20|76|0.835 → 0.692|11.164 → 9.813|
|[9.9999 · T8c](low_T8c.png)|124 → 44|84 / 4|136 → 48|92 / 4|44|1.075 → 0.366|14.774 → 9.315|
|[9.9999 · T12](low_T12.png)|60 → 0|60 / 0|56 → 0|56 / 0|0|0.323 → 0.139|12.404 → 2.190|
|[9.9999 · L12](low_L12.png)|40 → 8|32 / 0|36 → 4|32 / 0|4|0.356 → 0.191|14.154 → 3.973|
|[9.9999 · G12](low_G12.png)|108 → 0|108 / 0|104 → 4|100 / 0|0|0.563 → 0.117|17.702 → 2.852|
|[10.0000 · T8](center_T8.png)|176 → 84|104 / 12|176 → 76|112 / 12|76|2.178 → 0.684|21.591 → 9.810|
|[10.0000 · T8c](center_T8c.png)|120 → 44|88 / 12|116 → 48|80 / 12|44|1.032 → 0.372|16.943 → 9.786|
|[10.0000 · T12](center_T12.png)|152 → 0|152 / 0|148 → 0|148 / 0|0|1.373 → 0.135|22.175 → 2.662|
|[10.0000 · L12](center_L12.png)|52 → 8|44 / 0|44 → 4|40 / 0|4|0.244 → 0.164|12.453 → 4.444|
|[10.0000 · G12](center_G12.png)|36 → 0|36 / 0|40 → 4|36 / 0|0|0.263 → 0.122|8.554 → 2.967|
|[10.0001 · T8](high_T8.png)|112 → 84|44 / 16|112 → 76|48 / 12|76|0.804 → 0.718|8.844 → 9.800|
|[10.0001 · T8c](high_T8c.png)|72 → 44|44 / 16|76 → 48|48 / 20|44|0.688 → 0.390|10.806 → 9.822|
|[10.0001 · T12](high_T12.png)|28 → 0|28 / 0|28 → 0|28 / 0|0|0.274 → 0.134|8.789 → 2.699|
|[10.0001 · L12](high_L12.png)|96 → 8|88 / 0|96 → 4|92 / 0|4|0.592 → 0.167|14.081 → 4.479|
|[10.0001 · G12](high_G12.png)|12 → 4|8 / 0|12 → 4|8 / 0|4|0.224 → 0.131|6.952 → 3.110|

## Depth and polarization

Pool the three frequencies with equal weight, counting every level. Depth is below the ordinary reference peak on that elevation, polarization and frequency cut. Each cell gives the misses before and after the fit.

|Cut depth|Samples per space|T8|T8c|T12|L12|G12|
|---|---:|---:|---:|---:|---:|---:|
|HH · 0–10 dB|528|164 → 48|128 → 24|92 → 0|76 → 0|64 → 0|
|HH · 10–20 dB|120|96 → 96|92 → 24|88 → 0|88 → 12|64 → 0|
|VV · 0–10 dB|540|80 → 72|28 → 36|20 → 0|0 → 0|4 → 0|
|VV · 10–20 dB|96|60 → 24|56 → 36|32 → 0|12 → 0|24 → 4|
|VV · 20–30 dB|12|8 → 8|12 → 12|8 → 0|12 → 12|0 → 0|

## Independent interior checks

Body and fin values are RMS components across held positions and incident columns, with incident amplitude one. Inside counts simultaneous improvement on the two held groups. Joint adds a smaller absolute exterior error. The last column counts gains and losses among samples with both interior checks improved. Surface shows the median scaled surface residual after fitting, relative to the scaled drive. See [sector contributions](sectors.csv).

|GHz and space|Body|Fin|Surface|Inside|Joint|Joint gain / loss|
|---|---:|---:|---:|---:|---:|---:|
|9.9999 · T8|0.35201 → 0.00902|0.90868 → 0.31362|0.522%|432|280|56 / 16|
|9.9999 · T8c|0.39515 → 0.01267|0.68319 → 0.19836|0.621%|432|308|84 / 4|
|9.9999 · T12|0.22037 → 0.00746|0.33290 → 0.03476|0.341%|432|284|60 / 0|
|9.9999 · L12|0.20012 → 0.00784|0.49605 → 0.07182|0.408%|432|248|32 / 0|
|9.9999 · G12|0.53647 → 0.00763|0.18968 → 0.03952|0.321%|432|300|108 / 0|
|10.0000 · T8|1.24181 → 0.00901|0.87006 → 0.31365|0.521%|432|304|104 / 12|
|10.0000 · T8c|0.70169 → 0.01266|0.60290 → 0.19839|0.621%|432|276|88 / 12|
|10.0000 · T12|1.15721 → 0.00746|0.79578 → 0.03476|0.341%|432|320|152 / 0|
|10.0000 · L12|0.28653 → 0.00784|0.35512 → 0.07184|0.407%|432|272|44 / 0|
|10.0000 · G12|0.35006 → 0.00763|0.15980 → 0.03952|0.321%|432|288|36 / 0|
|10.0001 · T8|0.42692 → 0.00901|0.65507 → 0.31368|0.521%|432|276|44 / 16|
|10.0001 · T8c|0.44159 → 0.01265|0.94829 → 0.19842|0.622%|432|272|44 / 16|
|10.0001 · T12|0.25066 → 0.00745|0.55966 → 0.03476|0.341%|432|288|28 / 0|
|10.0001 · L12|0.45132 → 0.00784|0.28443 → 0.07185|0.407%|432|300|88 / 0|
|10.0001 · G12|0.15872 → 0.00762|0.15367 → 0.03952|0.321%|432|264|8 / 0|

## Largest remaining absolute level difference in each trial

Use the first azimuth in a tie. The last column spans the five independent numerical prescriptions on the same control mesh. It does not bound error. Levels are in dBsm, differences, depths and ranges in dB.

|GHz and space|Az / el|Ref|Depth|Plain|Diff|W1|Diff|Fitted ref|W1 diff|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|9.9999 · T8|45° / -60° HH|-34.853|16.521|-27.815|+7.038|-25.040|+9.813|-33.999|+8.959|0.854|
|9.9999 · T8c|15° / 60° VV|-42.350|23.269|-31.969|+10.381|-33.035|+9.315|-40.727|+7.692|2.128|
|9.9999 · T12|15° / 60° VV|-42.350|23.269|-38.079|+4.270|-40.160|+2.190|-40.727|+0.567|2.128|
|9.9999 · L12|15° / 60° VV|-42.350|23.269|-38.546|+3.804|-38.377|+3.973|-40.727|+2.350|2.128|
|9.9999 · G12|85° / 60° VV|-37.074|17.994|-32.606|+4.468|-39.926|-2.852|-36.815|-3.112|0.523|
|10.0000 · T8|45° / -60° HH|-34.843|16.531|-26.272|+8.571|-25.033|+9.810|-33.993|+8.960|0.850|
|10.0000 · T8c|15° / 60° VV|-42.824|23.766|-33.956|+8.868|-33.038|+9.786|-40.733|+7.695|2.588|
|10.0000 · T12|15° / 60° VV|-42.824|23.766|-38.816|+4.008|-40.161|+2.662|-40.733|+0.571|2.588|
|10.0000 · L12|15° / 60° VV|-42.824|23.766|-37.838|+4.986|-38.380|+4.444|-40.733|+2.353|2.588|
|10.0000 · G12|85° / 60° VV|-36.968|17.910|-45.522|-8.554|-39.935|-2.967|-36.823|-3.112|0.514|
|10.0001 · T8|45° / -60° HH|-34.825|16.529|-32.229|+2.596|-25.026|+9.800|-33.987|+8.962|0.838|
|10.0001 · T8c|15° / 60° VV|-42.863|23.820|-32.464|+10.398|-33.041|+9.822|-40.739|+7.698|2.611|
|10.0001 · T12|15° / 60° VV|-42.863|23.820|-40.159|+2.703|-40.163|+2.699|-40.739|+0.575|2.611|
|10.0001 · L12|15° / 60° VV|-42.863|23.820|-35.357|+7.506|-38.384|+4.479|-40.739|+2.355|2.611|
|10.0001 · G12|85° / 60° VV|-36.834|17.791|-43.786|-6.952|-39.944|-3.110|-36.831|-3.113|0.514|

## Change the reference at 10 GHz

Use both grid sizes and prescriptions without refitting the coupled trial. A split means at least one reference passes and another fails. Close means the four reference levels span at most 0.5 dB. [Per-look data](center_refinement.csv.gz) · [All counts](refinement.csv)

|Space|Q16 miss|Q24 miss|Fit16 miss|Fit24 miss|Pass all|Miss all|Split|Miss all and close|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T8 · plain|176|176|176|172|256|172|4|128|
|T8 · W1|84|84|76|76|348|76|8|60|
|T8c · plain|120|116|116|116|312|112|8|80|
|T8c · W1|44|48|48|52|380|44|8|32|
|T12 · plain|152|152|148|148|280|148|4|108|
|T12 · W1|0|4|0|0|428|0|4|0|
|L12 · plain|52|56|44|56|376|44|12|20|
|L12 · W1|8|8|4|4|424|4|4|4|
|G12 · plain|36|32|40|40|392|32|8|20|
|G12 · W1|0|4|4|4|428|0|4|0|

## CPU seconds and memory

Build includes the observation work shown separately. Sweep includes all five current spaces, all six settings and any QR tests. W1 times are additional CPU seconds after each ordinary solution. They include the shared SVD and the three scalar filters. RSS is the larger of the build and sweep peaks in MiB. [Full timings](timing.csv)

|GHz|Build|Probes|Sweep|Elapsed, s|RSS|T8|T8c|T12|L12|G12|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|[9.9999](low.npz)|1067.3|42.0|153.5|1329.6|5397|3.67|3.74|4.93|5.07|6.75|
|[10.0000](center.npz)|1100.6|44.7|178.9|1417.2|5396|3.72|3.83|4.94|5.02|6.82|
|[10.0001](high.npz)|1070.9|42.3|156.7|1284.9|5397|3.73|3.77|5.31|5.32|6.79|
