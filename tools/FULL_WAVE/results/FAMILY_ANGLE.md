# All four polarizations on the supplied round-body angles

Revisit the [can, disk and spindle](FAMILY.md) on the complete direction list. Use the original meridian coordinates with the axis along y. The reference is circular. The CAD input has 72 planar sides. Use GHOST at every distinct polar angle, with no interpolation. Rotate the two meridian fields into laboratory VV, HH, VH and HV. The four elevations are 0°, 10°, 20° and 30°, each with azimuths −90° through 90° in 1° steps. At oblique angles the cross channels generally need both meridian fields.

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker with one BLAS thread, shared four-core quota. One process per case. Wall and process CPU seconds cover the solve with geometry and checks, excluding reading the common fixture. MiB is process peak RSS. P is the magnitude of the negative panel count passed to GHOST. Use P40 as the highest-resolution numerical reference in this study. Reference refinement measures sensitivity. It does not establish a rigorous error bound.

At each frequency use one joint peak and split the nonzero samples at −40 dB. When azimuth is 0° or ±90° or elevation is 0°, one of H and V is perpendicular to the meridian and there is no cross coupling on the ideal axisymmetric body. Give absolute leakage at these 380 cross-channel zeros per frequency. Do not assign dB ratios there. Every other weak look counts, including cross channels. Complex gives maximum absolute field error as a percentage of the joint peak. Phase uses the largest absolute wrapped phase difference in band.

## Which field did the fixture script actually generate?

The comment in `bodies.py` mentions 20 panels per wavelength. At the GRIM base revision `round_body._PER_WAVELENGTH` is 12. The fixture uses that module. Compare the supplied VV and HH amplitudes with a fresh direct evaluation at each resolution. The comment is preserved in the unmodified reference file. These columns concern the controls and do not alter the original benchmark.

