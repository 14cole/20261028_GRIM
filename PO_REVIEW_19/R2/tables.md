# Independent grid comparisons

[Main report](README.md) · [Definitions](method.md) · [Levels and differences](levels.csv.gz) · [Count tables](counts.csv) · [Every depth](counts_depth.csv) · [Cuts](counts_cuts.csv)

Each row compares 432 samples, including four rotations of 108 distinct columns. Steps subtract grid a from grid b. Depth is below the first peak on that elevation and polarization cut. A miss exceeds 3 dB in absolute magnitude. All fits use only internal electric fields. No measured data enter the comparison.

## Sensitivity to the grid

The signed step uses the same prescription on both grids. The median and maximum use absolute values. Gains and losses are relative to the ordinary grid step with the same 3 dB test. All root comparisons sum signed flux into the same 40 physical bins.

|Case and GHz|Method|Median, dB|Max, dB|Over 0.5|Over 3|Gain / loss|Max complex step, mm|Median root change|Roots over 10%|Of those within 0.5 dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|[D5](grid_D5.png)|plain|0.100|1.134|24|0|0 / 0|3.360|6.26%|0|0|
|[D5](other_D5.png)|w0.1|0.089|1.131|24|0|0 / 0|3.362|5.81%|0|0|
|[D5](grid_D5.png)|w1|0.080|1.051|20|0|0 / 0|3.383|5.46%|0|0|
|[D5](other_D5.png)|w10|0.095|1.171|16|0|0 / 0|3.376|5.38%|0|0|
|[D5](other_D5.png)|half|0.084|1.045|20|0|0 / 0|3.400|5.50%|0|0|
|[D3](grid_D3.png)|plain|0.036|1.401|4|0|0 / 0|0.576|2.48%|0|0|
|[D3](other_D3.png)|w0.1|0.039|1.404|4|0|0 / 0|0.582|2.09%|0|0|
|[D3](grid_D3.png)|w1|0.038|1.296|4|0|0 / 0|0.576|2.06%|0|0|
|[D3](other_D3.png)|w10|0.034|0.752|4|0|0 / 0|0.577|2.04%|0|0|
|[D3](other_D3.png)|half|0.038|1.407|4|0|0 / 0|0.577|2.06%|0|0|
|[D7](grid_D7.png)|plain|0.250|5.852|136|20|0 / 0|7.321|52.71%|416|280|
|[D7](other_D7.png)|w0.1|0.270|4.062|168|8|12 / 0|6.737|17.03%|360|192|
|[D7](grid_D7.png)|w1|0.207|3.339|116|8|16 / 4|6.435|14.36%|352|236|
|[D7](other_D7.png)|w10|0.230|3.518|100|4|16 / 0|6.321|13.52%|332|244|
|[D7](other_D7.png)|half|0.187|3.508|120|8|16 / 4|6.455|15.38%|360|240|
|[S5](grid_S5.png)|plain|0.102|1.438|28|0|0 / 0|4.059|6.55%|0|0|
|[S5](other_S5.png)|w0.1|0.083|1.436|24|0|0 / 0|4.060|6.03%|0|0|
|[S5](grid_S5.png)|w1|0.128|1.361|20|0|0 / 0|4.080|5.68%|0|0|
|[S5](other_S5.png)|w10|0.122|1.494|24|0|0 / 0|4.079|5.59%|0|0|
|[S5](other_S5.png)|half|0.112|1.355|20|0|0 / 0|4.097|5.71%|0|0|
|[O5](grid_O5.png)|plain|0.098|1.453|28|0|0 / 0|3.389|6.25%|0|0|
|[O5](other_O5.png)|w0.1|0.087|1.449|24|0|0 / 0|3.392|5.81%|0|0|
|[O5](grid_O5.png)|w1|0.090|1.345|20|0|0 / 0|3.410|5.45%|0|0|
|[O5](other_O5.png)|w10|0.109|1.496|28|0|0 / 0|3.407|5.38%|0|0|
|[O5](other_O5.png)|half|0.085|1.339|20|0|0 / 0|3.428|5.49%|0|0|
|[K5](grid_K5.png)|plain|0.084|1.072|20|0|0 / 0|3.452|6.17%|0|0|
|[K5](other_K5.png)|w0.1|0.077|1.069|20|0|0 / 0|3.454|5.72%|0|0|
|[K5](grid_K5.png)|w1|0.084|0.995|16|0|0 / 0|3.475|5.38%|0|0|
|[K5](other_K5.png)|w10|0.117|1.109|16|0|0 / 0|3.469|5.31%|0|0|
|[K5](other_K5.png)|half|0.084|0.988|24|0|0 / 0|3.493|5.42%|0|0|

