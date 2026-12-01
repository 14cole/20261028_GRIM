# Measured assembly headroom on two fixed meshes

Tested GHOST main `3087561cce9d973041e9145ed979a31b2dcb0fe1` on Linux x86-64. The evidence covers a mixed-material, branching airfoil at 2 GHz (638 panels in its P2 Compressed solve, 1,966 unknowns) and five staggered lossy dielectric strips at 2 GHz (P1 Dense, 210 panels, 420 unknowns). Each fresh process solves 180 monostatic angles in both polarizations using one CPU thread per numerical library. The airfoil spans −90° to 89° and the strips span 0° to 358°. Each comparison holds its mesh fixed and passes the solver's discrete-system quality gates. These tests measure changes to assembly at fixed resolution; they do not certify discretization error. No inter-job cache is involved.

## 1. Fused real near-panel Green function and derivative

The production near evaluator takes four SciPy Bessel functions for positive real wavenumbers when both channels are needed. The research implementation shares one natural logarithm and two convergent power series between the Green function and its radial derivative, evaluating directly into both complex output buffers. Eligibility is checked inside the native loop. Arrays with any argument outside `0 < kr <= 4`, lossy media and unsupported arrays use the shipping evaluator. Main's existing tabulated native far kernel stays active in both versions.

Against SciPy on 70,012 arguments, errors were at most 3.38e-15 (Green function) and 2.98e-15 (derivative) relative to the complex channel. A separate 60-digit mpmath comparison on 41 arguments gave 9.58e-16 and 9.21e-16. The points include the branch thresholds and Bessel zero neighborhoods. Across whole jobs, the largest discrepancies in TE/TM, normalized by the full complex channel peak, were 9.31e-16/7.93e-16 on the airfoil and 1.59e-13/1.54e-13 on the strips. Numerical equality between runs is checked on arrays in angle order.

| First three timed processes per variant | Main wall, seconds | Trial wall, seconds | Main/trial median RSS, MiB |
|---|---:|---:|---:|
| Airfoil P2 Compressed | 12.09, 11.84, 12.22 | 12.97, 12.36, 12.47 | 210.0 / 209.2 |
| Strips P1 Dense | 45.72, 25.53, 37.07 | 27.20, 24.47, 41.42 | 99.9 / 100.9 |

The kernel handles 4.812 million eligible points on the airfoil and 7.354 million on the strips. Isolated source-side profiling measured 0.354 to 0.123 CPU s on the airfoil and 0.948 to 0.304 CPU s on the strips. The initial diagnostic baseline includes a post-eligibility array scan when timing the kernel; independent profiles in the far-order study exclude the scan. The scan-excluded baseline measured 0.306 CPU s of 17.17 s on the P2 airfoil and 0.713 CPU s of 29.55 s on the strips. On the strips both versions make exactly the same 253 eligible calls on the same count of points and 136 other calls on 6.470 million points. Main and candidate profiles spent 41.7 and 39.7 CPU s in total on that case. These numbers do not support attributing the apparent difference of 9.9 s between the first three whole-strip medians to the kernel. The third paired run reversed direction; the instrumented complete strip solve was also marginally slower in wall time with the prototype. Two additional fresh pairs reduced the five-run medians to 25.81 s main and 24.47 s trial (5.2% lower). The per-run ranges still overlap, the timing difference exceeds the isolated kernel saving, and the airfoil has no similar gain. The median strip peak RSS was 99.9 and 101.0 MiB. The specialization did not meet the 10% full-job bar on either fixture.

## 2. Choosing a far quadrature order per pair within a tile

The production integrator already lowers its Gauss order using a calibrated table that depends on `|k|L`, separation relative to panel length, basis degree and attenuation. It uses the worst admissible pair separation and the longest element of the whole tile for one call. The W operator also enforces its separate calibrated floor. We recorded every successful native `far_block` call and counted the quadrature nodes that would be required if each pair used the same existing tables on its own geometry. The field was computed by unmodified shipping quadrature throughout. This count covers that native call path and excludes any compressed coefficient-query paths using other entry points.

| Fixture | Native far calls | Panel pairs evaluated | Current nodes | Individual-rule nodes | Measured far CPU s | Modeled savings in s |
|---|---:|---:|---:|---:|---:|---:|
| Airfoil P1 Compressed | 17 | 234,128 | 13,367,276 | 11,632,231 | 0.720 | 0.067 |
| Airfoil P2 Compressed | 405 | 422,570 | 29,320,447 | 29,094,713 | 1.530 | 0.011 |
| Strips P1 Dense | 2 | 63,552 | 3,114,048 | 2,310,100 | 0.187 | 0.050 |

The modeled saving prorates each call's observed CPU time by the fraction of its quadrature nodes removed. It assumes free grouping, linear scaling with node count and equal price per node, so it is neither a measured speedup nor a rigorous bound. On the P1/P2 airfoil it is about 0.93% and 0.06% of the 7.28 s and 17.61 s instrumented jobs respectively. On the strip job it is 0.17% of 29.88 s. On P2 most affected calls retain the same calibrated order. Keep tile-level selection on these fixtures. Other larger geometries can have a different distribution.

## Reproduce

From this study directory, with an export containing the shipped Linux shared libraries and the repository's `airfoil.geo`:

```bash
export GRIM_ROOT=/path/to/3087561
export AIRFOIL="$GRIM_ROOT/airfoil.geo"
export TEST_CPU=1          # choose one permitted Linux core
python gen_coeff.py
gcc -std=c99 -O3 -ffp-contract=off -fPIC -shared series.c -lm -o work/kernel.so
python validate.py > results/validate.json
bash runs.sh
bash far_runs.sh
bash strip_confirm.sh
python score_jobs.py
```

The compact evidence includes every numeric result, one representative literal strip geometry and the self-contained generator that produced each identical strip input. The scripts skip completed jobs. To run afresh, move the supplied results directory aside and create an empty results directory first. `HOST.json` records the environment. A literal strip input, raw complex fields, flags, resource measurements and residuals are alongside the JSON summaries in `results/`. The baseline runs use the shipping solver and libraries. Recompiling the small C experiment is required for the candidate. The strip driver is from the earlier PR 11 five-strip exercise and the airfoil driver is from the earlier fixed-mesh airfoil exercise. Peak RSS on Linux is the process high-water mark. Windows, a physical 32 GB desktop, Automatic mesh search, multiple worker threads and general speed or accuracy across arbitrary geometry were not measured here.
