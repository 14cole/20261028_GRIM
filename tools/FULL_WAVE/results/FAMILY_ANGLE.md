# All four polarizations on the supplied round-body angles

Revisit the [can, disk and spindle](FAMILY.md) on the complete direction list. Use the original meridian coordinates with the axis along y. The reference is circular. The CAD input has 72 planar sides. Use GHOST at every distinct polar angle, with no interpolation. Rotate the two meridian fields into laboratory VV, HH, VH and HV. The four elevations are 0°, 10°, 20° and 30°, each with azimuths −90° through 90° in 1° steps. At oblique angles the cross channels generally need both meridian fields.

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker with one BLAS thread, shared four-core quota. One process per case. Wall and process CPU seconds cover the solve with geometry and checks, excluding reading the common fixture. MiB is process peak RSS. P is the magnitude of the negative panel count passed to GHOST. Use P80 as the highest-resolution numerical reference in this study. Reference refinement measures sensitivity. It does not establish a rigorous error bound.

At each frequency use one joint peak and split the nonzero samples at −40 dB. When azimuth is 0° or ±90° or elevation is 0°, one of H and V is perpendicular to the meridian and there is no cross coupling on the ideal axisymmetric body. Give absolute leakage at these 380 cross-channel zeros per frequency. Do not assign dB ratios there. Every other weak look counts, including cross channels. Complex gives maximum absolute field error as a percentage of the joint peak. Phase uses the largest absolute wrapped phase difference in band.

## Which field did the fixture script actually generate?

The comment in `bodies.py` mentions 20 panels per wavelength. At the GRIM base revision `round_body._PER_WAVELENGTH` is 12. The fixture uses that module. Compare the supplied VV and HH amplitudes with a fresh direct evaluation at each resolution. The comment is preserved in the unmodified reference file. These columns concern the controls and do not alter the original benchmark.

