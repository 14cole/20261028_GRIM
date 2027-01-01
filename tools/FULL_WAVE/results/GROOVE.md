# Narrow rectangular groove in a metal cylinder

Cut a blind axial annulus at radius 35 mm in a PEC cylinder of radius 64 mm and height 86 mm. The cross section is rectangular, depth 60 mm. At 1.2 GHz the depth is near a quarter wavelength. A shorted channel can support a large field at the opening. Its effective electrical depth also depends on the fringing field at the mouth. A width of zero denotes a plain cylinder. Rotate the [profile](../checks/groove.py) into a 64-sided CAD solid. The independent GHOST calculation uses a circular meridian. Neither code sees the fields of the other.

Linux x64 on AMD EPYC 9V74 80-Core Processor, one low-priority native worker and one BLAS worker on a shared four-core quota. Wall seconds cover each call, including any lazy imports or first setup. CPU seconds cover that process. The resident MiB high-water mark includes earlier cases in the same command. Compare VV and HH at azimuth 0°, elevation +90° to −90° in steps of 3°. Use the largest magnitude over these channels as the reference peak and split at −40 dB. Complex reports the greatest absolute difference divided by that peak. The location is the worst in-band sample.

## Meridian resolution

Use GHOST from the pinned GRIM checkout. P is the absolute panel setting in the negative count passed to the GHOST segment. For each width and frequency, compare all levels to the highest P at the same settings. On the final row the difference from itself is zero. That row is a numerical control with no certified error bound. The last column gives the largest in-band change relative to the highest-resolution plain cylinder at that frequency. Read [initial controls](groove_control.jsonl), [extra resolutions](groove_tight.jsonl) and [finest calls](groove_peak.jsonl).

