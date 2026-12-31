# Drawing A · paired results

[Interpretation](README.md) · [Level data](levels.csv.gz) · [Individual cuts](cuts.csv) · [Every depth](depth.csv) · [All QR checks](qr.csv)

Counts include all 432 samples per frequency. Each quarter turn repeats one of 108 distinct combinations. Pairs are ordinary coupled → W1. The default comparison is the independent, ordinary 16-span-cell Q246 reference. A gain moves inside ±3 dB and a loss moves outside. The fitted comparison uses the same independent mesh with its own weight-one interior fit. Both columns use signed trial minus reference before thresholding.

## Misses and transitions

|GHz and space|Ordinary misses|Gain / loss|Fitted misses|Gain / loss|W1 misses both|Median error, dB|Max error, dB|
|---|---:|---:|---:|---:|---:|---:|---:|
|[9.9999 · T8](low_T8.png)|136 → 112|44 / 20|140 → 108|48 / 16|108|1.277 → 1.392|14.192 → 12.735|
|[9.9999 · T8c](low_T8c.png)|180 → 148|60 / 28|172 → 148|60 / 36|144|2.066 → 0.889|21.633 → 13.799|
|[9.9999 · T12](low_T12.png)|28 → 0|28 / 0|24 → 4|24 / 4|0|0.277 → 0.173|8.462 → 2.312|
|[9.9999 · L12](low_L12.png)|16 → 16|12 / 12|12 → 8|8 / 4|8|0.250 → 0.207|7.206 → 5.234|
|[9.9999 · G12](low_G12.png)|132 → 0|132 / 0|136 → 4|136 / 4|0|1.032 → 0.132|20.150 → 2.613|
|[10.0000 · T8](center_T8.png)|284 → 116|172 / 4|284 → 108|180 / 4|108|17.685 → 1.370|47.218 → 12.673|
|[10.0000 · T8c](center_T8c.png)|200 → 148|84 / 32|196 → 148|80 / 32|144|2.135 → 0.851|21.896 → 13.699|
|[10.0000 · T12](center_T12.png)|192 → 0|192 / 0|192 → 4|188 / 0|0|2.530 → 0.175|25.180 → 2.528|
|[10.0000 · L12](center_L12.png)|24 → 12|16 / 4|16 → 8|12 / 4|8|0.266 → 0.222|8.441 → 5.338|
|[10.0000 · G12](center_G12.png)|36 → 0|36 / 0|32 → 4|32 / 4|0|0.359 → 0.132|8.817 → 2.535|
|[10.0001 · T8](high_T8.png)|160 → 120|56 / 16|156 → 108|56 / 8|108|1.178 → 1.346|32.358 → 12.675|
|[10.0001 · T8c](high_T8c.png)|172 → 148|52 / 28|176 → 148|52 / 24|144|1.648 → 0.758|12.254 → 13.610|
|[10.0001 · T12](high_T12.png)|40 → 0|40 / 0|36 → 4|36 / 4|0|0.435 → 0.179|7.302 → 2.739|
|[10.0001 · L12](high_L12.png)|76 → 12|64 / 0|72 → 8|64 / 0|8|0.531 → 0.229|16.750 → 5.382|
|[10.0001 · G12](high_G12.png)|16 → 0|16 / 0|16 → 4|16 / 4|0|0.298 → 0.145|5.709 → 2.618|

## Depth and polarization

Pool the three frequencies with equal weight, counting every level. Depth is below the ordinary reference peak on that elevation, polarization and frequency cut. Each cell gives the misses before and after the fit.

|Cut depth|Samples per space|T8|T8c|T12|L12|G12|
|---|---:|---:|---:|---:|---:|---:|
|HH · 0–10 dB|552|240 → 96|244 → 144|108 → 0|28 → 0|88 → 0|
|HH · 10–20 dB|96|84 → 72|76 → 96|60 → 0|44 → 0|40 → 0|
|VV · 0–10 dB|564|192 → 132|188 → 144|52 → 0|8 → 0|12 → 0|
|VV · 10–20 dB|84|64 → 48|44 → 60|40 → 0|36 → 40|44 → 0|

## Independent interior checks

Body and fin values are RMS components across held positions and incident columns, with incident amplitude one. Inside counts simultaneous improvement on the two held groups. Joint adds a smaller absolute exterior error. The last column counts gains and losses among samples with both interior checks improved. Surface shows the median scaled surface residual after fitting, relative to the scaled drive. See [sector contributions](sectors.csv).

|GHz and space|Body|Fin|Surface|Inside|Joint|Joint gain / loss|
|---|---:|---:|---:|---:|---:|---:|
|9.9999 · T8|0.37852 → 0.01099|0.85968 → 0.34894|0.759%|432|228|44 / 20|
|9.9999 · T8c|0.49325 → 0.01661|0.70822 → 0.29223|1.043%|432|300|60 / 28|
|9.9999 · T12|0.35951 → 0.00740|1.55987 → 0.03539|0.343%|432|288|28 / 0|
|9.9999 · L12|0.12628 → 0.00810|0.18284 → 0.06958|0.414%|432|216|12 / 12|
|9.9999 · G12|0.66982 → 0.00787|0.25573 → 0.04648|0.336%|432|324|132 / 0|
|10.0000 · T8|27.47654 → 0.01098|8.45108 → 0.34896|0.759%|432|380|172 / 4|
|10.0000 · T8c|0.95654 → 0.01659|0.72040 → 0.29224|1.044%|432|328|84 / 32|
|10.0000 · T12|2.40120 → 0.00740|1.79747 → 0.03539|0.343%|432|372|192 / 0|
|10.0000 · L12|0.27195 → 0.00810|0.18714 → 0.06959|0.413%|432|212|16 / 4|
|10.0000 · G12|0.39261 → 0.00787|0.18775 → 0.04648|0.336%|432|300|36 / 0|
|10.0001 · T8|0.52029 → 0.01098|0.84072 → 0.34897|0.759%|432|272|56 / 16|
|10.0001 · T8c|0.53354 → 0.01658|0.71113 → 0.29226|1.044%|432|288|52 / 28|
|10.0001 · T12|0.25092 → 0.00740|0.34277 → 0.03539|0.342%|432|284|40 / 0|
|10.0001 · L12|0.41119 → 0.00810|0.20197 → 0.06959|0.413%|432|288|64 / 0|
|10.0001 · G12|0.18989 → 0.00786|0.21036 → 0.04649|0.335%|432|268|16 / 0|

