# R1 · What can the residual image distinguish?

**On the four-fin calibration body, replacing the complex change due to the attachments recovered far more misses than replacing the bare return, but this result did not carry over to wing VV.**

[Azimuth cuts, four fins](four_cuts.png) · [Two swept wings](wing_cuts.png) · [Every look](looks.csv) · [All depth bands](depth.csv) · [Paired substitutions](allocation.csv)

## Observations

On the full waterline grid, the GHOST option reduced the number of misses in all four rows. The table counts absolute error strictly over 3 dB where a change of current mesh moved the reference level by at most 0.5 dB. There were 2,040 frequency and bearing pairs per row. Levels in dBsm are 10 log₁₀(4π |F|²) with F in meters. Signed errors are test minus reference. Depth is below the maximum reference over azimuth at the same frequency, model and polarization.

| Calibration mesh | Pol | Passed mesh check | PO misses | With GHOST | Net additional passes |
|---|---|---:|---:|---:|---:|
| Four fins | VV | 1,459 | 709 | 591 | 118 |
| Four fins | HH | 1,137 | 604 | 479 | 125 |
| Two wings | VV | 1,170 | 413 | 351 | 62 |
| Two wings | HH | 1,051 | 630 | 528 | 102 |

The curves include the rejected points. The coarse mesh becomes especially unreliable toward 3 GHz. The last movement is an uncertainty indicator, not a bound. Passing it in dB does not certify phase. The complex movement in meters is in the same table. All weak samples are retained. For example, the two wings at 1 GHz, 90°/0° HH gave −19.645 with PO against −10.796 dBsm, a −8.849 dB error at 8.960 dB below peak. The reference moved 0.072 dB.

## Controlled substitution

Write the full result as bare + (full − bare), separately for PO and EFIE. In one experiment replace only the bare term with its EFIE value. In the other replace only the parenthesis. Work in complex amplitude before computing the level. Require the reference mesh check on both bodies. Each entry gives the original misses, the misses after each replacement and the number of paired samples.

| PO | Original | Replace bare | Replace increment | Paired |
|---|---:|---:|---:|---:|
| Four VV | 651 | 536 | 131 | 1,280 |
| Four HH | 462 | 344 | 139 | 850 |
| Wing VV | 387 | 326 | 389 | 1,108 |
| Wing HH | 432 | 348 | 201 | 737 |

For wing VV replacing the increment recovered 155 cases and lost 157. This reversal occurs because the two errors can cancel. For the hybrid the same substitution brought all paired samples within 3 dB. This last test uses the answer itself and cannot serve as a prediction method. The increment contains **every** change in body current as well as scattering by the added surfaces. The two substitutions do not partition the count additively.

![Four-fin projected residual](four_projection.png)

![Wing projected residual](wing_projection.png)

## Reading the images

Each pixel is a coherent sum of the complex residual times exp(−2ik d·x), normalized by the number of samples. The images show the level of this sum. The complex arrays in `*_images.npy` have axes y, x, polarization, column. The x grid runs from −0.25 to 0.25 m and y from −0.4 to 0.4 m, both at 1/300 m. The columns include the reference mesh change and use all samples with identical weights. Sampling the image finely does not increase resolution.

On the four-fin case the largest projected residual remains aft for VV and HH with either estimator. Wing HH changes from a forward peak to an aft peak with GHOST. The last two columns look similar because removing the bare-body error leaves about the same residual as the option. The first column also shows appreciable mesh sensitivity. These are projections of angle-dependent fields. They do not measure local currents.

**No unique eight-way ranking follows.** The waterline kernel has no z dependence. Two point contributions with identical x and y at different heights have identical columns. Even a noiseless inverse cannot separate those columns. A projected root and skin contribution can overlap, a multiple reflection has a path delay rather than a unique surface location, and a shadow changes the current on the same surface. Front, rear, tip and root describe places while skin waves, mutual scattering and shadow describe mechanisms. Assigning every miss to one would require additional controlled interventions. Even the two unambiguous substitutions above can lose previously correct scores.

## Reproduction and costs

Run `bash PO_REVIEW_2/prior.sh R1` from this branch on Linux with project dependencies and g++. To regenerate just the charts and tables, run `python PO_REVIEW_2/R1/analyze.py`.

Codex built the [external Round 1 solver and meshes](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/core) separately from GRIM. This run used its cyclic PEC electric-field integral equation on the same 0.64 m closed faceted bodies. PO and the GHOST option used the actual c7edff98 entry point with default bounces, one worker, meter STL and one sweep of 17 frequencies from 1 through 3 GHz by 0.125 GHz. Azimuths ran from +x toward +y, 0° to 357° by 3°, elevation 0°, VV then HH. Arrays have axes frequency, azimuth, polarization, with an extra leading mesh index for EFIE. The reference is numerical and unmeasured. The separate solver uses the same analytic mesh generator. The code checks the complex values at overlapping Round 1 bearings.

| Body | PO triangles | EFIE triangles | PO s / peak MiB | Hybrid s / peak MiB | EFIE both s / peak MiB |
|---|---:|---:|---:|---:|---:|
| Bare | 480 | 480 → 1,920 | 3.0 / 106 | 129.0 / 343 | 144.7 / 219 |
| Four | 608 | 608 → 2,432 | 15.4 / 122 | 106.2 / 365 | 90.2 / 196 |
| Wing | 624 | 624 → 2,496 | 14.0 / 118 | 106.7 / 362 | 210.8 / 319 |

Single process wall times include setup and native compilation for EFIE. Other jobs shared four cores. These costs describe the runs above. No application code was modified.
