# Automatic PEC groove refinement

Use the rule frozen at `2dc346e`. In the [pilot](GROOVE.md) the original discretization missed the return near a quarter-wave depth. Repeat the original widths with the public solver. Then compare three [reserved profiles](../checks/slot_hold.py) whose scores did not enter the choice of rule. The radial slot opens out the side, the twin slots have different depths, and the stepped mouth has unequal wall heights. All inputs originate as 64-sided solids. Standard retains that polygon. Smooth and fine permit circular resampling. Plain uses standard resolution without automatic groove grading. Fine changes meridian and angular resolution together.

Linux x64 on AMD EPYC 9V74 80-Core Processor, one low-priority worker with one BLAS thread sharing a four-core quota. Wall and process CPU seconds cover one call. RSS in MiB is the process high-water mark including prior rows in the command. Independent GHOST meridians use circles. P denotes the absolute value of the requested negative segment count. Compare VV and HH at azimuth 0° and elevations +90° to −90° in 3° steps against the highest P available for each profile and frequency. Split at −40 dB from their joint peak. Report the worst in-band position, weaker errors separately and the maximum absolute complex error as a percentage of the same peak. Cross is the largest VH or HV relative to the peak. These channels should vanish by symmetry. A dash means no sample or no measurement.

## Independent meridian convergence

Inspect [controls](slot_hold_control.jsonl) and [additional resolutions](slot_hold_tight.jsonl). A zero in the highest P row denotes a self-comparison. Residual changes in the other rows measure sensitivity of the reference. For the pilot see [the earlier convergence study](GROOVE.md).

| Profile | GHz | P | Highest | Wall s | CPU s | MiB | Worst dB | Weak dB | Location | Complex % |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|
| radial | 0.86 | 54 | 216 | 12.288 | 10.817 | 233.9 | 0.0621125 | – | 0° VV | 0.06225 |
| radial | 0.86 | 108 | 216 | 21.986 | 13.953 | 671.8 | 0.0123825 | – | 0° VV | 0.013356 |
| radial | 0.86 | 216 | 216 | 20.831 | 23.459 | 1006.2 | 0 | – | – | 0 |
| radial | 1.36 | 54 | 216 | 16.919 | 12.260 | 421.4 | 0.0564754 | – | 0° VV | 0.084008 |
| radial | 1.36 | 108 | 216 | 83.269 | 24.111 | 905.3 | 0.0120099 | – | 9° VV | 0.021174 |
| radial | 1.36 | 216 | 216 | 34.446 | 42.650 | 1224.2 | 0 | – | – | 0 |
| radial | 1.59 | 54 | 216 | 29.684 | 15.103 | 559.6 | 0.0852112 | – | 39° HH | 0.094128 |
| radial | 1.59 | 108 | 216 | 33.245 | 24.428 | 1172.5 | 0.0312274 | – | -39° HH | 0.0321 |
| radial | 1.59 | 216 | 216 | 41.859 | 50.783 | 1419.6 | 0 | – | – | 0 |
| stepped | 0.94 | 54 | 288 | 8.355 | 8.258 | 664.2 | 0.00187304 | – | 90° VV | 0.02272 |
| stepped | 0.94 | 108 | 288 | 12.167 | 10.693 | 1189.1 | 0.000582756 | – | 90° VV | 0.00808 |
| stepped | 0.94 | 216 | 288 | 17.215 | 19.598 | 1475.7 | 4.14668e-05 | – | 90° HH | 0.00056771 |
| stepped | 0.94 | 288 | 288 | 42.916 | 29.957 | 1775.9 | 0 | – | – | 0 |
| stepped | 1.16 | 54 | 288 | 24.516 | 14.888 | 671.8 | 0.406456 | – | -24° VV | 2.348 |
| stepped | 1.16 | 108 | 288 | 15.716 | 11.578 | 1189.1 | 0.0782845 | – | -24° VV | 0.44718 |
| stepped | 1.16 | 216 | 288 | 28.314 | 27.553 | 1475.7 | 0.00488374 | – | -24° VV | 0.028886 |
| stepped | 1.16 | 288 | 288 | 50.623 | 39.256 | 1775.9 | 0 | – | – | 0 |
| two | 1.21 | 54 | 288 | 15.631 | 12.338 | 569.7 | 0.421913 | – | -45° VV | 1.5292 |
| two | 1.21 | 108 | 288 | 23.135 | 15.971 | 1177.2 | 0.113084 | – | -42° VV | 0.39665 |
| two | 1.21 | 216 | 288 | 26.835 | 33.727 | 1419.6 | 0.00913421 | – | -45° VV | 0.034207 |
| two | 1.21 | 288 | 288 | 60.042 | 52.436 | 1469.7 | 0 | – | – | 0 |
| two | 1.5 | 54 | 288 | 19.763 | 15.986 | 664.2 | 0.0346885 | – | 45° HH | 0.20616 |
| two | 1.5 | 108 | 288 | 26.803 | 20.226 | 1189.1 | 0.0110677 | – | 45° HH | 0.064889 |
| two | 1.5 | 216 | 288 | 30.516 | 38.538 | 1475.7 | 0.000746808 | – | 45° HH | 0.0043112 |
| two | 1.5 | 288 | 288 | 81.336 | 73.307 | 1775.9 | 0 | – | – | 0 |