## Largest step in each comparison

The last column spans ordinary and W1 levels across both grids at the listed direction. The range measures numerical sensitivity. Absolute error remains unknown.

|Case and GHz|Method|Az / el|Coarse, dBsm|Fine, dBsm|Step, dB|Depth, dB|Range, dB|
|---|---:|---:|---:|---:|---:|---:|---:|
|D5|plain|50° / -60° VV|-34.396|-35.530|-1.134|17.849|1.318|
|D5|w0.1|50° / -60° VV|-34.443|-35.574|-1.131|17.886|1.318|
|D5|w1|50° / -60° VV|-34.663|-35.714|-1.051|18.114|1.318|
|D5|w10|50° / -60° VV|-34.450|-35.620|-1.171|17.944|1.318|
|D5|half|50° / -60° VV|-34.658|-35.703|-1.045|18.086|1.318|
|D3|plain|75° / -60° VV|-59.220|-60.621|-1.401|43.048|1.586|
|D3|w0.1|75° / -60° VV|-59.225|-60.628|-1.404|43.054|1.586|
|D3|w1|75° / -60° VV|-59.510|-60.806|-1.296|43.338|1.586|
|D3|w10|75° / -60° VV|-60.983|-61.735|-0.752|44.819|1.586|
|D3|half|75° / -60° VV|-59.331|-60.738|-1.407|43.159|1.586|
|D7|plain|20° / +60° HH|-41.734|-47.586|-5.852|15.460|5.852|
|D7|w0.1|20° / +60° HH|-43.501|-47.563|-4.062|17.239|5.852|
|D7|w1|20° / +60° HH|-44.087|-47.427|-3.339|17.932|5.852|
|D7|w10|20° / +60° HH|-43.722|-47.239|-3.518|17.695|5.852|
|D7|half|20° / +60° HH|-44.177|-47.684|-3.508|17.924|5.852|
|S5|plain|50° / -60° VV|-35.083|-36.521|-1.438|18.491|1.640|
|S5|w0.1|50° / -60° VV|-35.132|-36.568|-1.436|18.529|1.640|
|S5|w1|50° / -60° VV|-35.362|-36.723|-1.361|18.766|1.640|
|S5|w10|50° / -60° VV|-35.124|-36.618|-1.494|18.572|1.640|
|S5|half|50° / -60° VV|-35.355|-36.710|-1.355|18.737|1.640|
|O5|plain|50° / -60° VV|-36.355|-37.808|-1.453|19.868|1.677|
|O5|w0.1|50° / -60° VV|-36.411|-37.860|-1.449|19.913|1.677|
|O5|w1|50° / -60° VV|-36.687|-38.032|-1.345|20.196|1.677|
|O5|w10|50° / -60° VV|-36.436|-37.932|-1.496|19.988|1.677|
|O5|half|50° / -60° VV|-36.676|-38.015|-1.339|20.162|1.677|
|K5|plain|50° / -60° VV|-33.835|-34.907|-1.072|17.658|1.248|
|K5|w0.1|50° / -60° VV|-33.881|-34.950|-1.069|17.693|1.248|
|K5|w1|50° / -60° VV|-34.089|-35.084|-0.995|17.907|1.248|
|K5|w10|50° / -60° VV|-33.879|-34.988|-1.109|17.740|1.248|
|K5|half|50° / -60° VV|-34.086|-35.074|-0.988|17.884|1.248|

## Bare, incremental and mixed levels

The first two comparisons use ordinary a and b levels on the bare hull and on the connected minus bare complex field. The mixed total compares ordinary a against W1 b on the connected vehicle. All three use 432 samples.

