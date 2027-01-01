# Combining the CPU changes in a complete sweep

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota and four native and BLAS workers. Sweep all polarizations on the equatorial 360-look cut of the 100 inch rocket. Wall and process CPU seconds cover meshing, assembly, solution, far fields and built-in checks. Peak RSS in MiB is through scoring. Each case runs in its own process. Neither compiler invocation nor loading external controls is timed. Low-priority geometry checks and smaller calculations shared the same host. In particular, the last comparisons overlapped GHOST and CPU emulation checks. Single elapsed times are sensitive to contention even for identical matrices.

Use the [public remeshing order](CURRENT.md) for PEC. Skin is the historical [4 GHz impedance mesh](INVERSE.md) with a 100 + 15j Ω boundary, the corrected inverse and packed disk storage. The PEC control is the saved axial solve. Skin uses the same-mesh double factor. **The physical error is unknown.** Split the VV and HH channels at −40 dB from their control peak. ΔF is the largest complex change divided by that peak, and cross measures nominal symmetry zeros. See the [fields](combined_fields.csv) and [raw records](combined.jsonl).

* Plain retains the original operator and projection.
* Maps adds column-oriented selection and reuses the last source map.
* Orbits projects all signed maps in one dispatch, including exact checking rows.
* Twins also derives nonlocal magnetic test rows from their electric partners. Cluster reorders the retained rows by a spatial tree.
* Combined uses maps and orbits, plus twins on skin. Short also tries the smaller coordinate system for split interactions. The suffix is the [far-pair kernel](SCATTER.md) and its orbit tile size. Zero selects the full width.

| Label | DOF | Wall s | CPU s | MiB | Speed | Band dB | Weak dB | ΔF | Cross m | Residual | Interior |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pec-4-survey-plain-original-0 | 37,488 | 40.27 | 135.79 | 1431.6 | 1.000× | 0 | 0 | 0 | 1.32e-15 | 5.21e-06 | 0.1455 |
| pec-4-survey-maps-original-0 | 37,488 | 44.08 | 153.27 | 1451.0 | 0.914× | 0 | 0 | 0 | 1.32e-15 | 5.21e-06 | 0.1455 |
| pec-4-survey-orbits-original-0 | 37,488 | 40.88 | 139.72 | 1409.3 | 0.985× | 0 | 0 | 0 | 1.32e-15 | 5.21e-06 | 0.1455 |
| pec-4-survey-combined-divide-0 | 37,488 | 62.74 | 218.25 | 1484.7 | 0.642× | 0.0001053 | 0.0005593 | 2.081e-07 | 1.32e-15 | 5.61e-06 | 0.1455 |
| pec-4-survey-short-divide-0 | 37,488 | 67.50 | 209.54 | 1455.3 | 0.597× | 0.0001053 | 0.0005593 | 2.081e-07 | 1.32e-15 | 5.61e-06 | 0.1455 |
| skin-4-survey-plain-original-0 | 75,024 | 120.81 | 413.20 | 1574.2 | 1.000× | 0.0004414 | 0.002029 | 7.041e-07 | 6.97e-16 | 4.86e-06 | 0.08598 |
| skin-4-survey-maps-original-0 | 75,024 | 116.90 | 382.44 | 1575.7 | 1.033× | 0.0004414 | 0.002029 | 7.041e-07 | 6.97e-16 | 4.86e-06 | 0.08598 |
| skin-4-survey-orbits-original-0 | 75,024 | 197.18 | 625.16 | 1576.3 | 0.613× | 0.0004414 | 0.002029 | 7.041e-07 | 6.97e-16 | 4.86e-06 | 0.08598 |
| skin-4-survey-twins-original-0 | 75,024 | 158.98 | 525.94 | 1575.2 | 0.760× | 0.0004414 | 0.002029 | 7.041e-07 | 6.97e-16 | 4.86e-06 | 0.08598 |
| skin-4-survey-cluster-original-0 | 75,024 | 118.67 | 400.87 | 1578.3 | 1.018× | 0.0004414 | 0.002029 | 7.041e-07 | 6.97e-16 | 4.86e-06 | 0.08598 |
| skin-4-survey-combined-joint-0 | 75,024 | 95.26 | 329.80 | 1580.4 | 1.268× | 0.0004936 | 0.002366 | 7.077e-07 | 6.97e-16 | 4.87e-06 | 0.08598 |
| skin-4-survey-short-joint-0 | 75,024 | 127.81 | 411.13 | 1582.5 | 0.945× | 0.0005565 | 0.00251 | 7.973e-07 | 6.97e-16 | 4.56e-06 | 0.08598 |
| skin-4-survey-combined-signed-0 | 75,024 | 143.68 | 457.00 | 1580.7 | 0.841× | 0.0004414 | 0.002029 | 7.041e-07 | 6.97e-16 | 4.86e-06 | 0.08598 |
| pec-4-survey-combined-joint-0 | 37,488 | 77.87 | 234.98 | 1417.8 | 0.517× | 0.0001482 | 0.0006789 | 3.058e-07 | 1.32e-15 | 5.07e-06 | 0.1455 |
| pec-3-standard-combined-divide-0 | 44,748 | 115.92 | 347.21 | 1810.5 | 0.607× | 0.0002425 | 0.001097 | 5.997e-07 | 7.98e-16 | 5.05e-06 | 0.1086 |
| pec-3-standard-plain-original-0 | 44,748 | 70.32 | 238.50 | 1712.0 | 1.000× | 0 | 0 | 0 | 7.98e-16 | 5.04e-06 | 0.1086 |
| skin-4-survey-ordered-joint-0 | 75,024 | 98.06 | 329.62 | 1626.3 | 1.232× | 0.0004317 | 0.002069 | 8.354e-07 | 6.97e-16 | 4.37e-06 | 0.08598 |
| skin-4-survey-mates-joint-0 | 75,024 | 129.29 | 405.86 | 1624.1 | 0.934× | 0.0004465 | 0.002626 | 1.135e-06 | 6.97e-16 | 4.15e-06 | 0.08598 |
| skin-4-survey-self-joint-0 | 75,024 | 116.54 | 366.26 | 1651.4 | 1.037× | 0.0004846 | 0.002417 | 9.377e-07 | 6.97e-16 | 4.37e-06 | 0.08598 |
| skin-4-survey-paired-joint-0 | 75,024 | 158.70 | 490.51 | 1652.5 | 0.761× | 0.0004016 | 0.003759 | 8.711e-07 | 6.97e-16 | 4.06e-06 | 0.08598 |
| skin-4-survey-energy-joint-0 | 75,024 | 173.31 | 485.79 | 1636.0 | 0.697× | 0.0003748 | 0.004674 | 1.098e-06 | 6.97e-16 | 4.1e-06 | 0.08598 |