## Pilot shapes

[Solver fields and details](groove_release.jsonl). Add gives the number of inserted meridian stations before final sizing. Alerts counts all solver messages marked as alerts. Before gives the worst in-band error of the corresponding [earlier pilot](groove_initial.jsonl) where available.

| Shape | GHz | Method | P | Add | DOF | Wall s | CPU s | MiB | Alerts | Before dB | ≤1 dB | >3 | Worst dB | Location | Weak >3 | Weak dB | Complex % | Cross |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|
| 0 mm | 0.83 | standard | 36 | 0 | 6720 | 1.743 | 1.423 | 376.0 | 0 | 0.009197 | 100.000% | 0 | 0.009197 | 57° VV | – | – | 0.10815 | 1.52e-05 |
| 0 mm | 0.83 | smooth | 36 | 0 | 13440 | 4.642 | 3.136 | 500.2 | 0 | 0.0052537 | 100.000% | 0 | 0.00525369 | 45° VV | – | – | 0.067014 | 7.46e-06 |
| 0 mm | 0.83 | fine | 36 | 0 | 18816 | 14.849 | 7.694 | 657.9 | 0 | 0.002834 | 100.000% | 0 | 0.00283395 | 60° VV | – | – | 0.037845 | 6.2e-06 |
| 0 mm | 1.2 | standard | 288 | 0 | 6720 | 2.874 | 1.094 | 376.0 | 0 | 0.15054 | 100.000% | 0 | 0.150536 | 15° VV | – | – | 0.62577 | 8.62e-05 |
| 0 mm | 1.2 | smooth | 288 | 0 | 13440 | 5.417 | 4.015 | 500.2 | 0 | 0.061879 | 100.000% | 0 | 0.0618795 | 15° VV | – | – | 0.44712 | 4.32e-05 |
| 0 mm | 1.2 | fine | 288 | 0 | 18816 | 8.271 | 5.492 | 657.9 | 0 | 0.044411 | 100.000% | 0 | 0.0444106 | 15° VV | – | – | 0.26405 | 2.77e-05 |
| 0.0027 mm | 0.83 | standard | 36 | 66 | 18624 | 13.621 | 6.943 | 375.9 | 1 | 0.010241 | 100.000% | 0 | 0.0100993 | -54° VV | – | – | 0.11648 | 1.8e-05 |
| 0.0027 mm | 0.83 | smooth | 36 | 66 | 37248 | 12.901 | 10.104 | 500.2 | 1 | 0.0064858 | 100.000% | 0 | 0.00630418 | -42° VV | – | – | 0.078793 | 9.03e-06 |
| 0.0027 mm | 0.83 | fine | 36 | 82 | 48768 | 42.126 | 24.257 | 654.0 | 1 | 0.003333 | 100.000% | 0 | 0.00329631 | -54° VV | – | – | 0.04414 | 9.66e-06 |
| 0.0027 mm | 1.2 | standard | 36 | 66 | 18624 | 10.368 | 6.931 | 376.0 | 1 | 0.14814 | 100.000% | 0 | 0.146718 | 15° VV | – | – | 0.62908 | 9.98e-05 |
| 0.0027 mm | 1.2 | smooth | 36 | 66 | 37248 | 13.616 | 10.822 | 500.2 | 1 | 0.055962 | 100.000% | 0 | 0.0550423 | 15° VV | – | – | 0.43402 | 5e-05 |
| 0.0027 mm | 1.2 | fine | 36 | 82 | 48768 | 36.589 | 23.921 | 657.9 | 1 | 0.034026 | 100.000% | 0 | 0.034463 | 15° VV | – | – | 0.22302 | 2.54e-05 |
| 0.027 mm | 0.83 | standard | 36 | 66 | 18624 | 19.637 | 7.068 | 375.7 | 1 | 0.010231 | 100.000% | 0 | 0.0101147 | -54° VV | – | – | 0.11661 | 1.8e-05 |
| 0.027 mm | 0.83 | smooth | 36 | 66 | 37248 | 12.347 | 10.920 | 498.7 | 1 | 0.0064787 | 100.000% | 0 | 0.00633258 | -42° VV | – | – | 0.078693 | 9.02e-06 |
| 0.027 mm | 0.83 | fine | 36 | 82 | 48768 | 50.716 | 24.675 | 653.9 | 1 | 0.0033313 | 100.000% | 0 | 0.00329492 | -54° VV | – | – | 0.04415 | 9.57e-06 |
| 0.027 mm | 1.2 | standard | 36 | 66 | 18624 | 11.681 | 6.977 | 375.7 | 1 | 0.14538 | 100.000% | 0 | 0.15295 | 15° VV | – | – | 0.62806 | 9.98e-05 |
| 0.027 mm | 1.2 | smooth | 36 | 66 | 37248 | 14.267 | 11.267 | 498.7 | 1 | 0.054606 | 100.000% | 0 | 0.0620222 | 15° VV | – | – | 0.43267 | 5e-05 |
| 0.027 mm | 1.2 | fine | 36 | 82 | 48768 | 33.895 | 23.723 | 654.0 | 1 | 0.037366 | 100.000% | 0 | 0.0336363 | 15° VV | – | – | 0.22308 | 2.54e-05 |
| 0.125 mm | 0.83 | standard | 36 | 66 | 18624 | 12.639 | 9.648 | 357.2 | 1 | 0.010221 | 100.000% | 0 | 0.0101065 | -54° VV | – | – | 0.11648 | 1.81e-05 |
| 0.125 mm | 0.83 | smooth | 36 | 66 | 37248 | 13.371 | 9.791 | 497.0 | 1 | 0.0065544 | 100.000% | 0 | 0.00632444 | -42° VV | – | – | 0.078727 | 9.06e-06 |
| 0.125 mm | 0.83 | fine | 36 | 82 | 48768 | 36.460 | 26.240 | 650.6 | 1 | 0.0033169 | 100.000% | 0 | 0.00329643 | -54° VV | – | – | 0.044149 | 9.4e-06 |
| 0.125 mm | 1.2 | standard | 36 | 66 | 18624 | 14.860 | 7.759 | 357.7 | 1 | 0.16423 | 100.000% | 0 | 0.151997 | 15° VV | – | – | 0.62805 | 9.97e-05 |
| 0.125 mm | 1.2 | smooth | 36 | 66 | 37248 | 12.429 | 9.935 | 497.0 | 1 | 0.073618 | 100.000% | 0 | 0.0597313 | 15° VV | – | – | 0.43285 | 5e-05 |
| 0.125 mm | 1.2 | fine | 36 | 82 | 48768 | 43.616 | 25.887 | 653.9 | 1 | 0.040935 | 100.000% | 0 | 0.0370874 | 15° VV | – | – | 0.22287 | 2.55e-05 |
| 0.5 mm | 0.83 | standard | 36 | 66 | 18624 | 11.065 | 8.059 | 356.9 | 0 | 0.01023 | 100.000% | 0 | 0.0100977 | -54° VV | – | – | 0.11625 | 1.84e-05 |
| 0.5 mm | 0.83 | smooth | 36 | 66 | 37248 | 10.813 | 8.863 | 496.5 | 0 | 0.0066105 | 100.000% | 0 | 0.00632221 | -42° VV | – | – | 0.078594 | 9.14e-06 |
| 0.5 mm | 0.83 | fine | 36 | 80 | 48000 | 30.866 | 23.099 | 640.0 | 0 | 0.0033056 | 100.000% | 0 | 0.00334088 | -54° VV | – | – | 0.044962 | 9.06e-06 |
| 0.5 mm | 1.2 | standard | 36 | 66 | 18624 | 10.894 | 7.902 | 357.2 | 1 | 0.20301 | 100.000% | 0 | 0.190349 | 15° VV | – | – | 0.66912 | 9.89e-05 |
| 0.5 mm | 1.2 | smooth | 36 | 66 | 37248 | 13.681 | 10.138 | 496.7 | 1 | 0.10411 | 100.000% | 0 | 0.0880058 | 12° VV | – | – | 0.43233 | 4.96e-05 |
| 0.5 mm | 1.2 | fine | 36 | 80 | 48000 | 46.560 | 26.178 | 647.0 | 1 | 0.066677 | 100.000% | 0 | 0.0699746 | -21° VV | – | – | 0.23645 | 2.57e-05 |
| 2 mm | 0.83 | standard | 36 | 44 | 14208 | 17.791 | 4.966 | 243.9 | 0 | 0.010118 | 100.000% | 0 | 0.0103152 | -54° VV | – | – | 0.11946 | 1.94e-05 |
| 2 mm | 0.83 | smooth | 36 | 44 | 28416 | 11.319 | 6.101 | 411.8 | 0 | 0.006759 | 100.000% | 0 | 0.00664187 | -42° VV | – | – | 0.083624 | 9.72e-06 |
| 2 mm | 0.83 | fine | 36 | 42 | 33408 | 14.882 | 13.203 | 500.2 | 0 | 0.0032598 | 100.000% | 0 | 0.00332274 | -54° VV | – | – | 0.044541 | 8.79e-06 |
| 2 mm | 1.2 | standard | 288 | 44 | 14208 | 5.786 | 4.614 | 272.6 | 1 | 3.1967 | 99.180% | 0 | 1.09286 | 18° VV | – | – | 1.0386 | 6.45e-05 |
| 2 mm | 1.2 | smooth | 288 | 44 | 28416 | 10.343 | 6.727 | 413.1 | 1 | 2.3743 | 100.000% | 0 | 0.605936 | 18° VV | – | – | 0.86337 | 3.19e-05 |
| 2 mm | 1.2 | fine | 288 | 42 | 33408 | 20.715 | 15.557 | 500.2 | 1 | 1.3788 | 100.000% | 0 | 0.518897 | 18° VV | – | – | 0.80245 | 2.09e-05 |
| 8 mm | 0.83 | standard | 36 | 0 | 9408 | 2.040 | 1.742 | 272.6 | 0 | 0.010143 | 100.000% | 0 | 0.0101433 | 51° VV | – | – | 0.11441 | 2.25e-05 |
| 8 mm | 0.83 | smooth | 36 | 0 | 18816 | 7.945 | 4.642 | 413.1 | 0 | 0.0071276 | 100.000% | 0 | 0.00712761 | 33° VV | – | – | 0.091087 | 1.13e-05 |
| 8 mm | 0.83 | fine | 36 | 0 | 26496 | 16.666 | 13.254 | 500.2 | 0 | 0.0032132 | 100.000% | 0 | 0.00321324 | 48° VV | – | – | 0.049637 | 8.35e-06 |
| 8 mm | 1.2 | standard | 36 | 0 | 9408 | 13.327 | 2.787 | 272.6 | 0 | 0.33373 | 100.000% | 0 | 0.333732 | 18° VV | – | – | 0.71388 | 9.62e-05 |
| 8 mm | 1.2 | smooth | 36 | 0 | 18816 | 7.149 | 4.802 | 413.1 | 0 | 0.15119 | 100.000% | 0 | 0.151188 | 21° VV | – | – | 0.57134 | 4.83e-05 |
| 8 mm | 1.2 | fine | 36 | 0 | 26496 | 18.510 | 11.851 | 500.2 | 0 | 0.068994 | 100.000% | 0 | 0.0689937 | 18° VV | – | – | 0.29482 | 2.49e-05 |