| Shape | GHz | P | Unique angles | Wall s | CPU s | MiB | Supplied dB | Supplied weak dB | Supplied complex % | All vs highest dB | Weak dB | Complex % |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| can | 0.75 | 12 | 709 | 3.087 | 3.110 | 117.2 | 7.9018e-10 | – | 3.0705e-09 | 0.050539 | 0.050556 | 0.22769 |
| can | 0.75 | 20 | 709 | 3.023 | 3.009 | 140.1 | 0.021055 | – | 0.12135 | 0.026071 | 0.026067 | 0.10679 |
| can | 0.75 | 40 | 709 | 9.969 | 7.171 | 240.9 | 0.036302 | – | 0.21497 | 0.0029345 | 0.0029345 | 0.012715 |
| can | 0.75 | 80 | 709 | 19.687 | 11.757 | 481.2 | 0.038386 | – | 0.22769 | 0 | 0 | 0 |
| can | 1 | 12 | 709 | 4.083 | 3.964 | 125.2 | 4.3127e-09 | – | 4.0875e-09 | 0.24139 | 0.027651 | 0.11201 |
| can | 1 | 20 | 709 | 4.444 | 4.216 | 166.3 | 0.1029 | – | 0.059465 | 0.13849 | 0.015569 | 0.057643 |
| can | 1 | 40 | 709 | 12.974 | 7.864 | 305.7 | 0.22671 | – | 0.1054 | 0.01468 | 0.0015268 | 0.0066103 |
| can | 1 | 80 | 709 | 30.684 | 18.595 | 771.8 | 0.24139 | – | 0.11201 | 0 | 0 | 0 |
| can | 1.5 | 12 | 709 | 4.934 | 5.025 | 164.8 | 8.5365e-09 | 7.2035e-09 | 5.4995e-09 | 0.14403 | 0.48311 | 0.14912 |
| can | 1.5 | 20 | 709 | 5.111 | 5.141 | 241.0 | 0.070648 | 0.26444 | 0.083053 | 0.073384 | 0.21867 | 0.067208 |
| can | 1.5 | 40 | 709 | 19.873 | 12.569 | 420.4 | 0.13545 | 0.45713 | 0.14123 | 0.0085773 | 0.025978 | 0.0079276 |
| can | 1.5 | 80 | 709 | 45.874 | 28.773 | 1148.7 | 0.14403 | 0.48311 | 0.14912 | 0 | 0 | 0 |
| can | 2 | 12 | 709 | 4.835 | 4.855 | 199.7 | 1.0829e-08 | 8.0195e-08 | 7.0584e-09 | 0.31181 | 1.6725 | 0.09172 |
| can | 2 | 20 | 709 | 7.980 | 7.745 | 337.7 | 0.18441 | 0.24544 | 0.052367 | 0.12741 | 0.77258 | 0.040904 |
| can | 2 | 40 | 709 | 27.890 | 21.024 | 831.5 | 0.29632 | 0.4605 | 0.087042 | 0.01549 | 0.085239 | 0.0047677 |
| can | 2 | 80 | 709 | 70.029 | 52.472 | 1186.9 | 0.31181 | 0.48887 | 0.09172 | 0 | 0 | 0 |
| can | 3 | 12 | 709 | 8.706 | 8.173 | 282.6 | 1.9432e-08 | 3.0472e-08 | 1.1783e-08 | 0.16299 | 0.70644 | 0.089638 |
| can | 3 | 20 | 709 | 13.697 | 13.088 | 639.1 | 0.086567 | 0.41491 | 0.050992 | 0.07642 | 0.29153 | 0.039154 |
| can | 3 | 40 | 709 | 36.080 | 26.655 | 1034.6 | 0.1542 | 0.67088 | 0.085069 | 0.008782 | 0.035562 | 0.0045872 |
| can | 3 | 80 | 709 | 117.949 | 87.511 | 1616.2 | 0.16299 | 0.70644 | 0.089638 | 0 | 0 | 0 |
| disk | 1 | 12 | 709 | 2.745 | 2.766 | 109.4 | 1.9179e-09 | – | 1.7175e-09 | 0.24286 | 0.017789 | 0.06425 |
| disk | 1 | 20 | 709 | 4.504 | 3.565 | 114.8 | 0.11454 | – | 0.030161 | 0.12831 | 0.010622 | 0.03411 |
| disk | 1 | 40 | 709 | 9.464 | 6.334 | 142.2 | 0.22734 | – | 0.060236 | 0.015521 | 0.0015205 | 0.0044186 |
| disk | 1 | 80 | 709 | 29.114 | 18.804 | 222.0 | 0.24286 | – | 0.06425 | 0 | 0 | 0 |
| disk | 1.5 | 12 | 709 | 3.216 | 3.228 | 114.4 | 2.094e-09 | 3.4137e-13 | 2.267e-09 | 0.16274 | 0.083228 | 0.054831 |
| disk | 1.5 | 20 | 709 | 7.756 | 6.040 | 117.7 | 0.082445 | 0.027061 | 0.024756 | 0.082438 | 0.044913 | 0.030327 |
| disk | 1.5 | 40 | 709 | 21.820 | 11.476 | 194.9 | 0.15369 | 0.046954 | 0.05143 | 0.010085 | 0.0047977 | 0.0034086 |
| disk | 1.5 | 80 | 709 | 50.693 | 26.294 | 413.4 | 0.16274 | 0.048487 | 0.054831 | 0 | 0 | 0 |
| disk | 2 | 12 | 709 | 5.272 | 5.228 | 139.9 | 2.9581e-09 | 6.2488e-13 | 2.9342e-09 | 0.10309 | 1.208 | 0.053203 |
| disk | 2 | 20 | 709 | 14.372 | 8.563 | 145.2 | 0.042758 | 0.013676 | 0.028325 | 0.049426 | 0.59118 | 0.024878 |
| disk | 2 | 40 | 709 | 12.062 | 10.080 | 232.3 | 0.074571 | 0.024904 | 0.050252 | 0.0055448 | 0.070249 | 0.0029503 |
| disk | 2 | 80 | 709 | 57.946 | 28.439 | 631.0 | 0.078923 | 0.026331 | 0.053203 | 0 | 0 | 0 |
| disk | 3 | 12 | 709 | 5.342 | 5.400 | 149.0 | 6.4829e-09 | 2.5042e-09 | 4.2093e-09 | 0.10045 | 0.1666 | 0.048483 |
| disk | 3 | 20 | 709 | 14.168 | 12.141 | 192.1 | 0.052038 | 0.090317 | 0.026175 | 0.048411 | 0.082125 | 0.022311 |
| disk | 3 | 40 | 709 | 27.608 | 20.802 | 377.5 | 0.094597 | 0.15131 | 0.045777 | 0.0058516 | 0.0096515 | 0.0027057 |
| disk | 3 | 80 | 709 | 94.939 | 46.012 | 1002.5 | 0.10045 | 0.16 | 0.048483 | 0 | 0 | 0 |
| disk | 5 | 12 | 709 | 12.039 | 10.801 | 202.3 | 2.7086e-09 | 1.6062e-08 | 1.875e-09 | 0.062407 | 0.38094 | 0.019943 |
| disk | 5 | 20 | 709 | 26.378 | 17.480 | 366.1 | 0.032278 | 0.20493 | 0.0099328 | 0.030128 | 0.17601 | 0.01003 |
| disk | 5 | 40 | 709 | 67.679 | 45.466 | 1010.2 | 0.05891 | 0.35974 | 0.018832 | 0.0034961 | 0.0212 | 0.0011114 |
| disk | 5 | 80 | 709 | 103.233 | 94.042 | 1484.7 | 0.062407 | 0.38094 | 0.019943 | 0 | 0 | 0 |
| spindle | 1 | 12 | 709 | 9.677 | 9.885 | 236.2 | 2.7953e-06 | 9.2261e-06 | 1.7717e-06 | 0.18827 | 1.023 | 0.15778 |
| spindle | 1 | 20 | 709 | 20.445 | 13.579 | 377.1 | 0.12902 | 0.6985 | 0.11171 | 0.059249 | 0.32446 | 0.046869 |
| spindle | 1 | 40 | 709 | 31.488 | 23.748 | 997.0 | 0.17493 | 0.94947 | 0.14942 | 0.013342 | 0.073492 | 0.01166 |
| spindle | 1 | 80 | 709 | 44.734 | 53.158 | 1284.6 | 0.18827 | 1.023 | 0.15778 | 0 | 0 | 0 |
| spindle | 1.5 | 12 | 709 | 12.181 | 11.540 | 317.8 | 1.9218e-06 | 3.9218e-06 | 1.8017e-06 | 0.18115 | 0.52335 | 0.13542 |
| spindle | 1.5 | 20 | 709 | 28.160 | 22.087 | 570.2 | 0.13319 | 0.51315 | 0.10586 | 0.047966 | 0.10958 | 0.030205 |
| spindle | 1.5 | 40 | 709 | 52.242 | 43.535 | 1141.1 | 0.17119 | 0.55021 | 0.13099 | 0.016139 | 0.035867 | 0.007128 |
| spindle | 1.5 | 80 | 709 | 323.215 | 149.424 | 1750.6 | 0.18115 | 0.52336 | 0.13542 | 0 | 0 | 0 |
| spindle | 2 | 12 | 709 | 17.203 | 17.451 | 494.0 | 3.5103e-06 | 9.4024e-06 | 1.9026e-06 | 0.42385 | 1.6799 | 0.1152 |
| spindle | 2 | 20 | 709 | 42.821 | 36.220 | 810.4 | 0.31093 | 0.11124 | 0.083587 | 0.11292 | 0.77268 | 0.031747 |
| spindle | 2 | 40 | 709 | 71.979 | 59.855 | 1327.2 | 0.40478 | 0.1642 | 0.10937 | 0.019064 | 0.233 | 0.0059705 |
| spindle | 2 | 80 | 709 | 562.864 | 228.842 | 2420.3 | 0.42385 | 0.19164 | 0.11519 | 0 | 0 | 0 |

