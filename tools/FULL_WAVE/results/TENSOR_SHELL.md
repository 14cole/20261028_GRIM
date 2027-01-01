# Anisotropic coatings with an exact exterior field

Start with a conducting sphere of radius 100 mm and a scalar layer with relative ε = 2.72 − 0.08i and μ = 1.15 − 0.02i in virtual space. The [change of coordinates](../METHOD.md#spatial-tensors-on-the-fitted-layer) leaves the air unchanged. It maps the *physical* 100 mm core to a virtual radius b − s d for physical outer radius b and thickness d. The dimensionless rotation shear is t. The transformed electric and magnetic laws are evaluated at prism quadrature points in world axes. The center is (0.031, -0.013, 0.023) m. Recompute the exact four complex fields from the [supplied coefficients](../orchestration/reviews/UPD-264/exact.py).

| Profile | GHz | d mm | s | t | Virtual core mm |
|:---|---:|---:|---:|---:|---:|
| plain | 1.5 | 2 | 1 | 0 | 100 |
| short | 1.5 | 2 | 0.55 | 0 | 100.9 |
| long | 1.5 | 2 | 1.85 | 0 | 98.3 |
| spin | 1.5 | 2 | 1 | 0.68 | 100 |
| mix | 0.87 | 6 | 1.3 | -0.58 | 98.2 |
| band | 1.96 | 3 | 0.74 | 0.47 | 100.78 |

## Two tests of the material matrix

L1 and L2 fix the angular triangulation at one or two uniform subdivisions of the icosahedron and preserve enclosed volume by a common radial scale. A sparse LU eliminates the private edges. Substitute back into the uncondensed equations. Survey and standard use the public solver on a third subdivision with no volume adjustment. Construct offsets, remesh and retain private edges in the linear system. The number before M or B is the number of intervals in depth. M is four monostatic directions. B is 168 bistatic directions with the transmitter at 23° azimuth and 17° elevation. See [direction arrays](../checks/tensor_cases.py).

Linux x64 on AMD EPYC 9V74 80-Core Processor, one worker at reduced priority sharing a four-core quota with a larger job. Wall time includes mesh and reference construction. CPU time is process time without descheduling. MiB is peak process RSS. A dash in sectors means the direct Schur experiment.

| Trial | Unknowns | Sectors | Wall s | CPU s | MiB | Residual | Quadrature sites |
|:---|---:|---:|---:|---:|---:|---:|---:|
| plain-L1-1-B | 282 | – | 3.00 | 2.50 | 74.1 | 4.265e-15 | 1,440 |
| plain-L2-1-B | 1,122 | – | 17.02 | 9.41 | 124.0 | 8.569e-15 | 5,760 |
| plain-L2-2-B | 1,764 | – | 19.76 | 11.49 | 125.2 | 1.045e-14 | 11,520 |
| plain-L2-1-M | 1,122 | – | 17.33 | 9.64 | 119.6 | 8.771e-15 | 5,760 |
| short-L1-1-B | 282 | – | 5.45 | 2.43 | 73.8 | 4.011e-15 | 1,440 |
| short-L2-1-B | 1,122 | – | 17.71 | 10.14 | 124.3 | 9.38e-15 | 5,760 |
| short-L2-2-B | 1,764 | – | 16.06 | 11.19 | 125.5 | 1.065e-14 | 11,520 |
| short-L2-1-M | 1,122 | – | 18.12 | 10.46 | 120.2 | 1.009e-14 | 5,760 |
| long-L1-1-B | 282 | – | 6.75 | 3.11 | 74.1 | 4.665e-15 | 1,440 |
| long-L2-1-B | 1,122 | – | 32.70 | 11.90 | 124.3 | 8.78e-15 | 5,760 |
| long-L2-2-B | 1,764 | – | 47.78 | 12.08 | 125.6 | 1.001e-14 | 11,520 |
| long-L2-1-M | 1,122 | – | 36.04 | 12.77 | 119.6 | 8.822e-15 | 5,760 |
| spin-L1-1-B | 282 | – | 3.41 | 2.69 | 74.2 | 5.014e-15 | 1,440 |
| spin-L2-1-B | 1,122 | – | 115.79 | 14.92 | 124.0 | 9.594e-15 | 5,760 |
| spin-L2-2-B | 1,764 | – | 37.80 | 9.74 | 125.6 | 9.99e-15 | 11,520 |
| spin-L2-1-M | 1,122 | – | 25.79 | 9.92 | 119.3 | 1.085e-14 | 5,760 |
| mix-L1-1-B | 282 | – | 4.66 | 2.93 | 73.7 | 4.099e-15 | 1,440 |
| mix-L2-1-B | 1,122 | – | 14.97 | 8.64 | 123.8 | 6.527e-15 | 5,760 |
| mix-L2-2-B | 1,764 | – | 15.76 | 9.75 | 125.4 | 7.786e-15 | 11,520 |
| mix-L2-1-M | 1,122 | – | 23.83 | 11.70 | 119.4 | 6.889e-15 | 5,760 |
| band-L1-1-B | 282 | – | 4.84 | 2.79 | 73.9 | 3.169e-15 | 1,440 |
| band-L2-1-B | 1,122 | – | 21.58 | 12.24 | 124.1 | 1.034e-14 | 5,760 |
| band-L2-2-B | 1,764 | – | 13.86 | 10.32 | 125.5 | 1.112e-14 | 11,520 |
| band-L2-1-M | 1,122 | – | 21.14 | 11.39 | 119.5 | 9.759e-15 | 5,760 |
| short-survey-1-B | 6,218 | 8 | 10.13 | 6.12 | 238.1 | 1.74e-14 | 31,968 |
| spin-survey-1-B | 7,170 | 1 | 225.70 | 50.94 | 1301.7 | 1.941e-10 | 36,864 |
| plain-survey-1-B | 2,186 | 8 | 8.23 | 1.99 | 99.9 | 6.065e-15 | 11,232 |
| long-survey-1-B | 6,218 | 8 | 8.17 | 5.27 | 240.2 | 9.033e-15 | 31,968 |
| mix-survey-1-B | 2,186 | 1 | 8.40 | 5.74 | 202.8 | 1.535e-11 | 11,232 |
| plain-standard-1-B | 4,146 | 8 | 7.29 | 5.46 | 152.3 | 1.025e-14 | 21,312 |
| short-standard-1-B | 10,698 | 8 | 20.10 | 13.61 | 430.7 | 2.408e-14 | 55,008 |
| long-standard-1-B | 10,530 | 8 | 21.21 | 12.35 | 426.8 | 1.983e-14 | 54,144 |
| mix-standard-1-B | 3,978 | 1 | 23.79 | 18.57 | 469.8 | 3.652e-14 | 20,448 |
| band-standard-1-B | 18,258 | 1 | 417.90 | 252.70 | 1621.4 | 7.33e-05 | 93,888 |
| spin-standard-1-B | 12,210 | 1 | 342.72 | 204.12 | 3583.0 | 2.175e-13 | 62,784 |
| long-standard-2-B | 16,548 | 8 | 54.05 | 26.31 | 787.1 | 2.766e-14 | 108,288 |
| long-fine-1-B | 23,690 | 8 | 162.11 | 67.92 | 1385.7 | 3.534e-13 | 121,824 |
| short-standard-2-B | 16,812 | 8 | 28.92 | 17.49 | 808.4 | 1.192e-13 | 110,016 |
| short-fine-1-B | 23,522 | 8 | 205.58 | 63.05 | 1370.3 | 3.026e-13 | 120,960 |
| plain-standard-2-B | 6,516 | 8 | 8.61 | 3.55 | 261.0 | 2.581e-14 | 42,624 |
| plain-fine-1-B | 8,346 | 8 | 19.40 | 14.77 | 345.8 | 2.001e-14 | 42,912 |

## Every channel

Split at −40 dB of peak. For ideal zeros below 10⁻¹² of peak use absolute leakage in meters. ΔF is the largest absolute complex error divided by the peak series amplitude. [Every nonzero miss over 1 dB](tensor_shell_misses.csv).

| Trial | Band | ≤1 dB | >3 | Worst dB | Weak | >3 | Weak dB | Zeros | Leakage m | ΔF |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| plain-L1-1-B | 644 | 91.925% | 5 | 6.2171 | 0 | 0 | 0 | 28 | 0.0021555 | 0.041138 |
| plain-L2-1-B | 644 | 100.000% | 0 | 0.84553 | 0 | 0 | 0 | 28 | 0.00032375 | 0.0090201 |
| plain-L2-2-B | 644 | 100.000% | 0 | 0.84581 | 0 | 0 | 0 | 28 | 0.00032374 | 0.0090258 |
| plain-L2-1-M | 8 | 100.000% | 0 | 0.1231 | 0 | 0 | 0 | 8 | 0.00026031 | 0.015156 |
| short-L1-1-B | 644 | 93.168% | 2 | 4.8113 | 0 | 0 | 0 | 28 | 0.0020959 | 0.032107 |
| short-L2-1-B | 644 | 100.000% | 0 | 0.59459 | 0 | 0 | 0 | 28 | 0.00031314 | 0.0058252 |
| short-L2-2-B | 644 | 100.000% | 0 | 0.59463 | 0 | 0 | 0 | 28 | 0.00031314 | 0.0058261 |
| short-L2-1-M | 8 | 100.000% | 0 | 0.077837 | 0 | 0 | 0 | 8 | 0.00025642 | 0.011658 |
| long-L1-1-B | 640 | 91.250% | 6 | 10.068 | 4 | 4 | 12.975 | 28 | 0.0023051 | 0.057164 |
| long-L2-1-B | 640 | 99.844% | 0 | 1.3844 | 4 | 0 | 1.7094 | 28 | 0.00034146 | 0.014628 |
| long-L2-2-B | 640 | 99.844% | 0 | 1.3872 | 4 | 0 | 1.7138 | 28 | 0.00034133 | 0.014667 |
| long-L2-1-M | 8 | 100.000% | 0 | 0.21401 | 0 | 0 | 0 | 8 | 0.00026618 | 0.025155 |
| spin-L1-1-B | 644 | 92.391% | 5 | 5.6872 | 0 | 0 | 0 | 28 | 0.0022794 | 0.041092 |
| spin-L2-1-B | 644 | 100.000% | 0 | 0.8095 | 0 | 0 | 0 | 28 | 0.00036552 | 0.0090566 |
| spin-L2-2-B | 644 | 100.000% | 0 | 0.81012 | 0 | 0 | 0 | 28 | 0.00036516 | 0.0090537 |
| spin-L2-1-M | 8 | 100.000% | 0 | 0.12276 | 0 | 0 | 0 | 8 | 0.00026108 | 0.01521 |
| mix-L1-1-B | 644 | 99.379% | 0 | 1.3719 | 0 | 0 | 0 | 28 | 0.00047479 | 0.034082 |
| mix-L2-1-B | 644 | 100.000% | 0 | 0.35212 | 0 | 0 | 0 | 28 | 0.00011268 | 0.0079776 |
| mix-L2-2-B | 644 | 100.000% | 0 | 0.35027 | 0 | 0 | 0 | 28 | 0.00010554 | 0.0081898 |
| mix-L2-1-M | 8 | 100.000% | 0 | 0.13127 | 0 | 0 | 0 | 8 | 4.928e-05 | 0.016528 |
| band-L1-1-B | 640 | 79.062% | 23 | 10.675 | 4 | 3 | 10.386 | 28 | 0.0036457 | 0.078437 |
| band-L2-1-B | 640 | 99.375% | 0 | 1.1462 | 4 | 0 | 2.8865 | 28 | 0.00031749 | 0.019862 |
| band-L2-2-B | 640 | 99.375% | 0 | 1.1469 | 4 | 0 | 2.8793 | 28 | 0.00032069 | 0.019853 |
| band-L2-1-M | 8 | 100.000% | 0 | 0.10472 | 0 | 0 | 0 | 8 | 0.00035356 | 0.041562 |
| short-survey-1-B | 644 | 100.000% | 0 | 0.73313 | 0 | 0 | 0 | 28 | 7.0525e-05 | 0.0067906 |
| spin-survey-1-B | 644 | 99.689% | 0 | 1.0709 | 0 | 0 | 0 | 28 | 7.2947e-05 | 0.0071523 |
| plain-survey-1-B | 644 | 99.534% | 0 | 1.21 | 0 | 0 | 0 | 28 | 7.293e-05 | 0.0096841 |
| long-survey-1-B | 640 | 99.688% | 0 | 1.0721 | 4 | 2 | 3.1739 | 28 | 8.1262e-05 | 0.0079048 |
| mix-survey-1-B | 644 | 100.000% | 0 | 0.91336 | 0 | 0 | 0 | 28 | 6.3404e-05 | 0.011813 |
| plain-standard-1-B | 644 | 99.689% | 0 | 1.1443 | 0 | 0 | 0 | 28 | 7.9536e-05 | 0.0077554 |
| short-standard-1-B | 644 | 100.000% | 0 | 0.73058 | 0 | 0 | 0 | 28 | 6.7913e-05 | 0.0068123 |
| long-standard-1-B | 640 | 99.688% | 0 | 1.1713 | 4 | 1 | 3.0436 | 28 | 8.4018e-05 | 0.0075925 |
| mix-standard-1-B | 644 | 100.000% | 0 | 0.79802 | 0 | 0 | 0 | 28 | 4.429e-05 | 0.0097268 |
| band-standard-1-B | 640 | 100.000% | 0 | 0.63215 | 4 | 0 | 2.3212 | 28 | 6.1088e-05 | 0.0075223 |
| spin-standard-1-B | 644 | 99.689% | 0 | 1.0538 | 0 | 0 | 0 | 28 | 7.0458e-05 | 0.0069811 |
| long-standard-2-B | 640 | 99.688% | 0 | 1.1704 | 4 | 2 | 3.051 | 28 | 8.407e-05 | 0.007613 |
| long-fine-1-B | 640 | 99.688% | 0 | 1.1789 | 4 | 0 | 2.8682 | 28 | 7.2254e-05 | 0.0071277 |
| short-standard-2-B | 644 | 100.000% | 0 | 0.73058 | 0 | 0 | 0 | 28 | 6.7912e-05 | 0.0068126 |
| short-fine-1-B | 644 | 100.000% | 0 | 0.72015 | 0 | 0 | 0 | 28 | 6.6611e-05 | 0.0066159 |
| plain-standard-2-B | 644 | 99.689% | 0 | 1.1443 | 0 | 0 | 0 | 28 | 7.9541e-05 | 0.0077603 |
| plain-fine-1-B | 644 | 99.689% | 0 | 1.0664 | 0 | 0 | 0 | 28 | 6.1504e-05 | 0.0071328 |

## Preflight

Actual wall seconds and peak RSS for planning. Later columns are estimates.

| Trial | Wall s | MiB | Unknowns | Sectors | RAM GB | Solve s |
|:---|---:|---:|---:|---:|---:|---:|
| plain-survey-1-B | 2.33 | 78.8 | 2,186 | 8 | 0.183 | 5.9 |
| plain-standard-1-B | 2.96 | 85.4 | 4,146 | 8 | 0.295 | 8.5 |
| short-survey-1-B | 5.84 | 91.6 | 6,218 | 8 | 0.450 | 12.4 |
| short-standard-1-B | 6.62 | 105.2 | 10,698 | 8 | 0.809 | 25.9 |
| long-survey-1-B | 2.61 | 91.1 | 6,218 | 8 | 0.450 | 12.4 |
| long-standard-1-B | 3.62 | 105.1 | 10,530 | 8 | 0.795 | 25.3 |
| spin-survey-1-B | 5.92 | 100.4 | 7,170 | 1 | 3.344 | 98.1 |
| spin-standard-1-B | 6.13 | 120.4 | 12,210 | 1 | 8.735 | 332.1 |
| mix-survey-1-B | 2.58 | 80.0 | 2,186 | 1 | 0.538 | 13.7 |
| mix-standard-1-B | 12.15 | 88.0 | 3,978 | 1 | 1.258 | 31.8 |
| band-survey-1-B | 12.52 | 130.3 | 15,066 | 1 | 12.930 | 559.4 |
| band-standard-1-B | 14.70 | 131.3 | 18,258 | 1 | 2.946 | 639.8 |
| plain-standard-2-B | 8.45 | 87.2 | 6,516 | 8 | 0.478 | 13.2 |
| plain-fine-1-B | 2.87 | 96.9 | 8,346 | 8 | 0.643 | 47.7 |
| short-standard-2-B | 9.00 | 110.5 | 16,812 | 8 | 1.380 | 52.5 |
| short-fine-1-B | 10.20 | 119.0 | 23,522 | 8 | 2.227 | 313.8 |
| long-standard-2-B | 7.14 | 110.0 | 16,548 | 8 | 1.351 | 52.9 |
| long-fine-1-B | 14.48 | 118.9 | 23,690 | 8 | 2.251 | 318.1 |
| mix-standard-2-B | 6.18 | 93.5 | 6,252 | 1 | 2.639 | 73.8 |
| mix-fine-1-B | 6.38 | 103.0 | 7,786 | 1 | 3.865 | 305.0 |
| band-standard-2-B | 14.73 | 156.3 | 28,692 | 1 | 4.976 | 1613.9 |
| band-fine-1-B | 27.10 | 162.8 | 41,106 | 1 | 7.631 | 8246.4 |
| spin-standard-2-B | 19.00 | 138.7 | 19,188 | 1 | 3.120 | 707.8 |
| spin-fine-1-B | 17.24 | 137.7 | 24,474 | 1 | 4.128 | 2905.8 |

## Warnings and refusals

* short-survey-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* short-survey-1-B. High material contrast. Check the fields with finer interior resolution
* spin-survey-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* spin-survey-1-B. High material contrast. Check the fields with finer interior resolution
* plain-survey-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* long-survey-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* long-survey-1-B. High material contrast. Check the fields with finer interior resolution
* mix-survey-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* mix-survey-1-B. High material contrast. Check the fields with finer interior resolution
* plain-standard-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* short-standard-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* short-standard-1-B. High material contrast. Check the fields with finer interior resolution
* long-standard-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* long-standard-1-B. High material contrast. Check the fields with finer interior resolution
* mix-standard-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* mix-standard-1-B. High material contrast. Check the fields with finer interior resolution
* band-standard-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* band-standard-1-B. High material contrast. Check the fields with finer interior resolution
* band-standard-1-B. Projected current residual exceeds 5e-5. Tighten the rank tolerance
* spin-standard-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* spin-standard-1-B. High material contrast. Check the fields with finer interior resolution
* long-standard-2-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* long-standard-2-B. High material contrast. Check the fields with finer interior resolution
* long-standard-2-B. Geometry sensitivity at 30 direction and polarization samples near larger returns. Check the surface and inspect fullwave.review --motion
* long-fine-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* long-fine-1-B. High material contrast. Check the fields with finer interior resolution
* long-fine-1-B. Geometry sensitivity at 29 direction and polarization samples near larger returns. Check the surface and inspect fullwave.review --motion
* short-standard-2-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* short-standard-2-B. High material contrast. Check the fields with finer interior resolution
* short-standard-2-B. Geometry sensitivity at 25 samples near larger returns. Check VV at az 143, el -61 degrees and inspect fullwave.review --motion
* short-fine-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* short-fine-1-B. High material contrast. Check the fields with finer interior resolution
* short-fine-1-B. Geometry sensitivity at 21 samples near larger returns. Check VH at az -157, el -61 degrees and inspect fullwave.review --motion
* plain-standard-2-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* plain-standard-2-B. Geometry sensitivity at 42 samples near larger returns. Check HH at az -112, el 38 degrees and inspect fullwave.review --motion
* plain-fine-1-B. Experimental tensor coating. Check both the surface mesh and prism_intervals against a finer solve. Small material features can fall between samples
* plain-fine-1-B. Geometry sensitivity at 26 samples near larger returns. Check VV at az 143, el -61 degrees and inspect fullwave.review --motion

## Reproduce

Use [tensor_shell](tensor_shell.jsonl), [tensor_coating](tensor_coating.jsonl), [tensor_plans](tensor_plans.jsonl), [tensor_fitted](tensor_fitted.jsonl), [tensor_depth_plan](tensor_depth_plan.jsonl), [tensor_depth](tensor_depth.jsonl) to repeat the offline comparisons.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest checks.test_prism_laws checks.test_prism_inputs
(
  nice -n 19 python -m checks.transformed_layer plain 1 1 || exit
  nice -n 19 python -m checks.transformed_layer plain 2 1 || exit
  nice -n 19 python -m checks.transformed_layer plain 2 2 || exit
  nice -n 19 python -m checks.transformed_layer plain 2 1 --mono || exit
  nice -n 19 python -m checks.transformed_layer short 1 1 || exit
  nice -n 19 python -m checks.transformed_layer short 2 1 || exit
  nice -n 19 python -m checks.transformed_layer short 2 2 || exit
  nice -n 19 python -m checks.transformed_layer short 2 1 --mono || exit
  nice -n 19 python -m checks.transformed_layer long 1 1 || exit
  nice -n 19 python -m checks.transformed_layer long 2 1 || exit
  nice -n 19 python -m checks.transformed_layer long 2 2 || exit
  nice -n 19 python -m checks.transformed_layer long 2 1 --mono || exit
  nice -n 19 python -m checks.transformed_layer spin 1 1 || exit
  nice -n 19 python -m checks.transformed_layer spin 2 1 || exit
  nice -n 19 python -m checks.transformed_layer spin 2 2 || exit
  nice -n 19 python -m checks.transformed_layer spin 2 1 --mono || exit
  nice -n 19 python -m checks.transformed_layer mix 1 1 || exit
  nice -n 19 python -m checks.transformed_layer mix 2 1 || exit
  nice -n 19 python -m checks.transformed_layer mix 2 2 || exit
  nice -n 19 python -m checks.transformed_layer mix 2 1 --mono || exit
  nice -n 19 python -m checks.transformed_layer band 1 1 || exit
  nice -n 19 python -m checks.transformed_layer band 2 1 || exit
  nice -n 19 python -m checks.transformed_layer band 2 2 || exit
  nice -n 19 python -m checks.transformed_layer band 2 1 --mono || exit
) >results/tensor_shell.jsonl
(
  nice -n 19 python -m checks.transformed_layer short survey 1 || exit
  nice -n 19 python -m checks.transformed_layer spin survey 1 || exit
) >results/tensor_coating.jsonl
(
  nice -n 19 python -m checks.transformed_layer plain survey 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer plain standard 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer short survey 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer short standard 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer long survey 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer long standard 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer spin survey 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer spin standard 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer mix survey 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer mix standard 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer band survey 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer band standard 1 --plan || exit
) >results/tensor_plans.jsonl
(
  nice -n 19 python -m checks.transformed_layer plain survey 1 || exit
  nice -n 19 python -m checks.transformed_layer long survey 1 || exit
  nice -n 19 python -m checks.transformed_layer mix survey 1 || exit
  nice -n 19 python -m checks.transformed_layer plain standard 1 || exit
  nice -n 19 python -m checks.transformed_layer short standard 1 || exit
  nice -n 19 python -m checks.transformed_layer long standard 1 || exit
  nice -n 19 python -m checks.transformed_layer mix standard 1 || exit
  nice -n 19 python -m checks.transformed_layer band standard 1 || exit
  nice -n 19 python -m checks.transformed_layer spin standard 1 || exit
) >results/tensor_fitted.jsonl
(
  nice -n 19 python -m checks.transformed_layer plain standard 2 --plan || exit
  nice -n 19 python -m checks.transformed_layer plain fine 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer short standard 2 --plan || exit
  nice -n 19 python -m checks.transformed_layer short fine 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer long standard 2 --plan || exit
  nice -n 19 python -m checks.transformed_layer long fine 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer mix standard 2 --plan || exit
  nice -n 19 python -m checks.transformed_layer mix fine 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer band standard 2 --plan || exit
  nice -n 19 python -m checks.transformed_layer band fine 1 --plan || exit
  nice -n 19 python -m checks.transformed_layer spin standard 2 --plan || exit
  nice -n 19 python -m checks.transformed_layer spin fine 1 --plan || exit
) >results/tensor_depth_plan.jsonl
(
  nice -n 19 python -m checks.transformed_layer long standard 2 || exit
  nice -n 19 python -m checks.transformed_layer long fine 1 || exit
  nice -n 19 python -m checks.transformed_layer short standard 2 || exit
  nice -n 19 python -m checks.transformed_layer short fine 1 || exit
  nice -n 19 python -m checks.transformed_layer plain standard 2 || exit
  nice -n 19 python -m checks.transformed_layer plain fine 1 || exit
) >results/tensor_depth.jsonl
python -m checks.transformed_layer_report --public --extra --depth-check
~~~