## Selected phases in seconds

| Label | Integrate | Project | Compress | Interpolate | Expand | Factor | Solve |
|:---|---:|---:|---:|---:|---:|---:|---:|
| pec-4-survey-plain-original-0 | 16.526 | 4.302 | 5.421 | 2.230 | 0.000 | 4.150 | 1.217 |
| pec-4-survey-maps-original-0 | 16.880 | 3.478 | 6.238 | 2.926 | 0.000 | 5.586 | 1.901 |
| pec-4-survey-orbits-original-0 | 15.365 | 2.564 | 5.289 | 2.664 | 0.000 | 6.489 | 1.487 |
| pec-4-survey-combined-divide-0 | 19.999 | 6.786 | 11.216 | 4.772 | 0.000 | 10.196 | 2.046 |
| pec-4-survey-short-divide-0 | 19.850 | 4.041 | 8.986 | 4.600 | 0.000 | 15.580 | 4.672 |
| skin-4-survey-plain-original-0 | 33.474 | 11.852 | 22.342 | 5.745 | 0.477 | 10.628 | 21.871 |
| skin-4-survey-maps-original-0 | 34.684 | 14.520 | 24.463 | 9.411 | 0.575 | 8.700 | 13.604 |
| skin-4-survey-orbits-original-0 | 43.096 | 12.789 | 41.221 | 10.979 | 0.792 | 23.823 | 46.782 |
| skin-4-survey-twins-original-0 | 33.544 | 11.082 | 32.608 | 7.790 | 1.225 | 26.271 | 33.487 |
| skin-4-survey-cluster-original-0 | 31.705 | 8.375 | 27.578 | 8.962 | 0.775 | 12.728 | 16.096 |
| skin-4-survey-combined-joint-0 | 26.479 | 8.056 | 18.341 | 6.805 | 0.386 | 6.896 | 16.905 |
| skin-4-survey-short-joint-0 | 23.864 | 8.143 | 17.228 | 7.932 | 1.460 | 20.311 | 36.696 |
| skin-4-survey-combined-signed-0 | 29.015 | 9.106 | 24.173 | 7.314 | 0.813 | 25.054 | 34.348 |
| pec-4-survey-combined-joint-0 | 21.556 | 6.527 | 15.377 | 7.062 | 0.000 | 16.329 | 2.163 |
| pec-3-standard-combined-divide-0 | 39.637 | 12.258 | 24.279 | 5.233 | 0.000 | 20.010 | 3.862 |
| pec-3-standard-plain-original-0 | 29.988 | 5.712 | 11.752 | 3.300 | 0.000 | 9.474 | 1.554 |
| skin-4-survey-ordered-joint-0 | 26.185 | 9.528 | 22.674 | 7.630 | 0.706 | 7.532 | 13.871 |
| skin-4-survey-mates-joint-0 | 28.812 | 9.558 | 23.953 | 7.737 | 0.696 | 21.911 | 25.239 |
| skin-4-survey-self-joint-0 | 30.023 | 9.332 | 23.983 | 11.029 | 0.622 | 11.279 | 18.435 |
| skin-4-survey-paired-joint-0 | 31.950 | 15.226 | 24.331 | 12.704 | 0.833 | 19.807 | 38.968 |
| skin-4-survey-energy-joint-0 | 37.979 | 19.758 | 33.750 | 15.156 | 1.011 | 16.520 | 36.782 |