## Reserved shapes

[Solver fields and details](slot_hold_release.jsonl). Add gives the number of inserted meridian stations before final sizing. Alerts counts all solver messages marked as alerts. Before gives the worst in-band error of the corresponding [earlier pilot](groove_initial.jsonl) where available.

| Shape | GHz | Method | P | Add | DOF | Wall s | CPU s | MiB | Alerts | Before dB | ≤1 dB | >3 | Worst dB | Location | Weak >3 | Weak dB | Complex % | Cross |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|
| radial | 0.86 | plain | 216 | 0 | 8448 | 3.770 | 2.481 | 168.9 | 1 | – | 100.000% | 0 | 0.218643 | 0° HH | – | – | 0.28133 | 3.05e-05 |
| radial | 0.86 | standard | 216 | 30 | 11904 | 5.074 | 3.843 | 233.5 | 0 | – | 100.000% | 0 | 0.201994 | 0° HH | – | – | 0.25375 | 2.38e-05 |
| radial | 0.86 | fine | 216 | 30 | 27648 | 16.133 | 10.675 | 422.1 | 0 | – | 100.000% | 0 | 0.050587 | 6° HH | – | – | 0.086801 | 7.1e-06 |
| radial | 1.36 | plain | 216 | 0 | 8448 | 2.704 | 2.308 | 179.5 | 2 | – | 100.000% | 0 | 0.535084 | 0° VV | – | – | 0.7129 | 0.000137 |
| radial | 1.36 | standard | 216 | 30 | 11904 | 5.472 | 3.551 | 233.6 | 2 | – | 100.000% | 0 | 0.233991 | 0° VV | – | – | 0.30942 | 0.00012 |
| radial | 1.36 | fine | 216 | 30 | 41472 | 25.396 | 14.996 | 473.3 | 1 | – | 100.000% | 0 | 0.121774 | 0° VV | – | – | 0.15798 | 4.67e-05 |
| radial | 1.59 | plain | 216 | 0 | 8448 | 3.899 | 2.734 | 179.5 | 2 | – | 96.721% | 0 | 1.78357 | -39° HH | – | – | 1.6192 | 0.000193 |
| radial | 1.59 | standard | 216 | 30 | 11904 | 4.907 | 2.720 | 233.6 | 2 | – | 98.361% | 0 | 1.01714 | -39° HH | – | – | 0.92356 | 0.000299 |
| radial | 1.59 | fine | 216 | 30 | 41472 | 20.505 | 16.036 | 489.7 | 1 | – | 100.000% | 0 | 0.171882 | -42° HH | – | – | 0.2472 | 5.75e-05 |
| stepped | 0.94 | plain | 288 | 0 | 9024 | 2.858 | 2.848 | 225.1 | 1 | – | 100.000% | 0 | 0.0311729 | 0° VV | – | – | 0.22949 | 3.4e-05 |
| stepped | 0.94 | standard | 288 | 55 | 16320 | 8.620 | 5.161 | 422.1 | 0 | – | 100.000% | 0 | 0.0457417 | 0° VV | – | – | 0.22957 | 4.64e-05 |
| stepped | 0.94 | fine | 288 | 55 | 36864 | 14.014 | 13.640 | 859.9 | 0 | – | 100.000% | 0 | 0.0122397 | 0° VV | – | – | 0.087136 | 1.37e-05 |
| stepped | 1.16 | plain | 288 | 0 | 9024 | 2.507 | 2.444 | 225.1 | 2 | – | 90.984% | 1 | 4.77289 | 24° VV | – | – | 12.761 | 0.000105 |
| stepped | 1.16 | standard | 288 | 55 | 16320 | 8.114 | 5.068 | 422.1 | 2 | – | 99.180% | 0 | 1.32799 | 21° VV | – | – | 1.0713 | 0.000112 |
| stepped | 1.16 | fine | 288 | 55 | 55296 | 20.803 | 19.127 | 859.9 | 1 | – | 100.000% | 0 | 0.457113 | 21° VV | – | – | 0.67846 | 1.96e-05 |
| two | 1.21 | plain | 288 | 0 | 10944 | 5.990 | 3.678 | 216.4 | 2 | – | 96.721% | 0 | 1.7522 | -39° VV | – | – | 7.9336 | 0.000161 |
| two | 1.21 | standard | 288 | 86 | 22464 | 10.646 | 7.934 | 421.3 | 2 | – | 100.000% | 0 | 0.184382 | 30° VV | – | – | 1.4975 | 0.000105 |
| two | 1.21 | fine | 288 | 86 | 74304 | 45.627 | 33.631 | 851.5 | 1 | – | 100.000% | 0 | 0.156751 | -39° VV | – | – | 0.83807 | 3.33e-05 |
| two | 1.5 | plain | 288 | 0 | 10944 | 3.666 | 3.623 | 225.1 | 2 | – | 100.000% | 0 | 0.291657 | 42° HH | – | – | 2.2347 | 0.000664 |
| two | 1.5 | standard | 288 | 86 | 22464 | 14.805 | 7.607 | 422.1 | 2 | – | 100.000% | 0 | 0.127931 | 42° HH | – | – | 0.92596 | 0.000208 |
| two | 1.5 | fine | 288 | 86 | 74304 | 77.904 | 33.802 | 859.9 | 1 | – | 100.000% | 0 | 0.0393268 | 39° HH | – | – | 0.41593 | 7.11e-05 |