| Shape | GHz | P | Unique angles | Wall s | CPU s | MiB | Supplied dB | Supplied weak dB | Supplied complex % | All vs highest dB | Weak dB | Complex % |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| can | 0.75 | 12 | 709 | 3.087 | 3.110 | 117.2 | 7.9018e-10 | – | 3.0705e-09 | 0.047605 | 0.047621 | 0.21497 |
| can | 0.75 | 20 | 709 | 3.023 | 3.009 | 140.1 | 0.021055 | – | 0.12135 | 0.023137 | 0.023133 | 0.094081 |
| can | 0.75 | 40 | 709 | 9.969 | 7.171 | 240.9 | 0.036302 | – | 0.21497 | 0 | 0 | 0 |
| can | 1 | 12 | 709 | 4.083 | 3.964 | 125.2 | 4.3127e-09 | – | 4.0875e-09 | 0.22671 | 0.026124 | 0.1054 |
| can | 1 | 20 | 709 | 4.444 | 4.216 | 166.3 | 0.1029 | – | 0.059465 | 0.12381 | 0.014042 | 0.051045 |
| can | 1 | 40 | 709 | 12.974 | 7.864 | 305.7 | 0.22671 | – | 0.1054 | 0 | 0 | 0 |
| can | 1.5 | 12 | 709 | 4.934 | 5.025 | 164.8 | 8.5365e-09 | 7.2035e-09 | 5.4995e-09 | 0.13545 | 0.45713 | 0.14123 |
| can | 1.5 | 20 | 709 | 5.111 | 5.141 | 241.0 | 0.070648 | 0.26444 | 0.083053 | 0.064807 | 0.1927 | 0.059289 |
| can | 1.5 | 40 | 709 | 19.873 | 12.569 | 420.4 | 0.13545 | 0.45713 | 0.14123 | 0 | 0 | 0 |
| can | 2 | 12 | 709 | 4.835 | 4.855 | 199.7 | 1.0829e-08 | 8.0195e-08 | 7.0584e-09 | 0.29632 | 1.5873 | 0.087042 |
| can | 2 | 20 | 709 | 7.980 | 7.745 | 337.7 | 0.18441 | 0.24544 | 0.052367 | 0.11192 | 0.68734 | 0.036141 |
| can | 2 | 40 | 709 | 27.890 | 21.024 | 831.5 | 0.29632 | 0.4605 | 0.087042 | 0 | 0 | 0 |
| can | 3 | 12 | 709 | 8.706 | 8.173 | 282.6 | 1.9432e-08 | 3.0472e-08 | 1.1783e-08 | 0.1542 | 0.67088 | 0.085069 |
| can | 3 | 20 | 709 | 13.697 | 13.088 | 639.1 | 0.086567 | 0.41491 | 0.050992 | 0.067638 | 0.25597 | 0.03457 |
| can | 3 | 40 | 709 | 36.080 | 26.655 | 1034.6 | 0.1542 | 0.67088 | 0.085069 | 0 | 0 | 0 |
| disk | 1 | 12 | 709 | 2.745 | 2.766 | 109.4 | 1.9179e-09 | – | 1.7175e-09 | 0.22734 | 0.016269 | 0.060236 |
| disk | 1 | 20 | 709 | 4.504 | 3.565 | 114.8 | 0.11454 | – | 0.030161 | 0.11279 | 0.0091017 | 0.03009 |
| disk | 1 | 40 | 709 | 9.464 | 6.334 | 142.2 | 0.22734 | – | 0.060236 | 0 | 0 | 0 |
| disk | 1.5 | 12 | 709 | 3.216 | 3.228 | 114.4 | 2.094e-09 | 3.4137e-13 | 2.267e-09 | 0.15369 | 0.078431 | 0.05143 |
| disk | 1.5 | 20 | 709 | 7.756 | 6.040 | 117.7 | 0.082445 | 0.027061 | 0.024756 | 0.072353 | 0.040115 | 0.026921 |
| disk | 1.5 | 40 | 709 | 21.820 | 11.476 | 194.9 | 0.15369 | 0.046954 | 0.05143 | 0 | 0 | 0 |
| disk | 2 | 12 | 709 | 5.272 | 5.228 | 139.9 | 2.9581e-09 | 6.2488e-13 | 2.9342e-09 | 0.097543 | 1.1377 | 0.050252 |
| disk | 2 | 20 | 709 | 14.372 | 8.563 | 145.2 | 0.042758 | 0.013676 | 0.028325 | 0.043882 | 0.52093 | 0.021929 |
| disk | 2 | 40 | 709 | 12.062 | 10.080 | 232.3 | 0.074571 | 0.024904 | 0.050252 | 0 | 0 | 0 |
| disk | 3 | 12 | 709 | 5.342 | 5.400 | 149.0 | 6.4829e-09 | 2.5042e-09 | 4.2093e-09 | 0.094597 | 0.15695 | 0.045777 |
| disk | 3 | 20 | 709 | 14.168 | 12.141 | 192.1 | 0.052038 | 0.090317 | 0.026175 | 0.042559 | 0.072473 | 0.019605 |
| disk | 3 | 40 | 709 | 27.608 | 20.802 | 377.5 | 0.094597 | 0.15131 | 0.045777 | 0 | 0 | 0 |
| disk | 5 | 12 | 709 | 12.039 | 10.801 | 202.3 | 2.7086e-09 | 1.6062e-08 | 1.875e-09 | 0.05891 | 0.35974 | 0.018832 |
| disk | 5 | 20 | 709 | 26.378 | 17.480 | 366.1 | 0.032278 | 0.20493 | 0.0099328 | 0.026632 | 0.15481 | 0.0089202 |
| disk | 5 | 40 | 709 | 67.679 | 45.466 | 1010.2 | 0.05891 | 0.35974 | 0.018832 | 0 | 0 | 0 |
| spindle | 1 | 12 | 709 | 9.677 | 9.885 | 236.2 | 2.7953e-06 | 9.2261e-06 | 1.7717e-06 | 0.17493 | 0.94948 | 0.14943 |
| spindle | 1 | 20 | 709 | 20.445 | 13.579 | 377.1 | 0.12902 | 0.6985 | 0.11171 | 0.045908 | 0.25097 | 0.037937 |
| spindle | 1 | 40 | 709 | 31.488 | 23.748 | 997.0 | 0.17493 | 0.94947 | 0.14942 | 0 | 0 | 0 |
| spindle | 1.5 | 12 | 709 | 12.181 | 11.540 | 317.8 | 1.9218e-06 | 3.9218e-06 | 1.8017e-06 | 0.17119 | 0.55021 | 0.13099 |
| spindle | 1.5 | 20 | 709 | 28.160 | 22.087 | 570.2 | 0.13319 | 0.51315 | 0.10586 | 0.038006 | 0.074532 | 0.025481 |
| spindle | 1.5 | 40 | 709 | 52.242 | 43.535 | 1141.1 | 0.17119 | 0.55021 | 0.13099 | 0 | 0 | 0 |
| spindle | 2 | 12 | 709 | 17.203 | 17.451 | 494.0 | 3.5103e-06 | 9.4024e-06 | 1.9026e-06 | 0.40479 | 1.4469 | 0.10937 |
| spindle | 2 | 20 | 709 | 42.821 | 36.220 | 810.4 | 0.31093 | 0.11124 | 0.083587 | 0.093858 | 0.53968 | 0.025829 |
| spindle | 2 | 40 | 709 | 71.979 | 59.855 | 1327.2 | 0.40478 | 0.1642 | 0.10937 | 0 | 0 | 0 |

## Repeat in tools/FULL_WAVE

Use GRIM at the branch base and the named reference files. Recompute the tables offline from [family_control](family_control.jsonl).

~~~bash
mkdir -p scratch/fixtures
python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.family_angle 12 20 40 >results/family_control.jsonl
python -m checks.family_angle_report
~~~
