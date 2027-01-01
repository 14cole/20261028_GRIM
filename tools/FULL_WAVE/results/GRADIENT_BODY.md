# Through-thickness enrichment on a sharp point

Run the [slanted layer choices](GRADIENT.md) on a [bicone](BEVEL.md). The core has radius 96 mm and slope 0.1. Extend two 2 mm layers from the opposite faces to their intersection. Both faces belong to one coating with εᵣ = 2.72 − 0.08j and μᵣ = 1.15 − 0.02j. Allow a miter up to 12 times the intended thickness. Compare with the circular GHOST P64 control for the actual long point. GHOST P32 to P64 changes are in the bicone report.

The label after each method counts intervals. Surface uses transmission, linear uses the ordinary prism space. Gradient, normal and quadratic are diagnostic alternatives only. Every completed 3-D solve used dense double precision and all incident directions. The two-interval ordinary wedge costs the same number of unknowns as the single quadratic wedge. The inputs, original fields, diagnostics and alerts are retained below. The new tilt check arrived after these material runs. The long miter already triggered a warning.

Linux x64 on AMD EPYC 9V74 80-Core Processor. Separate processes with one native worker and one BLAS thread at low priority on a shared four-core quota. Wall and CPU seconds include remeshing and field solution. MiB is process peak RSS. 1.7 GHz, azimuth 0°, elevations +90° to −90° in 1° steps. Split VV and HH at 40 dB below their joint control peak. Give the largest absolute complex discrepancy as a percentage of peak and the maximum spurious VH or HV relative to the same peak. These cross channels should vanish. See [every discrepancy over 1 dB](gradient_misses.csv).

## Magnetic dielectric layer

Pilot and sharp use survey settings with 24 and 72 input sides, respectively. Both hit the wavelength limit. Fine retains the 72-sided input and uses fine quality with a 4,800 minimum setting.