## Largest remaining absolute level difference in each trial

Use the first azimuth in a tie. The last column spans the five independent numerical prescriptions on the same control mesh. It does not bound error. Levels are in dBsm, differences, depths and ranges in dB.

|GHz and space|Az / el|Ref|Depth|Plain|Diff|W1|Diff|Fitted ref|W1 diff|Range|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|9.9999 · T8|20° / 60° HH|-38.083|15.079|-26.585|+11.498|-25.348|+12.735|-37.675|+12.327|0.938|
|9.9999 · T8c|55° / -60° VV|-20.723|1.365|-42.356|-21.633|-34.522|-13.799|-20.661|-13.861|0.103|
|9.9999 · T12|15° / 60° HH|-41.175|18.171|-37.276|+3.900|-43.487|-2.312|-39.477|-4.010|1.760|
|9.9999 · L12|35° / 60° VV|-39.207|14.982|-46.413|-7.206|-44.441|-5.234|-40.093|-4.348|1.141|
|9.9999 · G12|15° / 60° HH|-41.175|18.171|-38.022|+3.153|-43.789|-2.613|-39.477|-4.312|1.760|
|10.0000 · T8|20° / 60° HH|-38.019|15.036|-16.949|+21.070|-25.347|+12.673|-37.684|+12.337|0.938|
|10.0000 · T8c|55° / -60° VV|-20.713|1.376|-24.984|-4.271|-34.412|-13.699|-20.643|-13.769|0.111|
|10.0000 · T12|15° / 60° VV|-38.418|14.218|-28.236|+10.182|-40.946|-2.528|-39.253|-1.693|1.335|
|10.0000 · L12|35° / 60° VV|-39.097|14.897|-47.538|-8.441|-44.435|-5.338|-40.089|-4.346|1.245|
|10.0000 · G12|15° / 60° HH|-41.235|18.251|-41.322|-0.087|-43.770|-2.535|-39.477|-4.292|1.816|
|10.0001 · T8|20° / 60° HH|-38.021|15.050|-27.386|+10.634|-25.346|+12.675|-37.692|+12.347|0.938|
|10.0001 · T8c|55° / -60° VV|-20.694|1.380|-28.023|-7.330|-34.304|-13.610|-20.626|-13.678|0.109|
|10.0001 · T12|15° / 60° VV|-38.211|14.039|-40.637|-2.426|-40.950|-2.739|-39.255|-1.695|1.547|
|10.0001 · L12|35° / 60° VV|-39.046|14.873|-55.796|-16.750|-44.427|-5.382|-40.084|-4.343|1.291|
|10.0001 · G12|15° / 60° VV|-38.211|14.039|-41.477|-3.266|-40.829|-2.618|-39.255|-1.574|1.547|

## Change the reference at 10 GHz

Use both grid sizes and prescriptions without refitting the coupled trial. A split means at least one reference passes and another fails. Close means the four reference levels span at most 0.5 dB. [Per-look data](center_refinement.csv.gz) · [All counts](refinement.csv)

|Space|Q16 miss|Q24 miss|Fit16 miss|Fit24 miss|Pass all|Miss all|Split|Miss all and close|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|T8 · plain|284|284|284|284|148|284|0|204|
|T8 · W1|116|108|108|112|312|104|16|56|
|T8c · plain|200|200|196|196|232|196|4|128|
|T8c · W1|148|148|148|144|280|144|8|80|
|T12 · plain|192|192|192|192|240|192|0|120|
|T12 · W1|0|0|4|4|428|0|4|0|
|L12 · plain|24|28|16|24|404|16|12|4|
|L12 · W1|12|16|8|12|416|8|8|0|
|G12 · plain|36|36|32|36|392|28|12|16|
|G12 · W1|0|0|4|4|428|0|4|0|

## CPU seconds and memory

Build includes the observation work shown separately. Sweep includes all five current spaces, all six settings and any QR tests. W1 times are additional CPU seconds after each ordinary solution. They include the shared SVD and the three scalar filters. RSS is the larger of the build and sweep peaks in MiB. [Full timings](timing.csv)

|GHz|Build|Probes|Sweep|Elapsed, s|RSS|T8|T8c|T12|L12|G12|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|[9.9999](low.npz)|1059.3|43.6|178.7|1374.6|4534|4.17|3.94|5.16|5.36|6.88|
|[10.0000](center.npz)|1066.2|44.2|205.6|1368.5|4534|3.91|3.84|5.15|5.50|7.40|
|[10.0001](high.npz)|1070.1|44.6|160.7|1382.3|4532|3.67|4.07|5.05|5.10|6.86|