## Current solver with and without a circular assumption

Standard and fine retain the input polygon. Circular and circular-fine permit additional vertices on the circle with standard and fine settings. The meridian remains piecewise linear. Resample only for an intended round part. Each group of columns uses the same highest reference resolution. VV and HH are generally stronger than the cross channels. X denotes in-band VH and HV. Quiet counts in-band misses over 3 dB on a run with no alerts. Counts in this table exclude refusals. Check the [individual exceptions over 1 dB](family_angle_misses.csv).

| Grid | Runs | Main | ≤1 dB | >3 | Quiet | Worst dB | X | X >3 | X dB | Weak | Weak >3 | Weak dB | Zeros | Leak m | Phase ° | Complex % |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| standard | 13 | 27,563 | 99.9311% | 0 | 0 | 2.3378 | 8,946 | 0 | 0.86949 | 5,145 | 40 | 34.742 | 4,940 | 0.00014152 | 28.12 | 1.0959 |
| circular | 13 | 27,563 | 99.9528% | 0 | 0 | 2.3156 | 8,946 | 0 | 0.8951 | 5,145 | 25 | 14.054 | 4,940 | 6.1197e-05 | 28.16 | 1.1005 |
| fine | 13 | 27,563 | 100.0000% | 0 | 0 | 0.89772 | 8,946 | 0 | 0.45725 | 5,145 | 15 | 7.9494 | 4,940 | 5.8249e-05 | 9.619 | 0.86268 |
| circular-fine | 13 | 27,563 | 100.0000% | 0 | 0 | 0.88819 | 8,946 | 0 | 0.30716 | 5,145 | 9 | 4.3206 | 4,940 | 2.3352e-05 | 10.1 | 0.35874 |