|Case and GHz|Comparison|Median, dB|Max, dB|Over 0.5|Over 3|
|---|---:|---:|---:|---:|---:|
|[D5](parts_D5.png)|bare|0.029|0.101|0|0|
|[D5](parts_D5.png)|increment|0.132|1.643|20|0|
|[D5](parts_D5.png)|ordinary_to_fit|0.113|1.355|36|0|
|[D3](parts_D3.png)|bare|0.007|0.092|0|0|
|[D3](parts_D3.png)|increment|0.038|0.393|0|0|
|[D3](parts_D3.png)|ordinary_to_fit|0.034|1.586|4|0|
|[D7](parts_D7.png)|bare|0.045|0.458|0|0|
|[D7](parts_D7.png)|increment|0.386|11.549|164|28|
|[D7](parts_D7.png)|ordinary_to_fit|0.223|5.693|164|20|
|[S5](parts_S5.png)|bare|0.029|0.101|0|0|
|[S5](parts_S5.png)|increment|0.133|1.444|20|0|
|[S5](parts_S5.png)|ordinary_to_fit|0.138|1.640|28|0|
|[O5](parts_O5.png)|bare|0.029|0.101|0|0|
|[O5](parts_O5.png)|increment|0.131|1.373|20|0|
|[O5](parts_O5.png)|ordinary_to_fit|0.106|1.677|40|0|
|[K5](parts_K5.png)|bare|0.029|0.101|0|0|
|[K5](parts_K5.png)|increment|0.108|3.147|32|4|
|[K5](parts_K5.png)|ordinary_to_fit|0.093|1.248|28|0|

## Effects of the fit on a fixed grid

Each entry in the two shift columns counts a change from the ordinary result on that grid. Held field RMS compares Cartesian components across all directions. The last column counts samples where both held body and fin RMS decreased.

|Case, GHz and grid|Method|Max shift, dB|Over 0.5|Over 3|Held body|Held fin|Both lower|
|---|---:|---:|---:|---:|---:|---:|---:|
|[D5a](fit_D5a.png)|w1|1.433|8|0|0.02075 → 0.00203|0.04367 → 0.03999|376|
|[D5a](fit_D5a.png)|w10|0.673|12|0|0.02075 → 0.00121|0.04367 → 0.03937|364|
|[D5b](fit_D5b.png)|w1|0.627|4|0|0.00886 → 0.00084|0.00862 → 0.00576|428|
|[D5b](fit_D5b.png)|w10|0.343|0|0|0.00886 → 0.00053|0.00862 → 0.00542|428|
|[D3a](fit_D3a.png)|w1|0.290|0|0|0.01681 → 0.00041|0.03378 → 0.01509|432|
|[D3a](fit_D3a.png)|w10|1.763|8|0|0.01681 → 0.00018|0.03378 → 0.01458|432|
|[D3b](fit_D3b.png)|w1|0.185|0|0|0.06011 → 0.00021|0.00731 → 0.00246|432|
|[D3b](fit_D3b.png)|w10|1.114|4|0|0.06011 → 0.00010|0.00731 → 0.00186|432|
|[D7a](fit_D7a.png)|w1|2.657|140|0|0.19308 → 0.00784|0.32908 → 0.06339|432|
|[D7a](fit_D7a.png)|w10|3.733|136|8|0.19308 → 0.00663|0.32908 → 0.06215|432|
|[D7b](fit_D7b.png)|w1|0.380|0|0|0.03305 → 0.00308|0.06362 → 0.01124|432|
|[D7b](fit_D7b.png)|w10|0.681|4|0|0.03305 → 0.00242|0.06362 → 0.00988|432|
|[S5a](fit_S5a.png)|w1|0.554|4|0|0.02176 → 0.00207|0.04548 → 0.04169|356|
|[S5a](fit_S5a.png)|w10|0.761|8|0|0.02176 → 0.00122|0.04548 → 0.04113|360|
|[S5b](fit_S5b.png)|w1|0.266|0|0|0.00932 → 0.00084|0.00918 → 0.00586|432|
|[S5b](fit_S5b.png)|w10|0.221|0|0|0.00932 → 0.00054|0.00918 → 0.00559|428|
|[O5a](fit_O5a.png)|w1|1.285|8|0|0.02076 → 0.00203|0.04371 → 0.04003|372|
|[O5a](fit_O5a.png)|w10|0.756|8|0|0.02076 → 0.00121|0.04371 → 0.03941|364|
|[O5b](fit_O5b.png)|w1|0.537|4|0|0.00886 → 0.00084|0.00862 → 0.00576|428|
|[O5b](fit_O5b.png)|w10|0.260|0|0|0.00886 → 0.00053|0.00862 → 0.00543|428|
|[K5a](fit_K5a.png)|w1|0.923|8|0|0.02081 → 0.00199|0.04331 → 0.03949|376|
|[K5a](fit_K5a.png)|w10|0.657|12|0|0.02081 → 0.00119|0.04331 → 0.03888|364|
|[K5b](fit_K5b.png)|w1|0.635|4|0|0.00905 → 0.00084|0.00887 → 0.00574|432|
|[K5b](fit_K5b.png)|w10|0.601|4|0|0.00905 → 0.00053|0.00887 → 0.00542|432|