## Work and changes from plain

Maps counts selector calls, including cache hits. Pairs gives the rectangles using signed reuse divided by those using the new projection. Saved entries covers direct rectangles only and charges supplementary source partners. The last three columns compare to plain, with absolute meters for the largest complex change in any channel.

| Label | Source maps | Test maps | Pairs | Saved entries | Band dB | Weak dB | Max m |
|:---|---:|---:|---:|---:|---:|---:|---:|
| pec-4-survey-plain-original-0 | 0 | 0 | 0/0 | 0.000% | 0 | 0 | 0 |
| pec-4-survey-maps-original-0 | 40 | 160 | 0/0 | 0.000% | 0 | 0 | 0 |
| pec-4-survey-orbits-original-0 | 40 | 160 | 0/24 | 0.000% | 0 | 0 | 0 |
| pec-4-survey-combined-divide-0 | 40 | 160 | 0/24 | 0.000% | 0.00010533 | 0.00055926 | 6.36e-07 |
| pec-4-survey-short-divide-0 | 40 | 160 | 0/24 | 0.000% | 0.00010533 | 0.00055926 | 6.36e-07 |
| skin-4-survey-plain-original-0 | 0 | 0 | 0/0 | 0.000% | 0 | 0 | 0 |
| skin-4-survey-maps-original-0 | 65 | 324 | 0/0 | 0.000% | 0 | 0 | 0 |
| skin-4-survey-orbits-original-0 | 65 | 324 | 0/36 | 0.000% | 0 | 0 | 0 |
| skin-4-survey-twins-original-0 | 60 | 304 | 20/36 | 34.871% | 0 | 0 | 0 |
| skin-4-survey-cluster-original-0 | 60 | 304 | 20/36 | 34.871% | 0 | 0 | 0 |
| skin-4-survey-combined-joint-0 | 60 | 304 | 20/36 | 34.871% | 6.01e-05 | 0.00033714 | 1.101e-07 |
| skin-4-survey-short-joint-0 | 60 | 304 | 20/36 | 34.871% | 0.00016054 | 0.0021316 | 4.179e-07 |
| skin-4-survey-combined-signed-0 | 60 | 304 | 20/36 | 34.871% | 0 | 0 | 0 |
| pec-4-survey-combined-joint-0 | 40 | 160 | 0/24 | 0.000% | 0.00014815 | 0.00067891 | 9.347e-07 |
| pec-3-standard-combined-divide-0 | 94 | 374 | 0/64 | 0.000% | 0.0002425 | 0.0010966 | 9.027e-07 |
| pec-3-standard-plain-original-0 | 0 | 0 | 0/0 | 0.000% | 0 | 0 | 0 |
| skin-4-survey-ordered-joint-0 | 60 | 304 | 20/36 | 34.964% | 0.0004553 | 0.0038742 | 1.22e-06 |
| skin-4-survey-mates-joint-0 | 60 | 304 | 20/36 | 34.964% | 0.00042936 | 0.003274 | 1.149e-06 |
| skin-4-survey-self-joint-0 | 60 | 304 | 20/36 | 34.964% | 0.00073063 | 0.0029545 | 1.322e-06 |
| skin-4-survey-paired-joint-0 | 60 | 304 | 20/36 | 34.964% | 0.00066058 | 0.0032277 | 1.539e-06 |
| skin-4-survey-energy-joint-0 | 60 | 304 | 20/36 | 34.964% | 0.0005289 | 0.0029659 | 1.842e-06 |

## Sharing direct off-diagonal ranges between symmetry sectors