| Case | Model | DOF | Wall s | CPU s | MiB | Residual | Main | ≤1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF % | Cross |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pilot | surface | 2,160 | 3.682 | 3.515 | 89.5 | 5.25e-15 | 333 | 75.375% | 12 | 8.5306 | 29 | 2 | 31.487 | 4.184 | 4.481e-17 |
| pilot | linear1 | 1,682 | 1.370 | 0.841 | 84.9 | 3.003e-14 | 333 | 29.429% | 90 | 23.936 | 29 | 2 | 51.846 | 21.833 | 3.564e-17 |
| pilot | gradient1 | 1,924 | 2.695 | 1.290 | 87.0 | 4.355e-14 | 333 | 27.628% | 90 | 22.622 | 29 | 18 | 50.452 | 20.72 | 3.501e-17 |
| pilot | normal1 | 1,924 | 1.264 | 1.038 | 87.0 | 5.604e-14 | 333 | 30.631% | 96 | 24.068 | 29 | 25 | 51.979 | 20.395 | 3.665e-17 |
| pilot | quadratic1 | 2,644 | 1.527 | 1.522 | 94.6 | 4.809e-14 | 333 | 27.628% | 115 | 24.559 | 29 | 8 | 52.514 | 21.975 | 3.332e-17 |
| pilot | linear2 | 2,644 | 4.058 | 1.501 | 92.8 | 8.132e-14 | 333 | 27.027% | 102 | 24.225 | 29 | 10 | 52.159 | 18.915 | 3.401e-17 |
| pilot | gradient2 | 3,128 | 2.552 | 1.871 | 100.3 | 9.828e-14 | 333 | 27.628% | 102 | 23.667 | 29 | 16 | 51.571 | 18.454 | 3.399e-17 |
| pilot | quadratic2 | 4,568 | 2.929 | 1.875 | 125.6 | 1.046e-13 | 333 | 28.228% | 115 | 24.602 | 29 | 8 | 52.56 | 22.483 | 3.318e-17 |
| sharp | surface | 1,944 | 4.923 | 4.162 | 87.2 | 5.361e-15 | 333 | 96.396% | 4 | 5.6182 | 29 | 2 | 31.659 | 3.362 | 4.473e-17 |
| sharp | linear1 | 1,514 | 1.696 | 1.279 | 83.9 | 2.754e-14 | 333 | 25.826% | 94 | 24.109 | 29 | 2 | 52.034 | 22.704 | 3.841e-17 |
| sharp | gradient1 | 1,732 | 2.146 | 1.592 | 85.3 | 3.021e-14 | 333 | 30.030% | 80 | 22.857 | 29 | 12 | 50.717 | 21.552 | 3.747e-17 |
| sharp | normal1 | 1,732 | 1.235 | 1.053 | 85.2 | 4.556e-14 | 333 | 23.423% | 98 | 24.171 | 29 | 27 | 52.095 | 21.032 | 3.765e-17 |
| sharp | quadratic1 | 2,380 | 1.847 | 1.159 | 90.8 | 5.006e-14 | 333 | 26.426% | 117 | 24.744 | 29 | 2 | 52.716 | 20.008 | 3.912e-17 |
| sharp | linear2 | 2,380 | 1.705 | 1.522 | 90.2 | 6.434e-14 | 333 | 27.027% | 106 | 24.411 | 29 | 2 | 52.361 | 19.805 | 3.878e-17 |
| sharp | gradient2 | 2,816 | 3.928 | 2.127 | 96.1 | 9.23e-14 | 333 | 29.429% | 96 | 23.898 | 29 | 2 | 51.825 | 19.339 | 3.845e-17 |
| sharp | quadratic2 | 4,112 | 4.021 | 1.669 | 115.5 | 8.952e-14 | 333 | 27.628% | 117 | 24.758 | 29 | 2 | 52.731 | 20.37 | 3.919e-17 |
| sharp | linear4 | 4,112 | 2.350 | 1.920 | 115.1 | 1.016e-13 | 333 | 27.628% | 117 | 24.643 | 29 | 2 | 52.609 | 19.487 | 3.906e-17 |
| fine | surface | 9,792 | 60.330 | 41.740 | 300.4 | 5.687e-15 | 333 | 96.396% | 4 | 3.2294 | 29 | 2 | 22.811 | 1.3496 | 2.49e-17 |
| fine | linear1 | 7,618 | 20.106 | 11.987 | 203.6 | 3.159e-13 | 333 | 27.628% | 98 | 24.359 | 29 | 2 | 52.303 | 21.371 | 2.066e-17 |
| fine | gradient1 | 8,708 | 22.761 | 11.363 | 246.2 | 4.481e-13 | 333 | 36.336% | 54 | 16.41 | 29 | 8 | 43.516 | 16.25 | 2.056e-17 |
| fine | normal1 | 8,708 | 10.655 | 8.381 | 243.4 | 4.152e-13 | 333 | 37.838% | 90 | 23.284 | 29 | 19 | 51.127 | 17.061 | 1.984e-17 |
| fine | quadratic1 | 11,972 | 20.659 | 12.390 | 354.9 | 5.455e-13 | 333 | 48.048% | 97 | 21.735 | 29 | 2 | 49.434 | 13.957 | 2.265e-17 |
| fine | linear2 | 11,972 | 18.068 | 12.782 | 356.1 | 3.35e-13 | 333 | 34.234% | 107 | 23.386 | 29 | 2 | 51.232 | 16.451 | 2.187e-17 |
| fine | gradient2 | 14,152 | 12.629 | 11.140 | 421.2 | 3.809e-13 | 333 | 48.649% | 60 | 18.711 | 29 | 2 | 46.127 | 12.482 | 2.175e-17 |
| fine | quadratic2 | 20,680 | 35.618 | 21.095 | 666.7 | 4.346e-13 | 333 | 49.249% | 95 | 21.497 | 29 | 2 | 49.177 | 13.89 | 2.297e-17 |

## Air inside the same pair of surfaces