### Individual cases

Locations are azimuth, elevation and channel. The weak count omits the separately listed cross nulls. The field error includes them.

| Body, GHz, grid | DOF | Wall s | CPU s | MiB | Alerts | Main | ≤1 dB | >3 | Worst dB | At | Weak | Weak >3 | Weak dB | Phase ° | Complex % |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|
| can 0.75 standard | 9,504 | 3.909 | 2.803 | 209.1 | 0 | 2456 | 100.000% | 0 | 0.079895 | 88° 10° HV | 60 | 0 | 0.08568 | 0.6984 | 0.37935 |
| can 0.75 circular | 19,008 | 7.031 | 5.821 | 292.6 | 0 | 2456 | 100.000% | 0 | 0.060982 | 75° 30° HV | 60 | 0 | 0.060394 | 0.6314 | 0.18829 |
| can 0.75 fine | 13,392 | 9.665 | 5.513 | 267.0 | 0 | 2456 | 100.000% | 0 | 0.051237 | 88° 10° HV | 60 | 0 | 0.057661 | 0.3905 | 0.32476 |
| can 0.75 circular-fine | 26,784 | 10.734 | 10.561 | 359.8 | 0 | 2456 | 100.000% | 0 | 0.03353 | 88° 10° HV | 60 | 0 | 0.036762 | 0.323 | 0.11955 |
| can 1 standard | 9,504 | 4.063 | 2.235 | 218.6 | 0 | 2372 | 99.831% | 0 | 1.1045 | 44° 30° VV | 144 | 0 | 0.17 | 8.032 | 0.23505 |
| can 1 circular | 19,008 | 6.445 | 5.025 | 292.0 | 0 | 2372 | 100.000% | 0 | 0.74509 | 44° 30° VV | 144 | 0 | 0.077303 | 5.212 | 0.18713 |
| can 1 fine | 13,392 | 10.441 | 7.549 | 280.4 | 0 | 2372 | 100.000% | 0 | 0.76928 | 44° 30° VV | 144 | 0 | 0.098803 | 5.802 | 0.2139 |
| can 1 circular-fine | 26,784 | 16.687 | 16.010 | 366.6 | 0 | 2372 | 100.000% | 0 | 0.45055 | 44° 30° VV | 144 | 0 | 0.040607 | 3.252 | 0.097822 |
| can 1.5 standard | 9,504 | 4.027 | 3.255 | 238.0 | 1 | 2234 | 100.000% | 0 | 0.56369 | 53° 20° HH | 282 | 2 | 3.2081 | 3.356 | 0.48059 |
| can 1.5 circular | 19,008 | 6.297 | 5.281 | 293.8 | 0 | 2234 | 100.000% | 0 | 0.50374 | 53° 20° HH | 282 | 0 | 2.4717 | 2.409 | 0.35585 |
| can 1.5 fine | 13,392 | 8.322 | 7.255 | 283.9 | 0 | 2234 | 100.000% | 0 | 0.39748 | 38° 20° HH | 282 | 0 | 2.2076 | 2.306 | 0.45074 |
| can 1.5 circular-fine | 40,176 | 20.807 | 17.533 | 435.6 | 0 | 2234 | 100.000% | 0 | 0.24657 | 53° 20° HH | 282 | 0 | 1.3071 | 1.152 | 0.1785 |
| can 2 standard | 9,504 | 5.490 | 3.280 | 270.5 | 1 | 2150 | 99.907% | 0 | 1.2278 | 75° 20° VV | 366 | 8 | 34.742 | 10.48 | 0.61066 |
| can 2 circular | 19,008 | 8.813 | 6.159 | 292.9 | 1 | 2150 | 99.907% | 0 | 1.0831 | 75° 20° VV | 366 | 4 | 11.595 | 9.687 | 0.37109 |
| can 2 fine | 13,392 | 10.720 | 7.465 | 285.1 | 1 | 2150 | 100.000% | 0 | 0.69169 | 75° 20° VV | 366 | 4 | 7.9494 | 5.102 | 0.5607 |
| can 2 circular-fine | 40,176 | 15.148 | 15.201 | 438.0 | 0 | 2150 | 100.000% | 0 | 0.53819 | 75° 20° VV | 366 | 4 | 4.3206 | 4.469 | 0.17356 |
| can 3 standard | 12,312 | 9.706 | 4.448 | 277.0 | 1 | 2034 | 99.902% | 0 | 1.0172 | 46° 30° HH | 482 | 4 | 4.1826 | 9.354 | 0.88339 |
| can 3 circular | 36,936 | 24.508 | 17.307 | 412.6 | 1 | 2034 | 100.000% | 0 | 0.6286 | 44° 30° VV | 482 | 0 | 1.3749 | 6.244 | 0.46538 |
| can 3 fine | 38,016 | 61.736 | 39.550 | 823.5 | 0 | 2034 | 100.000% | 0 | 0.69992 | -46° 30° HH | 482 | 2 | 3.3848 | 5.81 | 0.86268 |
| can 3 circular-fine | 76,032 | 65.778 | 39.773 | 706.9 | 0 | 2034 | 100.000% | 0 | 0.27873 | 44° 30° VV | 482 | 0 | 0.63331 | 2.9 | 0.20358 |
| disk 1 standard | 13,824 | 6.100 | 4.691 | 259.5 | 0 | 2424 | 100.000% | 0 | 0.37545 | -60° 30° HH | 92 | 0 | 0.051767 | 3.033 | 0.18186 |
| disk 1 circular | 13,824 | 3.332 | 3.291 | 248.5 | 0 | 2424 | 100.000% | 0 | 0.17481 | -59° 30° HH | 92 | 0 | 0.052631 | 1.744 | 0.11899 |
| disk 1 fine | 19,008 | 28.869 | 20.045 | 334.4 | 0 | 2424 | 100.000% | 0 | 0.34357 | -60° 30° HH | 92 | 0 | 0.035887 | 2.537 | 0.14204 |
| disk 1 circular-fine | 28,512 | 40.810 | 17.608 | 342.7 | 0 | 2424 | 100.000% | 0 | 0.092071 | -59° 30° HH | 92 | 0 | 0.021155 | 0.964 | 0.067547 |
| disk 1.5 standard | 13,824 | 7.244 | 5.632 | 274.5 | 0 | 2342 | 100.000% | 0 | 0.46004 | -28° 0° HH | 174 | 0 | 0.2612 | 4.593 | 0.24752 |
| disk 1.5 circular | 13,824 | 8.321 | 4.282 | 277.4 | 0 | 2342 | 100.000% | 0 | 0.27041 | -28° 0° HH | 174 | 0 | 0.20589 | 2.662 | 0.1537 |
| disk 1.5 fine | 19,008 | 19.602 | 14.305 | 336.3 | 0 | 2342 | 100.000% | 0 | 0.3638 | -28° 0° HH | 174 | 0 | 0.18815 | 3.672 | 0.1954 |
| disk 1.5 circular-fine | 28,512 | 38.516 | 17.092 | 342.3 | 0 | 2342 | 100.000% | 0 | 0.1369 | -28° 0° HH | 174 | 0 | 0.10944 | 1.353 | 0.08273 |
| disk 2 standard | 13,824 | 4.938 | 4.090 | 284.3 | 0 | 2046 | 100.000% | 0 | 0.19899 | -38° 30° HV | 470 | 0 | 2.2259 | 2.353 | 0.20708 |
| disk 2 circular | 20,736 | 12.206 | 8.094 | 307.2 | 0 | 2046 | 100.000% | 0 | 0.20701 | -65° 30° VH | 470 | 0 | 2.1973 | 2.035 | 0.13514 |
| disk 2 fine | 19,008 | 26.850 | 12.516 | 333.2 | 0 | 2046 | 100.000% | 0 | 0.17416 | -38° 30° HV | 470 | 0 | 1.1563 | 1.532 | 0.16265 |
| disk 2 circular-fine | 38,016 | 76.210 | 21.167 | 382.5 | 0 | 2046 | 100.000% | 0 | 0.09736 | 65° 30° HV | 470 | 0 | 1.1542 | 1.082 | 0.071939 |
| disk 3 standard | 13,824 | 8.246 | 5.694 | 290.1 | 0 | 1872 | 100.000% | 0 | 0.90135 | -78° 10° HH | 644 | 0 | 1.5248 | 4.367 | 0.31565 |
| disk 3 circular | 20,736 | 9.627 | 6.389 | 309.4 | 0 | 1872 | 100.000% | 0 | 0.47596 | -78° 10° HH | 644 | 0 | 1.0796 | 3.229 | 0.23292 |
| disk 3 fine | 19,008 | 25.678 | 12.692 | 334.4 | 0 | 1872 | 100.000% | 0 | 0.68958 | -78° 10° HH | 644 | 0 | 0.91214 | 3.682 | 0.21413 |
| disk 3 circular-fine | 38,016 | 60.432 | 25.316 | 384.8 | 0 | 1872 | 100.000% | 0 | 0.25778 | -78° 10° HH | 644 | 0 | 0.49446 | 1.587 | 0.12354 |
| disk 5 standard | 15,984 | 10.279 | 5.779 | 307.9 | 0 | 1610 | 100.000% | 0 | 0.57194 | -74° 20° VV | 906 | 8 | 5.9842 | 4.068 | 0.29693 |
| disk 5 circular | 31,968 | 22.512 | 12.458 | 354.5 | 0 | 1610 | 100.000% | 0 | 0.40621 | -63° 20° VV | 906 | 4 | 3.1186 | 2.905 | 0.19033 |
| disk 5 fine | 25,056 | 50.301 | 22.465 | 545.2 | 0 | 1610 | 100.000% | 0 | 0.36642 | 74° 20° VV | 906 | 2 | 3.2303 | 2.47 | 0.20116 |
| disk 5 circular-fine | 62,640 | 203.410 | 50.254 | 525.8 | 0 | 1610 | 100.000% | 0 | 0.18372 | -77° 20° HH | 906 | 0 | 1.2416 | 1.336 | 0.090259 |
| spindle 1 standard | 16,416 | 7.949 | 7.550 | 341.6 | 0 | 2206 | 100.000% | 0 | 0.71692 | -74° 20° VV | 310 | 2 | 4.3824 | 5.555 | 0.60402 |
| spindle 1 circular | 32,832 | 30.269 | 18.115 | 431.9 | 0 | 2206 | 100.000% | 0 | 0.72147 | -74° 20° VV | 310 | 2 | 4.3842 | 5.529 | 0.58108 |
| spindle 1 fine | 22,680 | 44.544 | 21.316 | 436.7 | 0 | 2206 | 100.000% | 0 | 0.41343 | -74° 20° VV | 310 | 0 | 2.5881 | 3.226 | 0.3759 |
| spindle 1 circular-fine | 45,360 | 65.057 | 31.869 | 575.5 | 0 | 2206 | 100.000% | 0 | 0.42214 | -74° 20° VV | 310 | 0 | 2.406 | 3.264 | 0.35874 |
| spindle 1.5 standard | 16,416 | 10.600 | 8.196 | 358.5 | 0 | 2002 | 99.750% | 0 | 2.3378 | -84° 30° VV | 514 | 2 | 7.5802 | 7.176 | 0.67418 |
| spindle 1.5 circular | 32,832 | 35.506 | 17.700 | 437.1 | 0 | 2002 | 99.750% | 0 | 2.3156 | -84° 30° VV | 514 | 2 | 7.4955 | 7.139 | 0.69358 |
| spindle 1.5 fine | 25,056 | 24.690 | 18.435 | 480.8 | 0 | 2002 | 100.000% | 0 | 0.89772 | -84° 30° VV | 514 | 1 | 3.2789 | 2.985 | 0.40808 |
| spindle 1.5 circular-fine | 75,168 | 206.689 | 59.266 | 814.8 | 0 | 2002 | 100.000% | 0 | 0.88819 | -84° 30° VV | 514 | 1 | 3.2276 | 2.944 | 0.2879 |
| spindle 2 standard | 20,520 | 13.020 | 10.587 | 413.8 | 0 | 1815 | 99.669% | 0 | 2.0663 | -75° 0° HH | 701 | 14 | 14.406 | 28.12 | 1.0959 |
| spindle 2 circular | 41,040 | 31.573 | 21.715 | 533.1 | 0 | 1815 | 99.669% | 0 | 2.1324 | -75° 0° HH | 701 | 13 | 14.054 | 28.16 | 1.1005 |
| spindle 2 fine | 31,968 | 24.362 | 24.077 | 638.1 | 0 | 1815 | 100.000% | 0 | 0.64752 | -61° 0° HH | 701 | 6 | 4.5964 | 9.619 | 0.51363 |
| spindle 2 circular-fine | 95,904 | 175.290 | 86.121 | 1152.2 | 0 | 1815 | 100.000% | 0 | 0.63779 | -61° 0° HH | 701 | 4 | 3.7207 | 10.1 | 0.3479 |