| Width mm | GHz | P | s | CPU s | MiB | Worst dB | Weak dB | Location | Complex | Versus plain dB |
|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| 0 | 0.83 | 18 | 6.126 | 4.616 | 112.0 | 0.00977128 | 0 | 36° VV | 0.0012116 | 0.00977128 |
| 0 | 0.83 | 36 | 9.718 | 4.304 | 198.0 | 0 | 0 | – | 0 | 0 |
| 0 | 1.2 | 18 | 4.461 | 3.267 | 119.0 | 0.0711444 | 0 | -12° VV | 0.0042139 | 0.0711444 |
| 0 | 1.2 | 36 | 9.221 | 4.607 | 198.0 | 0.0127038 | 0 | 12° VV | 0.00075289 | 0.0127038 |
| 0 | 1.2 | 216 | 23.420 | 19.889 | 1108.1 | 0.00017965 | 0 | 12° VV | 1.0918e-05 | 0.00017965 |
| 0 | 1.2 | 288 | 28.367 | 24.071 | 1333.0 | 0 | 0 | – | 0 | 0 |
| 8 | 0.83 | 18 | 7.708 | 6.433 | 119.0 | 0.00935105 | 0 | 30° VV | 0.0011071 | 0.252142 |
| 8 | 0.83 | 36 | 8.494 | 4.953 | 198.0 | 0 | 0 | – | 0 | 0.249032 |
| 8 | 1.2 | 18 | 7.326 | 5.604 | 134.1 | 0.129282 | 0 | 18° VV | 0.0033126 | 9.08814 |
| 8 | 1.2 | 36 | 10.906 | 8.445 | 225.3 | 0 | 0 | – | 0 | 9.00522 |
| 2 | 0.83 | 18 | 8.133 | 6.363 | 181.9 | 0.00928816 | 0 | 33° VV | 0.0011167 | 0.0693253 |
| 2 | 0.83 | 36 | 10.071 | 7.894 | 225.3 | 0 | 0 | – | 0 | 0.0658014 |
| 2 | 1.2 | 18 | 9.989 | 7.760 | 181.9 | 12.2286 | 0 | 21° VV | 0.16683 | 20.2712 |
| 2 | 1.2 | 36 | 9.067 | 6.931 | 226.0 | 1.72628 | 0 | 21° VV | 0.035777 | 9.76887 |
| 2 | 1.2 | 54 | 20.060 | 11.203 | 258.4 | 0.656845 | 0 | 21° VV | 0.014239 | 8.69944 |
| 2 | 1.2 | 72 | 23.745 | 11.607 | 388.5 | 0.296066 | 0 | 21° VV | 0.0073837 | 8.4948 |
| 2 | 1.2 | 108 | 14.329 | 11.870 | 627.0 | 0.129625 | 0 | 21° VV | 0.0035623 | 8.43719 |
| 2 | 1.2 | 144 | 28.176 | 19.279 | 1020.3 | 0.0328459 | 0 | 21° VV | 0.00086512 | 8.39227 |
| 2 | 1.2 | 216 | 47.632 | 25.844 | 1108.1 | 0.0162197 | 0 | 21° VV | 0.00033237 | 8.3819 |
| 2 | 1.2 | 288 | 51.545 | 37.394 | 1333.0 | 0 | 0 | – | 0 | 8.37818 |
| 0.5 | 0.83 | 18 | 13.255 | 9.045 | 181.9 | 0.00908313 | 0 | 36° VV | 0.00112 | 0.0208016 |
| 0.5 | 0.83 | 36 | 11.157 | 8.516 | 226.0 | 0 | 0 | – | 0 | 0.0169899 |
| 0.5 | 1.2 | 18 | 10.834 | 8.157 | 181.9 | 0.152754 | 0 | -21° VV | 0.0040669 | 1.17376 |
| 0.5 | 1.2 | 36 | 18.530 | 8.647 | 230.1 | 0 | 0 | – | 0 | 1.21709 |
| 0.125 | 0.83 | 18 | 21.666 | 11.880 | 181.9 | 0.00903001 | 0 | 36° VV | 0.0011227 | 0.00882582 |
| 0.125 | 0.83 | 36 | 19.019 | 13.692 | 230.1 | 0 | 0 | – | 0 | 0.00433305 |
| 0.125 | 1.2 | 18 | 14.951 | 8.806 | 181.9 | 0.0511661 | 0 | -12° VV | 0.0031949 | 0.229626 |
| 0.125 | 1.2 | 36 | 12.328 | 10.319 | 234.5 | 0 | 0 | – | 0 | 0.209598 |
| 0.027 | 0.83 | 18 | 12.649 | 11.124 | 184.4 | 0.00901434 | 0 | 36° VV | 0.0011242 | 0.00891875 |
| 0.027 | 0.83 | 36 | 10.513 | 8.330 | 234.5 | 0 | 0 | – | 0 | 0.000976656 |
| 0.027 | 1.2 | 18 | 23.805 | 9.539 | 184.4 | 0.0515046 | 0 | -12° VV | 0.0031902 | 0.0908529 |
| 0.027 | 1.2 | 36 | 13.606 | 9.874 | 235.3 | 0 | 0 | – | 0 | 0.0500273 |
| 0.0027 | 0.83 | 18 | 17.638 | 9.535 | 198.0 | 0.00901626 | 0 | -36° VV | 0.0011254 | 0.00897372 |
| 0.0027 | 0.83 | 36 | 16.838 | 10.807 | 235.3 | 0 | 0 | – | 0 | 0.000139826 |
| 0.0027 | 1.2 | 18 | 15.336 | 10.307 | 198.0 | 0.051488 | 0 | -12° VV | 0.0031883 | 0.0690006 |
| 0.0027 | 1.2 | 36 | 21.743 | 12.141 | 240.1 | 0 | 0 | – | 0 | 0.018466 |

Standard retains the input polygon. Smooth resamples ideal circles at standard settings. Fine includes circular resampling. Compare the maximum magnitude of VH or HV to the control peak in the cross column. Symmetry calls for zero. A leakage alert does not identify co-polar errors.

The [experiment](../checks/groove_experiment.py) modifies only the trial grid or equation at 1.2 GHz. Use the original polygon unless the name starts with smooth or fine. Aligned starts meridian strips from both lips. Shifted reverses the strip on the outer channel wall. Quarter, half and single place one extra ring on each side of each lip at that multiple of the width. Paired also adds one at 1.5 widths. Fixed uses one eighth of the bulk target. Grading starts at one quarter width and grows the steps by 1.8. Depth and double combine grading with extra wall samples spaced at most two widths and one width, respectively, except at the bottom. Bottom also divides the end wall in half. Even samples both walls uniformly. Mirror uses four triangles per trapezoid. Edge-grade changes the global ratio to 0.22. Shorter increases minimum to 10,000. Electric, partial and strong set the magnetic share to 0, 0.002 and 0.05. Filaments requests 1e−4 near integration tolerance.

