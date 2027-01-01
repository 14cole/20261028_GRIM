# Do intermediate meshes match the independent implementations?

The first [four-core comparison](ACCEPTANCE.md) did not find a setting that met all six scores against both mesh controls for revised at 1.5 GHz. The tighter verify grid of the metal target still had a larger weak maximum against one control. Define the added trials in [intermediate.py](../checks/intermediate.py) before running them. Do not change the public defaults. These are development targets, already used during method selection. Both reference fields come from mesh solves, with no known independent bound on either one.

Linux x64, AMD EPYC 9V74 80-Core Processor, four-core quota, four native and four BLAS workers. One process per 1.5 GHz run. Use the 100 inch model, 360 monostatic azimuths and both co-polar channels. The two cross fields vanish by reflection. Give their largest absolute leakage. Skin uses the 100 + 15j Ω opaque model. Use standard quadrature and local fin refinement. Step is in air wavelengths and grade is dimensionless. For metal test the graded rim, the previously tried loaded splitRim settings, and a single grid using the nominal finer verification spacing and grading. For skin test splitRim with highRim grading, then the same short step as the metal trial.

Elapsed seconds include meshing, solving and evaluating the fields. Report process CPU seconds, peak RSS in MiB and the preflight time and peak memory estimates. See [raw profiles](intermediate_runs.jsonl).

| model | mesh | step | grade | currents | plan s | GB | wall s | CPU s | MiB | residual | alerts |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| metal | edge | 0.16 | 0.585 | 15,432 | 12.4 | 0.839 | 31.58 | 83.13 | 439.5 | 4.07e-06 | 1 |
| metal | splitRim | 0.142 | 0.58 | 18,372 | 15.8 | 1.017 | 36.40 | 97.20 | 546.6 | 4.96e-06 | 1 |
| metal | short | 0.1232 | 0.585 | 23,112 | 22.0 | 1.327 | 42.44 | 123.27 | 655.9 | 4.22e-06 | 1 |
| skin | edge | 0.142 | 0.47 | 43,008 | 90.1 | 2.223 | 60.47 | 208.00 | 964.3 | 1.83e-06 | 1 |
| skin | short | 0.1232 | 0.585 | 46,224 | 104.5 | 2.411 | 79.43 | 282.39 | 1049.5 | 1.85e-06 | 1 |

## Errors

Use each control’s own joint peak. Count through −40 dB and then weaker directions. ΔF is maximum absolute complex co-polar difference over peak. [All fields](intermediate_fields.csv) and [all differences](intermediate_errors.csv) are retained.

| model | mesh | control | main | ≤1 dB | >3 | max dB | weak | >3 | max weak dB | ΔF | cross m |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| metal | edge | original | 716 | 99.441% | 0 | 1.9515 | 4 | 0 | 1.2247 | 0.00361603 | 2.494e-16 |
| metal | edge | tight | 716 | 99.441% | 0 | 2.1401 | 4 | 0 | 0.86707 | 0.00408524 | 2.494e-16 |
| metal | splitRim | original | 716 | 100.000% | 0 | 0.77185 | 4 | 0 | 0.89258 | 0.00225799 | 3.281e-16 |
| metal | splitRim | tight | 716 | 100.000% | 0 | 0.88571 | 4 | 0 | 0.63179 | 0.00286696 | 3.281e-16 |
| metal | short | original | 716 | 100.000% | 0 | 0.61039 | 4 | 0 | 0.74907 | 0.00178931 | 2.672e-16 |
| metal | short | tight | 716 | 100.000% | 0 | 0.52903 | 4 | 0 | 0.67064 | 0.0018211 | 2.672e-16 |
| skin | edge | fine | 648 | 100.000% | 0 | 0.43248 | 72 | 2 | 3.4103 | 0.00190962 | 1.715e-16 |
| skin | edge | highRim | 646 | 100.000% | 0 | 0.52995 | 74 | 2 | 3.3659 | 0.00126613 | 1.715e-16 |
| skin | short | fine | 648 | 99.691% | 0 | 1.0061 | 72 | 2 | 7.1623 | 0.00223213 | 2.067e-16 |
| skin | short | highRim | 646 | 100.000% | 0 | 0.40207 | 74 | 0 | 1.5084 | 0.00139606 | 2.067e-16 |

## Simultaneous comparison

First and second refer to original and tight for metal, fine and highRim for skin. Require the fraction within 1 dB, both counts and maxima of the 3 dB test, and ΔF to match or improve for each control. Show external time and memory divided by this setting’s cost only on a joint match. External pins and full measurement commands are in [the acceptance report](ACCEPTANCE.md). Host load varied between runs.

| model | mesh | external | external s | MiB | first | second | time | RAM |
|---|---|---|---:|---:|---|---|---:|---:|
| metal | edge | first | 42.25 | 1333.8 | yes | yes | 1.34× | 3.03× |
| metal | edge | revised | 61.50 | 1771.1 | no | no | – | – |
| metal | edge | sharp | 129.22 | 1754.9 | no | no | – | – |
| metal | splitRim | first | 42.25 | 1333.8 | yes | yes | 1.16× | 2.44× |
| metal | splitRim | revised | 61.50 | 1771.1 | yes | yes | 1.69× | 3.24× |
| metal | splitRim | sharp | 129.22 | 1754.9 | yes | yes | 3.55× | 3.21× |
| metal | short | first | 42.25 | 1333.8 | yes | yes | 1.00× | 2.03× |
| metal | short | revised | 61.50 | 1771.1 | yes | yes | 1.45× | 2.70× |
| metal | short | sharp | 129.22 | 1754.9 | yes | yes | 3.05× | 2.68× |
| skin | edge | first | 188.52 | 4438.6 | yes | yes | 3.12× | 4.60× |
| skin | edge | revised | 745.70 | 6160.2 | yes | no | – | – |
| skin | edge | sharp | 739.01 | 6027.7 | yes | yes | 12.22× | 6.25× |
| skin | short | first | 188.52 | 4438.6 | yes | yes | 2.37× | 4.23× |
| skin | short | revised | 745.70 | 6160.2 | yes | yes | 9.39× | 5.87× |
| skin | short | sharp | 739.01 | 6027.7 | yes | yes | 9.30× | 5.74× |

## Warnings

* metal edge. Geometry sensitivity at 48 samples near larger returns. Check HH at az 182, el 0 degrees and inspect fullwave.review --motion
* metal splitRim. Geometry sensitivity at 20 samples near larger returns. Check HH at az 182, el 0 degrees and inspect fullwave.review --motion
* metal short. Geometry sensitivity at 32 samples near larger returns. Check HH at az 358, el 0 degrees and inspect fullwave.review --motion
* skin edge. Geometry sensitivity at 28 samples near larger returns. Check HH at az 358, el 0 degrees and inspect fullwave.review --motion
* skin short. Geometry sensitivity at 50 samples near larger returns. Check HH at az 358, el 0 degrees and inspect fullwave.review --motion

## Repeat from the tool folder

~~~bash
python -m checks.intermediate >results/intermediate_runs.jsonl
python -m checks.intermediate_report --collect
python -m checks.audit --write
~~~