### Cross-polarized samples

| Body, GHz, grid | X | X >3 | Worst X dB | Zeros | Leak m | Leak / peak |
|:---|---:|---:|---:|---:|---:|---:|
| can 0.75 standard | 1008 | 0 | 0.079895 | 380 | 6.7519e-06 | 4.0056e-05 |
| can 0.75 circular | 1008 | 0 | 0.060982 | 380 | 3.3457e-06 | 1.9848e-05 |
| can 0.75 fine | 1008 | 0 | 0.051237 | 380 | 3.6123e-06 | 2.143e-05 |
| can 0.75 circular-fine | 1008 | 0 | 0.03353 | 380 | 1.7977e-06 | 1.0665e-05 |
| can 1 standard | 924 | 0 | 0.19845 | 380 | 1.1622e-05 | 4.8793e-05 |
| can 1 circular | 924 | 0 | 0.13148 | 380 | 5.7863e-06 | 2.4294e-05 |
| can 1 fine | 924 | 0 | 0.13446 | 380 | 6.2117e-06 | 2.6079e-05 |
| can 1 circular-fine | 924 | 0 | 0.07824 | 380 | 3.0972e-06 | 1.3003e-05 |
| can 1.5 standard | 792 | 0 | 0.41795 | 380 | 3.9606e-05 | 0.00015184 |
| can 1.5 circular | 792 | 0 | 0.24665 | 380 | 1.9773e-05 | 7.5804e-05 |
| can 1.5 fine | 792 | 0 | 0.30163 | 380 | 2.1988e-05 | 8.4298e-05 |
| can 1.5 circular-fine | 792 | 0 | 0.12762 | 380 | 7.3112e-06 | 2.803e-05 |
| can 2 standard | 708 | 0 | 0.80089 | 380 | 6.5947e-05 | 0.0002205 |
| can 2 circular | 708 | 0 | 0.58601 | 380 | 3.2943e-05 | 0.00011015 |
| can 2 fine | 708 | 0 | 0.45725 | 380 | 3.6734e-05 | 0.00012283 |
| can 2 circular-fine | 708 | 0 | 0.26889 | 380 | 1.2209e-05 | 4.0822e-05 |
| can 3 standard | 596 | 0 | 0.65416 | 380 | 0.00014152 | 0.00040215 |
| can 3 circular | 596 | 0 | 0.49373 | 380 | 4.6973e-05 | 0.00013348 |
| can 3 fine | 596 | 0 | 0.36222 | 380 | 3.2134e-05 | 9.1312e-05 |
| can 3 circular-fine | 596 | 0 | 0.21152 | 380 | 1.6083e-05 | 4.5699e-05 |
| disk 1 standard | 976 | 0 | 0.028859 | 380 | 3.6125e-06 | 1.9931e-05 |
| disk 1 circular | 976 | 0 | 0.014439 | 380 | 3.6185e-06 | 1.9964e-05 |
| disk 1 fine | 976 | 0 | 0.028791 | 380 | 2.3085e-06 | 1.2737e-05 |
| disk 1 circular-fine | 976 | 0 | 0.0077813 | 380 | 1.5421e-06 | 8.5079e-06 |
| disk 1.5 standard | 896 | 0 | 0.24453 | 380 | 8.2218e-06 | 3.6529e-05 |
| disk 1.5 circular | 896 | 0 | 0.1866 | 380 | 8.2459e-06 | 3.6636e-05 |
| disk 1.5 fine | 896 | 0 | 0.18208 | 380 | 4.9109e-06 | 2.1819e-05 |
| disk 1.5 circular-fine | 896 | 0 | 0.099351 | 380 | 3.2789e-06 | 1.4568e-05 |
| disk 2 standard | 600 | 0 | 0.19899 | 380 | 1.8263e-05 | 6.3954e-05 |
| disk 2 circular | 600 | 0 | 0.20701 | 380 | 1.2211e-05 | 4.276e-05 |
| disk 2 fine | 600 | 0 | 0.17416 | 380 | 1.026e-05 | 3.5929e-05 |
| disk 2 circular-fine | 600 | 0 | 0.09736 | 380 | 5.1418e-06 | 1.8005e-05 |
| disk 3 standard | 428 | 0 | 0.41303 | 380 | 5.9965e-05 | 0.00014699 |
| disk 3 circular | 428 | 0 | 0.3342 | 380 | 4.0037e-05 | 9.8138e-05 |
| disk 3 fine | 428 | 0 | 0.25117 | 380 | 3.1692e-05 | 7.7684e-05 |
| disk 3 circular-fine | 428 | 0 | 0.17406 | 380 | 1.5869e-05 | 3.8898e-05 |
| disk 5 standard | 228 | 0 | 0.40811 | 380 | 0.00012211 | 0.00016832 |
| disk 5 circular | 228 | 0 | 0.21646 | 380 | 6.1197e-05 | 8.4354e-05 |
| disk 5 fine | 228 | 0 | 0.28566 | 380 | 5.8249e-05 | 8.029e-05 |
| disk 5 circular-fine | 228 | 0 | 0.10643 | 380 | 2.3352e-05 | 3.2188e-05 |
| spindle 1 standard | 776 | 0 | 0.20987 | 380 | 3.6973e-06 | 7.2249e-06 |
| spindle 1 circular | 776 | 0 | 0.20759 | 380 | 1.7923e-06 | 3.5024e-06 |
| spindle 1 fine | 776 | 0 | 0.12772 | 380 | 2.6152e-06 | 5.1104e-06 |
| spindle 1 circular-fine | 776 | 0 | 0.12716 | 380 | 1.2805e-06 | 2.5022e-06 |
| spindle 1.5 standard | 588 | 0 | 0.64929 | 380 | 2.4548e-05 | 4.5024e-05 |
| spindle 1.5 circular | 588 | 0 | 0.61755 | 380 | 1.2168e-05 | 2.2318e-05 |
| spindle 1.5 fine | 588 | 0 | 0.28489 | 380 | 7.0569e-06 | 1.2943e-05 |
| spindle 1.5 circular-fine | 588 | 0 | 0.26281 | 380 | 2.3195e-06 | 4.2543e-06 |
| spindle 2 standard | 426 | 0 | 0.86949 | 380 | 4.0153e-05 | 6.7871e-05 |
| spindle 2 circular | 426 | 0 | 0.8951 | 380 | 2.0072e-05 | 3.3929e-05 |
| spindle 2 fine | 426 | 0 | 0.29863 | 380 | 1.6195e-05 | 2.7375e-05 |
| spindle 2 circular-fine | 426 | 0 | 0.30716 | 380 | 5.3802e-06 | 9.0944e-06 |

### Alerts and refusals

* can 1.5 standard. Cross-polar leakage above −80 dB of peak at 25 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* can 2 standard. Cross-polar leakage above −80 dB of peak at 53 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* can 2 circular. Cross-polar leakage above −80 dB of peak at 14 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* can 2 fine. Cross-polar leakage above −80 dB of peak at 14 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* can 3 standard. Cross-polar leakage above −80 dB of peak at 126 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* can 3 circular. Cross-polar leakage above −80 dB of peak at 16 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry

## Repeat in tools/FULL_WAVE

Use GRIM at the branch base and the named reference files. Recompute the tables offline from [family_control](family_control.jsonl), [family_high](family_high.jsonl), [family_grids](family_grids.jsonl).

~~~bash
mkdir -p scratch/fixtures
python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.family_angle 12 20 40 >results/family_control.jsonl
nice -n 19 python -m checks.family_angle 80 >results/family_high.jsonl
nice -n 19 python -m checks.family_angle standard circular fine circular-fine >results/family_grids.jsonl
python -m checks.family_angle_report --high --public
~~~