Air between the metal and the outermost surface should contribute no scattering. To test the field spaces, keep the two meshes produced with the original material and change its constitutive data at assembly. Check equality of the ordered triangle coordinates by their recorded digest. An ordinary job removes the redundant boundary. Bare denotes a separate solve with only the input PEC. The cone slopes are 0.1 for point, 0.4 for blunt and 1 for wide. Each GHOST run uses only the circular PEC meridian. P64 compared with itself gives zero. All use 72 input sides and survey quality with a minimum setting of 1,000 for the 3-D solvers.

| Case | Model | DOF | Wall s | CPU s | MiB | Residual | Main | ≤1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF % | Cross |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| point | ghost32 | – | 12.326 | 10.742 | 183.7 | – | 341 | 100.000% | 0 | 0.060685 | 21 | 0 | 0.010718 | 0.03101 | – |
| point | ghost64 | – | 24.450 | 19.870 | 216.4 | – | 341 | 100.000% | 0 | 0 | 21 | 0 | 0 | 0 | – |
| point | bare | 1,320 | 1.527 | 0.751 | 84.5 | 8.77e-15 | 341 | 83.284% | 0 | 2.734 | 21 | 0 | 0.098784 | 1.5513 | 1.499e-17 |
| point | surface | 1,944 | 3.863 | 3.820 | 87.5 | 4.382e-15 | 341 | 82.991% | 26 | 7.0083 | 21 | 0 | 0.49753 | 3.3034 | 4.178e-17 |
| point | linear1 | 1,514 | 2.633 | 1.510 | 83.6 | 4.912e-14 | 341 | 26.979% | 125 | 16.843 | 21 | 14 | 8.8754 | 21.559 | 3.604e-17 |
| point | gradient1 | 1,732 | 2.269 | 1.502 | 84.9 | 4.774e-14 | 341 | 35.191% | 113 | 14.467 | 21 | 12 | 5.9871 | 19.659 | 3.498e-17 |
| point | quadratic1 | 2,380 | 1.305 | 0.888 | 91.4 | 6.194e-14 | 341 | 29.912% | 127 | 16.097 | 21 | 12 | 7.5229 | 16.73 | 3.697e-17 |
| point | linear2 | 2,380 | 1.601 | 1.291 | 90.9 | 9.365e-14 | 341 | 29.326% | 123 | 16.194 | 21 | 14 | 7.8805 | 18.411 | 3.65e-17 |
| blunt | ghost32 | – | 12.392 | 8.662 | 138.6 | – | 362 | 100.000% | 0 | 0.026155 | 0 | 0 | 0 | 0.016182 | – |
| blunt | ghost64 | – | 19.066 | 14.264 | 227.9 | – | 362 | 100.000% | 0 | 0 | 0 | 0 | 0 | 0 | – |
| blunt | bare | 1,320 | 1.308 | 1.033 | 84.0 | 6.873e-15 | 362 | 87.017% | 0 | 1.8669 | 0 | 0 | 0 | 1.3593 | 1.425e-17 |
| blunt | surface | 1,944 | 7.926 | 4.614 | 87.0 | 5.672e-15 | 362 | 88.122% | 6 | 3.6433 | 0 | 0 | 0 | 1.7449 | 2.702e-17 |
| blunt | linear1 | 1,514 | 2.726 | 0.851 | 84.8 | 1.441e-14 | 362 | 80.387% | 47 | 6.7533 | 0 | 0 | 0 | 4.4362 | 2.903e-17 |
| blunt | gradient1 | 1,732 | 2.546 | 1.134 | 84.4 | 1.459e-14 | 362 | 80.939% | 44 | 6.4829 | 0 | 0 | 0 | 4.3189 | 2.902e-17 |
| blunt | quadratic1 | 2,380 | 1.994 | 1.605 | 91.2 | 2.039e-14 | 362 | 80.939% | 47 | 6.5605 | 0 | 0 | 0 | 4.2704 | 2.899e-17 |
| blunt | linear2 | 2,380 | 3.203 | 1.550 | 91.7 | 3.626e-14 | 362 | 80.939% | 47 | 6.6078 | 0 | 0 | 0 | 4.312 | 2.9e-17 |
| wide | ghost32 | – | 12.886 | 8.381 | 168.9 | – | 362 | 100.000% | 0 | 0.019063 | 0 | 0 | 0 | 0.066896 | – |
| wide | ghost64 | – | 21.413 | 17.194 | 292.5 | – | 362 | 100.000% | 0 | 0 | 0 | 0 | 0 | 0 | – |
| wide | bare | 1,248 | 2.079 | 0.550 | 83.2 | 2.41e-15 | 362 | 100.000% | 0 | 0.28269 | 0 | 0 | 0 | 1.8798 | 3.478e-17 |
| wide | surface | 2,664 | 3.750 | 3.292 | 95.5 | 3.538e-15 | 362 | 100.000% | 0 | 0.23865 | 0 | 0 | 0 | 1.3506 | 4.224e-17 |
| wide | linear1 | 2,074 | 3.242 | 1.197 | 89.0 | 8.293e-15 | 362 | 100.000% | 0 | 0.069388 | 0 | 0 | 0 | 1.0745 | 3.994e-17 |
| wide | gradient1 | 2,372 | 1.226 | 1.158 | 92.9 | 1.08e-14 | 362 | 100.000% | 0 | 0.066311 | 0 | 0 | 0 | 1.0077 | 3.991e-17 |
| wide | quadratic1 | 3,260 | 7.609 | 2.159 | 102.1 | 1.152e-14 | 362 | 100.000% | 0 | 0.065818 | 0 | 0 | 0 | 1.0049 | 3.99e-17 |
| wide | linear2 | 3,260 | 1.217 | 1.208 | 100.9 | 1.925e-14 | 362 | 100.000% | 0 | 0.066703 | 0 | 0 | 0 | 1.0221 | 3.991e-17 |