## Standard and finer grids

[All fields and diagnostics](groove_initial.jsonl). Alerts counts messages at each frequency.

| Method | mm | GHz | DOF | s | CPU s | MiB | Alerts | ≤1 dB | >3 | Worst dB | Weak dB | Location | Complex | Cross |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| standard | 0 | 0.83 | 6720 | 2.3667 | 1.8812 | 143.6 | 0 | 100.00% | 0 | 0.009197 | 0 | 57° VV | 0.0010815 | 1.52e-05 |
| standard | 0 | 1.2 | 6720 | 1.8536 | 1.5021 | 156.5 | 0 | 100.00% | 0 | 0.150536 | 0 | 15° VV | 0.0062577 | 8.62e-05 |
| standard | 8 | 0.83 | 9408 | 2.0904 | 1.9173 | 192.3 | 0 | 100.00% | 0 | 0.0101433 | 0 | 51° VV | 0.0011441 | 2.25e-05 |
| standard | 8 | 1.2 | 9408 | 9.1069 | 2.3780 | 196.5 | 0 | 100.00% | 0 | 0.333732 | 0 | 18° VV | 0.0071388 | 9.62e-05 |
| standard | 2 | 0.83 | 9408 | 9.1760 | 3.5127 | 197.4 | 0 | 100.00% | 0 | 0.0101184 | 0 | 51° VV | 0.0011517 | 1.9e-05 |
| standard | 2 | 1.2 | 9408 | 3.9079 | 2.6064 | 197.5 | 0 | 98.36% | 1 | 3.19667 | 0 | 18° VV | 0.069137 | 0.000102 |
| standard | 0.5 | 0.83 | 9600 | 3.2345 | 2.6439 | 197.5 | 0 | 100.00% | 0 | 0.0102303 | 0 | 54° VV | 0.0011816 | 1.8e-05 |
| standard | 0.5 | 1.2 | 9600 | 4.4712 | 2.7853 | 197.5 | 1 | 100.00% | 0 | 0.203012 | 0 | 15° VV | 0.006568 | 0.000101 |
| standard | 0.125 | 0.83 | 9600 | 5.7559 | 3.2766 | 201.8 | 0 | 100.00% | 0 | 0.0102208 | 0 | -54° VV | 0.0011851 | 1.8e-05 |
| standard | 0.125 | 1.2 | 9600 | 8.9922 | 2.9516 | 201.8 | 1 | 100.00% | 0 | 0.164227 | 0 | 15° VV | 0.0064405 | 0.000101 |
| standard | 0.027 | 0.83 | 9600 | 11.8841 | 2.9971 | 201.8 | 0 | 100.00% | 0 | 0.0102312 | 0 | -54° VV | 0.0011836 | 1.8e-05 |
| standard | 0.027 | 1.2 | 9600 | 8.1413 | 3.8061 | 201.8 | 1 | 100.00% | 0 | 0.14538 | 0 | -15° VV | 0.0064087 | 0.000101 |
| standard | 0.0027 | 0.83 | 9600 | 9.5385 | 3.2518 | 201.8 | 0 | 100.00% | 0 | 0.0102406 | 0 | -54° VV | 0.0011847 | 1.81e-05 |
| standard | 0.0027 | 1.2 | 9600 | 2.8979 | 2.5463 | 201.8 | 1 | 100.00% | 0 | 0.148136 | 0 | 15° VV | 0.0064106 | 0.000101 |
| smooth | 0 | 0.83 | 13440 | 4.4941 | 3.1548 | 253.8 | 0 | 100.00% | 0 | 0.00525369 | 0 | 45° VV | 0.00067014 | 7.46e-06 |
| smooth | 0 | 1.2 | 13440 | 3.2800 | 2.8134 | 253.8 | 0 | 100.00% | 0 | 0.0618795 | 0 | 15° VV | 0.0044712 | 4.32e-05 |
| smooth | 8 | 0.83 | 18816 | 12.0471 | 5.2597 | 317.2 | 0 | 100.00% | 0 | 0.00712761 | 0 | 33° VV | 0.00091087 | 1.13e-05 |
| smooth | 8 | 1.2 | 18816 | 10.7706 | 4.4684 | 318.2 | 0 | 100.00% | 0 | 0.151188 | 0 | 21° VV | 0.0057134 | 4.83e-05 |
| smooth | 2 | 0.83 | 18816 | 5.6946 | 4.4960 | 318.2 | 0 | 100.00% | 0 | 0.00675896 | 0 | 39° VV | 0.00082987 | 9.53e-06 |
| smooth | 2 | 1.2 | 18816 | 9.3553 | 6.2795 | 335.1 | 0 | 98.36% | 0 | 2.37433 | 0 | 18° VV | 0.059213 | 5.06e-05 |
| smooth | 0.5 | 0.83 | 19200 | 8.5846 | 6.8000 | 341.9 | 0 | 100.00% | 0 | 0.00661054 | 0 | 39° VV | 0.00081617 | 9.03e-06 |
| smooth | 0.5 | 1.2 | 19200 | 6.7099 | 4.6513 | 341.9 | 0 | 100.00% | 0 | 0.104107 | 0 | 15° VV | 0.0046292 | 5.08e-05 |
| smooth | 0.125 | 0.83 | 19200 | 5.8553 | 4.6924 | 341.9 | 0 | 100.00% | 0 | 0.00655443 | 0 | 42° VV | 0.00081169 | 9.04e-06 |
| smooth | 0.125 | 1.2 | 19200 | 12.4402 | 5.4984 | 341.9 | 0 | 100.00% | 0 | 0.0736179 | 0 | 15° VV | 0.0045078 | 5.05e-05 |
| smooth | 0.027 | 0.83 | 19200 | 5.6817 | 4.8832 | 341.9 | 0 | 100.00% | 0 | 0.00647869 | 0 | -42° VV | 0.00081174 | 9.05e-06 |
| smooth | 0.027 | 1.2 | 19200 | 6.4178 | 4.7395 | 341.9 | 0 | 100.00% | 0 | 0.054606 | 0 | 15° VV | 0.0044355 | 5.04e-05 |
| smooth | 0.0027 | 0.83 | 19200 | 9.8650 | 4.5502 | 341.9 | 0 | 100.00% | 0 | 0.00648576 | 0 | -42° VV | 0.00081152 | 9.13e-06 |
| smooth | 0.0027 | 1.2 | 19200 | 8.4224 | 5.7346 | 341.9 | 0 | 100.00% | 0 | 0.0559616 | 0 | 15° VV | 0.0044411 | 5.05e-05 |
| fine | 0 | 0.83 | 18816 | 10.7368 | 7.8667 | 341.9 | 0 | 100.00% | 0 | 0.00283395 | 0 | 60° VV | 0.00037845 | 6.2e-06 |
| fine | 0 | 1.2 | 18816 | 15.1573 | 8.5315 | 341.9 | 0 | 100.00% | 0 | 0.0444106 | 0 | 15° VV | 0.0026405 | 2.77e-05 |
| fine | 8 | 0.83 | 26496 | 21.6273 | 12.5717 | 397.2 | 0 | 100.00% | 0 | 0.00321324 | 0 | 48° VV | 0.00049637 | 8.35e-06 |
| fine | 8 | 1.2 | 26496 | 17.2248 | 13.7183 | 400.8 | 0 | 100.00% | 0 | 0.0689937 | 0 | 18° VV | 0.0029482 | 2.49e-05 |
| fine | 2 | 0.83 | 26496 | 13.5261 | 10.8124 | 401.0 | 0 | 100.00% | 0 | 0.00325982 | 0 | 48° VV | 0.00046383 | 9.14e-06 |
| fine | 2 | 1.2 | 26496 | 19.8159 | 12.8688 | 401.0 | 0 | 99.18% | 0 | 1.37876 | 0 | 18° VV | 0.034301 | 2.16e-05 |
| fine | 0.5 | 0.83 | 26496 | 16.2077 | 12.5172 | 401.0 | 0 | 100.00% | 0 | 0.00330564 | 0 | 51° VV | 0.0004545 | 9.08e-06 |
| fine | 0.5 | 1.2 | 26496 | 13.5526 | 11.7761 | 401.0 | 0 | 100.00% | 0 | 0.0666767 | 0 | 15° VV | 0.0024378 | 2.6e-05 |
| fine | 0.125 | 0.83 | 26496 | 18.1733 | 13.4573 | 401.2 | 0 | 100.00% | 0 | 0.00331691 | 0 | -54° VV | 0.00045062 | 9.37e-06 |
| fine | 0.125 | 1.2 | 26496 | 22.3441 | 13.9770 | 401.2 | 0 | 100.00% | 0 | 0.0409353 | 0 | 15° VV | 0.0022779 | 2.57e-05 |
| fine | 0.027 | 0.83 | 26496 | 24.3161 | 12.9248 | 401.2 | 0 | 100.00% | 0 | 0.00333129 | 0 | -54° VV | 0.0004495 | 9.46e-06 |
| fine | 0.027 | 1.2 | 26496 | 22.5433 | 10.7393 | 401.3 | 0 | 100.00% | 0 | 0.037366 | 0 | 15° VV | 0.0022597 | 2.56e-05 |
| fine | 0.0027 | 0.83 | 26496 | 22.6939 | 12.1597 | 401.3 | 0 | 100.00% | 0 | 0.00333302 | 0 | -54° VV | 0.00044939 | 9.49e-06 |
| fine | 0.0027 | 1.2 | 26496 | 32.3539 | 15.6616 | 401.3 | 0 | 100.00% | 0 | 0.0340259 | 0 | 15° VV | 0.0022636 | 2.55e-05 |