## All co-polar samples

Count each frequency and direction separately. Quiet misses count errors above 3 dB through the floor on runs without any alert. A message at a frequency need not identify an affected direction. [Signed errors](slot_samples.csv) include every look and the absolute complex error divided by the control peak.

| Study | Method | Cases | In band | ≤1 dB | >3 | Quiet misses | Worst dB | Weak | Weak >3 | Complex % |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pilot | fine | 14 | 1708 | 100.0000% | 0 | 0 | 0.518897 | 0 | 0 | 0.80245 |
| Pilot | smooth | 14 | 1708 | 100.0000% | 0 | 0 | 0.605936 | 0 | 0 | 0.86337 |
| Pilot | standard | 14 | 1708 | 99.9415% | 0 | 0 | 1.09286 | 0 | 0 | 1.0386 |
| Reserved | fine | 7 | 854 | 100.0000% | 0 | 0 | 0.457113 | 0 | 0 | 0.83807 |
| Reserved | plain | 7 | 854 | 97.7752% | 1 | 0 | 4.77289 | 0 | 0 | 12.761 |
| Reserved | standard | 7 | 854 | 99.6487% | 0 | 0 | 1.32799 | 0 | 0 | 1.4975 |

## Alerts and refusals

* 0.0027 mm 0.83 GHz standard. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.0027 mm 0.83 GHz smooth. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.0027 mm 0.83 GHz fine. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.0027 mm 1.2 GHz standard. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.0027 mm 1.2 GHz smooth. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.0027 mm 1.2 GHz fine. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.027 mm 0.83 GHz standard. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.027 mm 0.83 GHz smooth. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.027 mm 0.83 GHz fine. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.027 mm 1.2 GHz standard. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.027 mm 1.2 GHz smooth. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.027 mm 1.2 GHz fine. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.125 mm 0.83 GHz standard. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.125 mm 0.83 GHz smooth. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.125 mm 0.83 GHz fine. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.125 mm 1.2 GHz standard. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.125 mm 1.2 GHz smooth. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.125 mm 1.2 GHz fine. Narrow groove. The width limits lip grading. Check finer meridian and angular resolution
* 0.5 mm 1.2 GHz standard. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* 0.5 mm 1.2 GHz smooth. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* 0.5 mm 1.2 GHz fine. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* 2 mm 1.2 GHz standard. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* 2 mm 1.2 GHz smooth. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* 2 mm 1.2 GHz fine. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* radial 0.86 GHz plain. Deep rectangular air groove without lip refinement. Use standard or fine quality with gap_refine=true
* radial 1.36 GHz plain. Deep rectangular air groove without lip refinement. Use standard or fine quality with gap_refine=true Cross-polar leakage above −80 dB of peak at 18 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* radial 1.36 GHz standard. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies Cross-polar leakage above −80 dB of peak at 12 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* radial 1.36 GHz fine. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* radial 1.59 GHz plain. Deep rectangular air groove without lip refinement. Use standard or fine quality with gap_refine=true Cross-polar leakage above −80 dB of peak at 30 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* radial 1.59 GHz standard. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies Cross-polar leakage above −80 dB of peak at 30 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* radial 1.59 GHz fine. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* stepped 0.94 GHz plain. Deep rectangular air groove without lip refinement. Use standard or fine quality with gap_refine=true
* stepped 1.16 GHz plain. Deep rectangular air groove without lip refinement. Use standard or fine quality with gap_refine=true Cross-polar leakage above −80 dB of peak at 2 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* stepped 1.16 GHz standard. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies Cross-polar leakage above −80 dB of peak at 9 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* stepped 1.16 GHz fine. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* two 1.21 GHz plain. Deep rectangular air groove without lip refinement. Use standard or fine quality with gap_refine=true Cross-polar leakage above −80 dB of peak at 23 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* two 1.21 GHz standard. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies Cross-polar leakage above −80 dB of peak at 5 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* two 1.21 GHz fine. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies
* two 1.5 GHz plain. Deep rectangular air groove without lip refinement. Use standard or fine quality with gap_refine=true Cross-polar leakage above −80 dB of peak at 29 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* two 1.5 GHz standard. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies Cross-polar leakage above −80 dB of peak at 15 mirror-plane directions. Try mirror_rings=true to preserve angular symmetry
* two 1.5 GHz fine. The groove depth is near an odd quarter wavelength. Check for a slot resonance with a finer grid and nearby frequencies

## Reproduce in tools/FULL_WAVE

Use the GRIM base checkout with the supplied GHOST kit. Repeat the [ungraded pilot and meridian commands](GROOVE.md) at their recorded revision first if regenerating all inputs. Use `2dc346e` for the following solver runs. The last command reads the archived data in the current checkout.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.groove standard smooth fine --width 2 8 .5 .125 .027 .0027 0 >results/groove_release.jsonl
nice -n 19 python -m checks.slot_hold 54 108 >results/slot_hold_control.jsonl
nice -n 19 python -m checks.slot_hold plain standard fine >results/slot_hold_release.jsonl
(nice -n 19 python -m checks.slot_hold 216 && nice -n 19 python -m checks.slot_hold 288 --names two stepped) >results/slot_hold_tight.jsonl
python -m checks.slot_report
~~~
