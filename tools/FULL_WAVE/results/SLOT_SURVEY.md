# Finding wide facing patches across narrow air gaps

Run before the [meridian grading change](GROOVE.md), at 1.2 GHz except for the 100 inch rocket at 3 GHz. Default cyclic treatment on complete rings, with a separate general mesher trial at a reduced minimum of 1,600. The input scan uses the prepared original surface. The final scan uses the solver mesh. Both are standalone tests of the [proposed screen](../checks/slot_survey.py).

Search outward from triangle centers for an opposed patch closer than half the target edge. Keep only normal alignment above 0.98 with the displacement and above 0.98 with the reversed opposing normal. Group surviving triangles that share vertices. For each group divide the square root of its area by the larger of four times its maximum sampled width and one tenth of a wavelength. Warn when the largest ratio reaches one. This heuristic can miss partial overlap, short resonators and openings smaller than the sampling grid. It cannot test the accuracy of a current calculation.

For the polygonal annulus, compare the area estimate to the outer channel wall area using the chord length at the outer lip and the groove depth. For the flat patches compare to the exact overlap area. Report absolute relative error. A dash means no sampled patch or no area control. The open case is a stack of separate slabs. Split and wire have a smaller upper conductor. Thin is a single metal plate. The close sphere pair has a curved gap. The notch is [the 2.7 μm opening](NONMATCHING.md) in an assembled conductor.

Linux x64 on AMD EPYC 9V74 80-Core Processor, one low-priority worker on a shared four-core quota. Wall time includes mesh planning and the two scans. Each scan time is also given separately in milliseconds. Peak RSS in MiB includes earlier tests in the same process. [All coordinates, cases and measurements](slot_survey.jsonl).

| Body | Width mm | Mode | s | MiB | CAD ms | Final ms | CAD ratio | Final ratio | CAD area err | Final area err | Final gap mm | Alert |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| annulus | 0.0 | auto | 0.764 | 78.8 | 0.899 | 6.228 | – | – | – | – | – | no |
| annulus | 0.0 | dense | 0.436 | 78.8 | 0.531 | 2.431 | – | – | – | – | – | no |
| annulus | 8.0 | auto | 0.894 | 80.1 | 1.619 | 11.152 | – | – | – | – | – | no |
| annulus | 8.0 | dense | 0.865 | 80.1 | 1.597 | 8.050 | – | – | – | – | – | no |
| annulus | 2.0 | auto | 12.462 | 80.9 | 105.065 | 1248.481 | 4.66219 | 4.66219 | 4.44089e-16 | 1.04361e-14 | 1.99759 | yes |
| annulus | 2.0 | dense | 5.342 | 80.9 | 2.782 | 36.195 | 4.66219 | 4.66462 | 4.44089e-16 | 0.00104063 | 1.83663 | yes |
| annulus | 0.5 | auto | 0.925 | 81.6 | 2.913 | 11.759 | 4.61337 | 4.61337 | 8.88178e-16 | 1.22125e-15 | 0.499398 | yes |
| annulus | 0.5 | dense | 5.045 | 81.6 | 3.479 | 140.543 | 4.61337 | 4.61538 | 8.88178e-16 | 0.000871295 | 0.304763 | yes |
| annulus | 0.125 | auto | 4.119 | 81.9 | 6.662 | 33.727 | 4.60109 | 4.60109 | 8.88178e-16 | 1.75415e-14 | 0.124849 | yes |
| annulus | 0.027 | auto | 2.626 | 82.3 | 2.397 | 37.680 | 4.59787 | 4.59787 | 2.22045e-16 | 6.66134e-15 | 0.0269675 | yes |
| annulus | 0.0027 | auto | 1.403 | 82.5 | 2.836 | 34.819 | 4.59707 | 4.59707 | 1.11022e-15 | 5.10703e-15 | 0.00269675 | yes |
| flat | – | auto | 1.477 | 82.5 | 0.433 | 49.525 | – | – | – | – | – | no |
| thin | – | auto | 2.034 | 82.5 | 5.888 | 39.663 | – | – | – | – | – | no |
| notch | – | auto | 4.703 | 82.5 | 10.697 | 23.846 | 3.05682 | 3.05682 | 4.87943e-13 | 4.82059e-13 | 0.0027 | yes |
| open | – | auto | 4.009 | 82.5 | 7.755 | 136.744 | 4.40305 | 4.40305 | 0 | 1.11022e-15 | 2 | yes |
| split | – | auto | 2.503 | 82.5 | 1.165 | 30.228 | 1.36094 | 1.38867 | 0 | 0.0411686 | 2 | yes |
| close | – | auto | 9.972 | 86.3 | 102.539 | 38.595 | 0.343992 | 0.342218 | – | – | 0.347436 | no |
| sphere | – | auto | 1.940 | 86.3 | 8.364 | 17.586 | – | – | – | – | – | no |
| outside | – | auto | 3.266 | 86.3 | 0.433 | 73.902 | – | – | – | – | – | no |
| wire | – | auto | 2.137 | 86.3 | 4.942 | 17.061 | 0.593707 | 0.639023 | 0 | 0.158481 | 1 | no |
| fin | – | auto | 1.811 | 112.3 | 0.654 | 31.501 | – | – | – | – | – | no |
| duct | – | auto | 1.142 | 112.3 | 3.408 | 62.707 | – | – | – | – | – | no |
| rocket | – | auto | 6.259 | 112.3 | 5.903 | 90.255 | – | – | – | – | – | no |

## Refusals before scanning

* annulus 0.125 mm, dense. The remeshed skin intersects itself. Reduce spacing or disable the surface fit
* annulus 0.027 mm, dense. The remeshed skin intersects itself. Reduce spacing or disable the surface fit
* annulus 0.0027 mm, dense. The remeshed skin intersects itself. Reduce spacing or disable the surface fit

## Repeat in tools/FULL_WAVE

Use the solver revision `08a1ffd` just before the rectangular groove refinement.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
nice -n 19 python -m checks.slot_survey >results/slot_survey.jsonl
python -m checks.slot_survey_report
~~~