## Weak levels

Each cell gives the number of grid steps over 3 dB divided by the samples in that bin. Depth uses the coarse peak and level separately for each method. Bins include their lower endpoints.

|Case and GHz|Polarization|Depth, dB|Ordinary|Weight 0.1|W1|Weight 10|Half|
|---|---:|---:|---:|---:|---:|---:|---:|
|D3|HH|0–10|0 / 184|0 / 184|0 / 184|0 / 184|0 / 184|
|D3|HH|10–20|0 / 32|0 / 32|0 / 32|0 / 32|0 / 32|
|D3|VV|0–10|0 / 176|0 / 176|0 / 176|0 / 176|0 / 176|
|D3|VV|10–20|0 / 32|0 / 32|0 / 32|0 / 32|0 / 32|
|D3|VV|30–40|0 / 4|0 / 4|0 / 4|0 / 4|0 / 4|
|D3|VV|40–50|0 / 4|0 / 4|0 / 4|0 / 4|0 / 4|
|D5|HH|0–10|0 / 184|0 / 184|0 / 188|0 / 188|0 / 188|
|D5|HH|10–20|0 / 32|0 / 32|0 / 28|0 / 28|0 / 28|
|D5|VV|0–10|0 / 176|0 / 176|0 / 176|0 / 176|0 / 176|
|D5|VV|10–20|0 / 32|0 / 32|0 / 32|0 / 32|0 / 32|
|D5|VV|20–30|0 / 8|0 / 8|0 / 8|0 / 8|0 / 8|
|D7|HH|0–10|0 / 180|0 / 188|0 / 180|0 / 184|0 / 184|
|D7|HH|10–20|16 / 36|4 / 28|4 / 36|4 / 32|4 / 32|
|D7|VV|0–10|0 / 192|0 / 192|0 / 188|0 / 192|0 / 188|
|D7|VV|10–20|4 / 24|4 / 24|4 / 28|0 / 20|4 / 28|
|D7|VV|20–30|—|—|—|0 / 4|—|
|K5|HH|0–10|0 / 188|0 / 188|0 / 192|0 / 192|0 / 192|
|K5|HH|10–20|0 / 28|0 / 28|0 / 24|0 / 24|0 / 24|
|K5|VV|0–10|0 / 180|0 / 180|0 / 180|0 / 180|0 / 180|
|K5|VV|10–20|0 / 28|0 / 28|0 / 28|0 / 28|0 / 28|
|K5|VV|20–30|0 / 8|0 / 8|0 / 8|0 / 8|0 / 8|
|O5|HH|0–10|0 / 180|0 / 180|0 / 180|0 / 180|0 / 180|
|O5|HH|10–20|0 / 32|0 / 32|0 / 36|0 / 36|0 / 36|
|O5|HH|20–30|0 / 4|0 / 4|—|—|—|
|O5|VV|0–10|0 / 172|0 / 176|0 / 176|0 / 172|0 / 176|
|O5|VV|10–20|0 / 36|0 / 32|0 / 28|0 / 36|0 / 28|
|O5|VV|20–30|0 / 8|0 / 8|0 / 12|0 / 8|0 / 12|
|S5|HH|0–10|0 / 184|0 / 184|0 / 188|0 / 188|0 / 188|
|S5|HH|10–20|0 / 32|0 / 32|0 / 28|0 / 28|0 / 28|
|S5|VV|0–10|0 / 180|0 / 176|0 / 176|0 / 180|0 / 176|
|S5|VV|10–20|0 / 36|0 / 40|0 / 40|0 / 36|0 / 40|

## Four and ten controls

Four controls are the two grids with ordinary and W1 solutions. Ten controls include every fitting prescription on both grids. [All levels](range.csv.gz) · [By depth](range_counts_depth.csv)