## Decision

The periodic layer results do not transfer to a sharp miter. On the fine input a single gradient interval improves the largest error but still misses badly. Even the surface calculation needs a different treatment at the rim. The air test excludes dielectric contrast as a necessary cause of failure. Remaining differences include tangential resolution, exterior integral traces, singular fields and cell distortion. Keep the additional fields out of the user-facing solver. Do not rely on small linear residuals to justify a long offset.

## Misses over 3 dB on runs without alerts

* blunt surface. 6 in band, 0 below the floor.
* blunt linear1. 47 in band, 0 below the floor.
* blunt gradient1. 44 in band, 0 below the floor.
* blunt quadratic1. 47 in band, 0 below the floor.
* blunt linear2. 47 in band, 0 below the floor.

## Reproduce

Use the saved [pointed control](BEVEL.md). Inputs and outputs include [gradient_pilot](gradient_pilot.jsonl), [gradient_sharp](gradient_sharp.jsonl), [gradient_fine](gradient_fine.jsonl), [air_prism](air_prism.jsonl). The last command needs only the archived files.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for q in "surface 0" "linear 1" "gradient 1" "normal 1" "quadratic 1" "linear 2" "gradient 2" "quadratic 2"; do
  nice -n 19 python -m checks.gradient_trial point $q --sides 24 --minimum 150 --quality survey || exit
done >results/gradient_pilot.jsonl
for q in "surface 0" "linear 1" "gradient 1" "normal 1" "quadratic 1" "linear 2" "gradient 2" "quadratic 2" "linear 4"; do
  nice -n 19 python -m checks.gradient_trial point $q --sides 72 --minimum 1000 --quality survey || exit
done >results/gradient_sharp.jsonl
for q in "surface 0" "linear 1" "gradient 1" "normal 1" "quadratic 1" "linear 2" "gradient 2" "quadratic 2"; do
  nice -n 19 python -m checks.gradient_trial point $q --sides 72 --minimum 4800 --quality fine || exit
done >results/gradient_fine.jsonl
for a in point blunt wide; do
  for q in "ghost 32" "ghost 64" "bare 0" "surface 0" "linear 1" "gradient 1" "quadratic 1" "linear 2"; do
    nice -n 19 python -m checks.air_prism "$a" $q || exit
  done
done >results/air_prism.jsonl
python -m checks.gradient_body_report
~~~