## Near-resonance changes at 2 mm

[All fields and diagnostics](groove_trial.jsonl). Alerts counts messages at each frequency.

| Method | mm | GHz | DOF | s | CPU s | MiB | Alerts | ≤1 dB | >3 | Worst dB | Weak dB | Location | Complex | Cross |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|
| aligned | 2 | 1.2 | 9408 | 4.0380 | 3.1613 | 186.6 | 0 | 98.36% | 1 | 3.19079 | 0 | 18° VV | 0.069155 | 7.05e-05 |
| shifted | 2 | 1.2 | 9408 | 3.1886 | 2.4335 | 199.4 | 0 | 98.36% | 1 | 3.31008 | 0 | 18° VV | 0.066764 | 9.27e-05 |
| quarter | 2 | 1.2 | 10176 | 5.1557 | 3.9848 | 207.5 | 0 | 98.36% | 0 | 1.69033 | 0 | 18° VV | 0.0202 | 6.81e-05 |
| half | 2 | 1.2 | 10176 | 4.6599 | 3.4562 | 213.6 | 0 | 98.36% | 0 | 1.82322 | 0 | 18° VV | 0.023308 | 6.85e-05 |
| single | 2 | 1.2 | 9984 | 2.8845 | 2.4781 | 213.6 | 1 | 98.36% | 0 | 2.19793 | 0 | 18° VV | 0.034372 | 0.000106 |
| paired | 2 | 1.2 | 10368 | 4.2267 | 3.4892 | 213.6 | 1 | 98.36% | 0 | 1.92908 | 0 | 18° VV | 0.024561 | 0.000103 |
| fixed | 2 | 1.2 | 10176 | 2.5598 | 2.5344 | 214.0 | 0 | 98.36% | 0 | 1.82052 | 0 | 18° VV | 0.023238 | 6.85e-05 |
| grading | 2 | 1.2 | 11904 | 5.2793 | 3.7677 | 235.3 | 0 | 98.36% | 0 | 1.55272 | 0 | 18° VV | 0.017913 | 6.5e-05 |
| depth | 2 | 1.2 | 13824 | 18.5829 | 4.6427 | 268.1 | 0 | 99.18% | 0 | 1.10351 | 0 | 18° VV | 0.01072 | 6.46e-05 |
| bottom | 2 | 1.2 | 12096 | 5.2608 | 3.1595 | 268.1 | 0 | 98.36% | 0 | 1.5473 | 0 | 18° VV | 0.017865 | 6.5e-05 |
| even | 2 | 1.2 | 16704 | 6.6951 | 5.2586 | 321.1 | 0 | 98.36% | 0 | 1.88748 | 0 | 18° VV | 0.051704 | 6.92e-05 |
| double | 2 | 1.2 | 17664 | 10.1381 | 6.2027 | 339.7 | 0 | 99.18% | 0 | 1.03208 | 0 | 18° VV | 0.0098673 | 6.47e-05 |
| strong | 2 | 1.2 | 9408 | 5.9402 | 3.9086 | 339.7 | 1 | 96.72% | 1 | 4.49228 | 0 | 18° VV | 0.073809 | 0.00013 |
| partial | 2 | 1.2 | 9408 | 2.6485 | 2.1910 | 339.7 | 0 | 96.72% | 0 | 1.65526 | 0 | 18° VV | 0.067162 | 7.82e-05 |
| electric | 2 | 1.2 | 9408 | 2.5429 | 1.9069 | 339.7 | 1 | 96.72% | 0 | 1.55469 | 0 | 18° VV | 0.067233 | 7.72e-05 |
| edge-grade | 2 | 1.2 | 13440 | 12.5713 | 3.7895 | 339.7 | 0 | 98.36% | 0 | 1.89636 | 0 | 18° VV | 0.02893 | 3.72e-05 |
| smooth-grade | 2 | 1.2 | 23808 | 8.2096 | 5.9213 | 375.7 | 0 | 99.18% | 0 | 1.04105 | 0 | 18° VV | 0.016133 | 3.24e-05 |
| smooth-half | 2 | 1.2 | 20352 | 5.2142 | 4.7309 | 375.7 | 0 | 99.18% | 0 | 1.28937 | 0 | 18° VV | 0.021393 | 3.41e-05 |
| smooth-depth | 2 | 1.2 | 27648 | 7.2864 | 6.1731 | 414.1 | 0 | 100.00% | 0 | 0.60985 | 0 | 18° VV | 0.00892 | 3.19e-05 |
| smooth-double | 2 | 1.2 | 35328 | 13.8077 | 10.1054 | 494.8 | 0 | 100.00% | 0 | 0.518791 | 0 | 18° VV | 0.0076101 | 3.19e-05 |
| mirror | 2 | 1.2 | 18624 | 21.0056 | 9.0554 | 494.8 | 0 | 99.18% | 0 | 1.45297 | 0 | 18° VV | 0.036858 | 1.81e-15 |
| shorter | 2 | 1.2 | 34176 | 22.2364 | 14.0662 | 630.3 | 0 | 99.18% | 0 | 1.40542 | 0 | 18° VV | 0.03037 | 2.65e-05 |
| mirrored-grade | 2 | 1.2 | 23616 | 12.2465 | 9.5227 | 630.3 | 0 | 100.00% | 0 | 0.701683 | 0 | 18° VV | 0.0053688 | 2.44e-15 |
| fine-grade | 2 | 1.2 | 31104 | 62.4282 | 22.1338 | 630.3 | 0 | 100.00% | 0 | 0.674153 | 0 | 18° VV | 0.010497 | 2.13e-05 |
| fine-quarter | 2 | 1.2 | 28032 | 16.1785 | 12.7831 | 630.3 | 0 | 100.00% | 0 | 0.75205 | 0 | 18° VV | 0.01182 | 3.14e-05 |
| fine-depth | 2 | 1.2 | 34176 | 27.4991 | 15.1346 | 630.3 | 0 | 100.00% | 0 | 0.515041 | 0 | 18° VV | 0.0078809 | 2.09e-05 |
| filaments | 2 | 1.2 | 9408 | 26.3048 | 11.5793 | 630.3 | 0 | 98.36% | 1 | 3.19316 | 0 | 18° VV | 0.068914 | 0.000102 |

[All signed differences and normalized complex errors](groove_samples.csv).

## Repeat in tools/FULL_WAVE

The meridian runs require GHOST at the GRIM base commit and the named reference kit. Use `08a1ffd` for the original ungraded solver and a fresh process per line.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.groove 18 36 --ghz .83 1.2 >results/groove_control.jsonl
nice -n 19 python -m checks.groove 54 72 108 144 --ghz 1.2 --width 2 >results/groove_tight.jsonl
nice -n 19 python -m checks.groove 216 288 --ghz 1.2 --width 2 0 >results/groove_peak.jsonl
nice -n 19 python -m checks.groove standard smooth fine >results/groove_initial.jsonl
nice -n 19 python -m checks.groove_experiment aligned shifted quarter half single paired fixed grading depth bottom even double strong partial electric edge-grade smooth-grade smooth-half smooth-depth smooth-double mirror shorter mirrored-grade fine-grade fine-quarter fine-depth filaments >results/groove_trial.jsonl
python -m checks.groove_report --initial --trials
~~~
