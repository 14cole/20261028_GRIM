# Narrow gaps with four polarizations

Linux x64, AMD EPYC 9V74 80-Core Processor, 4 threads per production solve and one per multipole control. Some ring timings overlap tests on another thread. Each new process computes a matched pair of spheres on the original directions. The exact targets have smooth spheres. The triangular and ring inputs are faceted. Their rotations are fixed before meshing. See `checks/gaps.py` for the geometry and material values.

## Independent multipole control

Compare the lower degree to the higher degree. Time covers the higher one. The high-water mark includes both. These differences measure stability of the reference.

| Kind | Gap mm | Degrees | s | MiB | Worst dB | Weak finite dB | Complex / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|
| pec | 0.25 | 48 to 96 | 2.10 | 109.8 | 0.0075685 | 0 | 0.000153 |
| pec | 2 | 24 to 48 | 0.71 | 72.4 | 0.00023872 | 0 | 6.91e-06 |
| pec | 12 | 24 to 48 | 0.65 | 71.6 | 2.0437e-10 | 2.2781e-11 | 2.07e-12 |
| mixed | 0.25 | 48 to 96 | 2.44 | 106.1 | 1.3081e-07 | 1.2691e-07 | 4.53e-09 |
| mixed | 2 | 24 to 48 | 0.68 | 73.2 | 1.8272e-06 | 1.7023e-06 | 5.55e-08 |
| mixed | 12 | 24 to 48 | 0.46 | 71.7 | 8.3347e-12 | 6.3771e-12 | 1.86e-13 |
| bulk | 0.25 | 48 to 96 | 2.18 | 108.3 | 3.415e-09 | 1.0812e-09 | 1.67e-10 |
| bulk | 2 | 24 to 48 | 1.06 | 72.1 | 2.3126e-07 | 9.1396e-08 | 1.29e-08 |
| bulk | 12 | 24 to 48 | 0.49 | 72.3 | 3.4793e-12 | 1.6259e-12 | 1.04e-13 |
| opaque | 0.25 | 48 to 96 | 2.91 | 106.2 | 0.013766 | 0 | 0.00024 |
| opaque | 2 | 24 to 48 | 0.48 | 72.2 | 0.00054229 | 0 | 1.09e-05 |
| opaque | 12 | 24 to 48 | 0.61 | 71.4 | 1.4453e-10 | 5.6731e-11 | 3.65e-12 |

## Three-dimensional solutions

The scoring floor is 40 dB below peak. The weak column counts every sample below that floor. The last dB column omits mathematical nulls, with their absolute field leakage given in meters in the JSON records.

| Kind | Gap mm | Input | Currents | s | MiB | Scored | Within 1 dB | >3 dB | Worst dB | Weak | Weak finite dB | Complex / peak |
|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| bulk | 0.25 | rings | 91008 | 99.00 | 2070.6 | 396 | 100.00% | 0 | 0.0328 | 4 | 0.0194 | 0.00135 |
| bulk | 2 | ico | 5736 | 24.69 | 1117.7 | 396 | 100.00% | 0 | 0.0643 | 4 | 0.0407 | 0.00324 |
| bulk | 2 | rings | 91008 | 77.64 | 2069.6 | 396 | 100.00% | 0 | 0.0339 | 4 | 0.0197 | 0.00131 |
| bulk | 12 | ico | 5838 | 23.63 | 1161.7 | 394 | 100.00% | 0 | 0.0807 | 6 | 0.0402 | 0.00243 |
| bulk | 12 | rings | 91008 | 57.84 | 2072.8 | 394 | 100.00% | 0 | 0.0433 | 6 | 0.0212 | 0.00125 |
| mixed | 0.25 | rings | 68256 | 48.66 | 1293.4 | 382 | 100.00% | 0 | 0.0177 | 18 | 0.0183 | 0.00126 |
| mixed | 2 | ico | 4302 | 14.26 | 660.8 | 382 | 100.00% | 0 | 0.0437 | 18 | 0.0527 | 0.00191 |
| mixed | 2 | rings | 68256 | 62.55 | 1293.1 | 382 | 100.00% | 0 | 0.0177 | 18 | 0.0182 | 0.00125 |
| mixed | 12 | ico | 4380 | 19.04 | 684.8 | 378 | 100.00% | 0 | 0.0303 | 22 | 0.0361 | 0.00174 |
| mixed | 12 | rings | 68256 | 47.99 | 1297.1 | 378 | 100.00% | 0 | 0.0192 | 22 | 0.0196 | 0.00120 |
| opaque | 0.25 | rings | 91008 | 51.03 | 2040.9 | 400 | 100.00% | 0 | 0.3102 | 0 | 0.0000 | 0.00370 |
| opaque | 2 | ico | 5802 | 23.69 | 948.4 | 400 | 100.00% | 0 | 0.2865 | 0 | 0.0000 | 0.00607 |
| opaque | 2 | rings | 91008 | 47.45 | 2029.3 | 400 | 100.00% | 0 | 0.0264 | 0 | 0.0000 | 0.00106 |
| opaque | 12 | ico | 5754 | 20.84 | 932.2 | 398 | 100.00% | 0 | 0.0576 | 2 | 0.0205 | 0.00136 |
| opaque | 12 | rings | 91008 | 51.54 | 2028.6 | 398 | 100.00% | 0 | 0.0220 | 2 | 0.0069 | 0.00079 |
| pec | 0.25 | rings | 45504 | 17.96 | 728.1 | 400 | 100.00% | 0 | 0.1095 | 0 | 0.0000 | 0.00268 |
| pec | 2 | ico | 2901 | 5.37 | 331.2 | 400 | 100.00% | 0 | 0.1689 | 0 | 0.0000 | 0.00352 |
| pec | 2 | rings | 45504 | 25.53 | 728.3 | 400 | 100.00% | 0 | 0.1670 | 0 | 0.0000 | 0.00105 |
| pec | 12 | ico | 2877 | 5.77 | 327.2 | 398 | 100.00% | 0 | 0.0341 | 2 | 0.0273 | 0.00087 |
| pec | 12 | rings | 45504 | 27.75 | 727.2 | 398 | 100.00% | 0 | 0.0368 | 2 | 0.0181 | 0.00107 |

### Refusals and finite errors over 3 dB

* bulk 0.25 mm ico refused. The remeshed skin intersects itself. Reduce spacing or disable the surface fit
* mixed 0.25 mm ico refused. The remeshed skin intersects itself. Reduce spacing or disable the surface fit
* opaque 0.25 mm ico refused. The remeshed skin intersects itself. Reduce spacing or disable the surface fit
* pec 0.25 mm ico refused. The remeshed skin intersects itself. Reduce spacing or disable the surface fit

The earlier unstructured mesher without local clearance grading refused the closest gap for all four materials. See `results/gaps_standard.jsonl`. It detected a mesh intersection and emitted no field. The ring algorithm independently preserves the points of both meridians.

Use each kind, gap and upper degree in the control table. Set the thread variables to one for the control and four for both production commands. Substitute KIND, MM and D.

~~~text
python -m checks.gaps KIND MM --prepare --degree D
python -m checks.gaps KIND MM --shape ico --options '{"gap_refine":false}'
python -m checks.gaps KIND MM --shape rings
python -m checks.gap_report
~~~