All these cases start with Combined. Ordered then changes the permutation to align electric and magnetic currents and cuts between pairs. Mates reuses a range between two sectors related by a signed permutation. Self rotates the paired rows of one sector into sums and differences. Paired tries both. Energy sorts the smooth right-factor rows by energy before the coarse inverse chooses a prefix. The accurate operator retains all rows. Only direct rectangles, including expanded intervals, use this trial. See the [matrix checks](PARITY.md).

Held counts rank or workspace skips. Locked counts exceptional rows stored directly. Width includes them. Bound is the largest estimated relative approximation error among accepted trials before disk encoding. Time the layout and attempted compressions separately. The latter includes writing accepted pieces. The total cost, including failed attempts, remaining strips and effects on later factors, is above.

| Label | Pairs | Tried | Used | Held | Locked | Width | Bound | Layout s | Trial s |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| skin-4-survey-ordered-joint-0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.063 | 0.000 |
| skin-4-survey-mates-joint-0 | 2 | 40 | 28 | 0 | 688 | 11166 | 1.24e-05 | 0.068 | 6.879 |
| skin-4-survey-self-joint-0 | 1 | 20 | 13 | 0 | 312 | 5143 | 1.184e-05 | 0.094 | 4.999 |
| skin-4-survey-paired-joint-0 | 3 | 60 | 41 | 0 | 1000 | 16309 | 1.24e-05 | 0.075 | 11.993 |
| skin-4-survey-energy-joint-0 | 3 | 60 | 41 | 0 | 1000 | 16309 | 1.24e-05 | 0.131 | 17.914 |

## Alerts

* pec-4-survey-plain-original-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-4-survey-maps-original-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-4-survey-orbits-original-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-4-survey-combined-divide-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-4-survey-short-divide-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-plain-original-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-maps-original-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-orbits-original-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-twins-original-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-cluster-original-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-combined-joint-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-short-joint-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-combined-signed-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* pec-4-survey-combined-joint-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-ordered-joint-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-mates-joint-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-self-joint-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-paired-joint-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-4-survey-energy-joint-0. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh

## Repeat

Use solver and experiment code at `057694d`, Zig 0.13.0 and the full Git checkout. This revision predates integrating the new selectors and projections. The isolated pair experiment reads the earlier kernel version in [SCATTER](SCATTER.md). Omit `--collect` from the last command for an offline replay.

~~~bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.pair_kernel
(
  python -m checks.combined pec plain --ghz 4 --quality survey --kernel original --tile 0 || exit
  python -m checks.combined pec maps --ghz 4 --quality survey --kernel original --tile 0 || exit
  python -m checks.combined pec orbits --ghz 4 --quality survey --kernel original --tile 0 || exit
  python -m checks.combined pec combined --ghz 4 --quality survey --kernel divide --tile 0 || exit
  python -m checks.combined pec short --ghz 4 --quality survey --kernel divide --tile 0 || exit
  python -m checks.combined skin plain --ghz 4 --quality survey --kernel original --tile 0 || exit
  python -m checks.combined skin maps --ghz 4 --quality survey --kernel original --tile 0 || exit
  python -m checks.combined skin orbits --ghz 4 --quality survey --kernel original --tile 0 || exit
  python -m checks.combined skin twins --ghz 4 --quality survey --kernel original --tile 0 || exit
  python -m checks.combined skin cluster --ghz 4 --quality survey --kernel original --tile 0 || exit
  python -m checks.combined skin combined --ghz 4 --quality survey --kernel joint --tile 0 || exit
  python -m checks.combined skin short --ghz 4 --quality survey --kernel joint --tile 0 || exit
  python -m checks.combined skin combined --ghz 4 --quality survey --kernel signed --tile 0 || exit
  python -m checks.combined pec combined --ghz 4 --quality survey --kernel joint --tile 0 || exit
  python -m checks.combined pec combined --ghz 3 --quality standard --kernel divide --tile 0 || exit
  python -m checks.combined pec plain --ghz 3 --quality standard --kernel original --tile 0 || exit
  python -m checks.combined skin ordered --ghz 4 --quality survey --kernel joint --tile 0 || exit
  python -m checks.combined skin mates --ghz 4 --quality survey --kernel joint --tile 0 || exit
  python -m checks.combined skin self --ghz 4 --quality survey --kernel joint --tile 0 || exit
  python -m checks.combined skin paired --ghz 4 --quality survey --kernel joint --tile 0 || exit
  python -m checks.combined skin energy --ghz 4 --quality survey --kernel joint --tile 0 || exit
) >results/combined.jsonl
python -m checks.combined_report --collect
~~~
