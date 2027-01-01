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

[All signed differences and normalized complex errors](groove_samples.csv).

## Repeat in tools/FULL_WAVE

The meridian runs require GHOST at the GRIM base commit and the named reference kit. Use the full checkout. Use a fresh process per line.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.groove 18 36 --ghz .83 1.2 >results/groove_control.jsonl
nice -n 19 python -m checks.groove 54 72 108 144 --ghz 1.2 --width 2 >results/groove_tight.jsonl
nice -n 19 python -m checks.groove 216 288 --ghz 1.2 --width 2 0 >results/groove_peak.jsonl
python -m checks.groove_report
~~~