|Case and GHz|Four within 0.5 dB|Four over 3 dB|Max of four, dB|Ten over 3 dB|Max of ten, dB|
|---|---:|---:|---:|---:|---:|
|D5|388|0|1.433|0|1.689|
|D3|428|0|1.586|0|2.515|
|D7|224|24|5.852|28|5.951|
|S5|392|0|1.640|0|1.640|
|O5|388|0|1.677|0|1.677|
|K5|396|0|1.248|0|1.248|

## Paired design comparisons

At 5 GHz an entry with a different sign is opposite the change on ordinary b. The sixteen possible pairings of grid and fit are also enumerated. [Every pair](paired.csv.gz) · [Selection rules](method.md) · [Depth tables](paired_counts_depth.csv) · [By cut](paired_counts_cuts.csv)

|Variant|Selection|Count|a flips|W1 b flips|W1 a flips|16 agree on sign|16 within 3 dB|Worst gap, dB|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|[S](design_S.png)|all|432|4|0|4|260|432|1.622|
|[S](design_S.png)|eligible|56|0|0|0|56|56|0.703|
|[S](design_S.png)|fit_eligible|68|0|0|0|68|68|1.179|
|[S](design_S.png)|four_eligible|56|0|0|0|56|56|0.703|
|[S](design_S.png)|four_stable|52|0|0|0|52|52|0.353|
|[S](design_S.png)|cross|24|0|0|0|24|24|0.353|
|[S](design_S.png)|four_cross|20|0|0|0|20|20|0.353|
|[O](design_O.png)|all|432|0|0|0|272|432|1.637|
|[O](design_O.png)|eligible|52|0|0|0|52|52|0.540|
|[O](design_O.png)|fit_eligible|60|0|0|0|56|60|1.586|
|[O](design_O.png)|four_eligible|52|0|0|0|52|52|0.540|
|[O](design_O.png)|four_stable|48|0|0|0|48|48|0.491|
|[O](design_O.png)|cross|32|0|0|0|32|32|0.491|
|[O](design_O.png)|four_cross|16|0|0|0|16|16|0.246|
|[K](design_K.png)|all|432|24|0|24|248|432|1.784|
|[K](design_K.png)|eligible|92|0|0|0|92|92|0.781|
|[K](design_K.png)|fit_eligible|92|0|0|0|92|92|1.784|
|[K](design_K.png)|four_eligible|88|0|0|0|88|88|0.781|
|[K](design_K.png)|four_stable|72|0|0|0|72|72|0.458|
|[K](design_K.png)|cross|36|0|0|0|36|36|0.540|
|[K](design_K.png)|four_cross|36|0|0|0|36|36|0.540|

## Cost

Measured on a shared host. Peak process memory includes the matrix arrays. Fit-stage time starts when the reciprocal products are ready. It omits their preparation. [Timings and residual checks](timing.csv)

|Case, GHz and grid|Build CPU, s|Solve CPU, s|Total CPU, s|Elapsed, s|Peak MiB|Fit-stage CPU, s|Fit-stage peak gain, MiB|
|---|---:|---:|---:|---:|---:|---:|---:|
|[D5a](D5a.npz)|11.0|24.2|35.2|35.3|1518|0.055|0.0|
|[D3a](D3a.npz)|11.4|23.9|35.3|36.3|1506|0.054|0.0|
|[D7a](D7a.npz)|14.4|27.0|41.4|45.3|1530|0.058|0.0|
|[D5b](D5b.npz)|36.8|59.9|96.7|103.6|3676|0.076|0.0|
|[D3b](D3b.npz)|35.3|57.3|92.6|99.7|3676|0.067|0.0|
|[D7b](D7b.npz)|34.0|60.8|94.7|147.3|3676|0.067|0.0|
|[S5a](S5a.npz)|11.6|27.9|39.5|43.0|1522|0.066|0.0|
|[S5b](S5b.npz)|31.6|62.5|94.1|108.1|3676|0.082|0.0|
|[O5a](O5a.npz)|14.0|29.9|43.9|54.3|1518|0.071|0.0|
|[O5b](O5b.npz)|36.7|61.0|97.7|124.1|3676|0.078|0.0|
|[K5a](K5a.npz)|17.1|27.0|44.1|47.0|1517|0.061|0.0|
|[K5b](K5b.npz)|34.6|62.5|97.1|162.1|3676|0.097|0.0|
