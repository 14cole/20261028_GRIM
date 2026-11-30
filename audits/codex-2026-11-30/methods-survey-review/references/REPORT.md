# Independent Galerkin references for both 15 GHz cases

Both 15 GHz fixtures now have a reference from a different numerical method. I constructed conforming fixed-order Galerkin meshes on the physical straight edges using the original conductor coordinates in metres. The reference solver was GHOST Dense at the survey baseline. Each run computed all 180 monostatic views and both polarizations in a fresh, one-thread Linux process. Every field is accompanied by its literal input and discrete solver quality record. The survey uses different boundary equations, quadrature and testing. The references share the geometry, physical phasor convention, double precision and computer.

Refinement changes the largest element length and the geometric progression into original tips. On the twin both facing edges are split at opposite-tip projections and divided more finely than remote edges. The gap stays at 0.30 mm and overlap at 35 mm. Separate quadratic (P2) meshes and shifted refinement ratios check sensitivity to basis and partition. Reference-to-reference differences quantify observed spread rather than a rigorous upper bound.

## All shipping and candidate jobs rescored

Error is the largest absolute complex-field difference divided by the independent reference peak per polarization. Columns show TE / TM. An explicit Nyström field can be scored even if the prototype has no supported acceptance check. S and B denote the scaled shipping policy and P2/P3-publish-P3 comparison respectively.

| Survey job | Notch at 15 GHz | Twin at 15 GHz |
| --- | ---: | ---: |
| ghost S 1e-3 | 9.15e-05 / 4.14e-05 | 0.000361 / 5.84e-05 |
| ghost S 1e-4 | refused | refused |
| ghost B 1e-3 | 1.37e-05 / 1.17e-05 | 3.16e-05 / 1.3e-05 |
| ghost B 1e-4 | 1.37e-05 / 1.17e-05 | 3.16e-05 / 1.3e-05 |
| nystrom 6 6 | 1.54e-05 / 1.94e-05 | 9.56e-05 / 4.34e-06 |
| nystrom 8 8 | 2.02e-06 / 2.36e-06 | 7.06e-05 / 3.5e-07 |
| nystrom 8 12 | 9.76e-08 / 1.13e-07 | 7.04e-05 / 5.02e-08 |
| nystrom 12 16 | 3.42e-09 / 1.06e-09 | 3.97e-06 / 4.83e-09 |
| nystrom 16 20 | 1.42e-09 / 1.25e-09 | 1.7e-06 / 9.46e-10 |

## Reference sequences

h is the nominal elements per free-space wavelength. d is the maximum endpoint grading steps and r their geometric ratio. On the twin, face element length is at most the physical gap divided by g. The default minimum endpoint spacing is 60 nanometres. A floor suffix gives a smaller value in metres. Smaller requested points are omitted. P3 and P2 are cubic and quadratic Galerkin. For each fixture compare to the row marked ref. Time starts at geometry writing, includes parsing, assembly, factorization, both channels, output fields and numerical checks, and omits Python startup. Other experiments ran concurrently. Peak RSS is for the process including mapped numerical libraries.

| Fixture / partition | Panels | Unknowns per channel | Peak MiB | Wall s | Difference from selected reference, TE / TM |
| --- | ---: | ---: | ---: | ---: | ---: |
| notch-p2-h24-d12-r0.53-g1 | 709 | 1418 | 232 | 5.0 | 2.23e-07 / 2.38e-07 |
| notch-p2-h45-d16-r0.5-g1 | 1222 | 2444 | 451 | 57.4 | 8.2e-08 / 1.25e-07 |
| notch-p3-h9-d7-r0.5-g1 | 293 | 879 | 151 | 1.6 | 3.53e-06 / 2.86e-06 |
| notch-p3-h14-d10-r0.5-g1 | 445 | 1335 | 216 | 3.0 | 2.3e-07 / 1.85e-07 |
| notch-p3-h20-d13-r0.5-g1 | 622 | 1866 | 316 | 5.0 | 1.59e-08 / 1.3e-08 |
| notch-p3-h27-d16-r0.5-g1 | 791 | 2373 | 426 | 18.9 | 1.13e-08 / 9.13e-09 |
| notch-p3-h33-d18-r0.56-g1 | 958 | 2874 | 561 | 36.4 | 1.25e-08 / 9.85e-09 |
| notch-p3-h33-d20-r0.5-g1-floor1e-08 | 958 | 2874 | 561 | 28.4 | 1.39e-09 / 1.24e-09 |
| notch-p3-h35-d20-r0.53-g1-floor1.2e-08 | 1017 | 3051 | 617 | 27.2 | 1.7e-09 / 1.38e-09 |
| notch-p3-h37-d20-r0.56-g1-floor8e-09 (ref) | 1095 | 3285 | 692 | 23.5 | 0 / 0 |
| twin-p2-h22-d11-r0.55-g1.4 | 928 | 1856 | 315 | 11.3 | 2.91e-07 / 6.54e-08 |
| twin-p2-h40-d13-r0.5-g2 | 1382 | 2764 | 542 | 30.2 | 1.06e-07 / 2.75e-08 |
| twin-p3-h8-d6-r0.55-g0.45 | 364 | 1092 | 181 | 2.3 | 3.84e-06 / 2.06e-06 |
| twin-p3-h12-d8-r0.55-g0.75 | 544 | 1632 | 269 | 3.9 | 4.53e-07 / 2.45e-07 |
| twin-p3-h18-d10-r0.55-g1.1 | 768 | 2304 | 410 | 7.1 | 5.47e-08 / 2.92e-08 |
| twin-p3-h24-d13-r0.53-g1.6 | 1042 | 3126 | 645 | 37.6 | 2.4e-09 / 1.01e-09 |
| twin-p3-h30-d15-r0.57-g2 | 1272 | 3816 | 880 | 108.9 | 1.26e-09 / 5.38e-10 |
| twin-p3-h32-d17-r0.54-g2-floor1e-08 (ref) | 1342 | 4026 | 964 | 52.6 | 0 / 0 |

## Refinement indicators using independent fields

Each ratio divides independently measured finer-field error by the coarse-to-fine change. Errors and changes use their respective reference/finer peak as in the reviewed survey. The original 16 simultaneous-order-and-depth records exclude (12,16) to (16,20) because the latter served as the scoring reference. This table includes that next step.

| Nyström pair | Notch ratio TE / TM | Twin ratio TE / TM |
| --- | ---: | ---: |
| 6_6->8_8 | 0.147 / 0.139 | 0.426 / 0.0877 |
| 8_8->8_12 | 0.0509 / 0.0504 | 206 / 0.16 |
| 8_12->12_16 | 0.0363 / 0.00941 | 0.0534 / 0.106 |
| 12_16->16_20 | 0.706 / 0.547 | 0.743 / 0.169 |

## Independent interpretation

The notch (8,12) result survives independent scoring at 9.8e-08 TE and 1.1e-07 TM. The two finest cubic references use 10 and 8 nm endpoint limits and differ by 1.4e-09 TE and 1.2e-09 TM. Comparing two coarser references with the same 60 nm cutoff gave 1.3e-09 TE and 7.3e-10 TM, but changing that cutoff and the grading ratio at 33 panels per wavelength moved the field by 1.1e-08 TE and 8.6e-09 TM. A refinement sequence can hide a shared reference-mesh limitation. The separate finest quadratic check differs from the final cubic result by 8.2e-08 TE and 1.2e-07 TM. A further attempt at 3 nm refused inside polynomial near quadrature. The geometry, process record and exception are saved. The few-parts-per-billion notch rankings are sensitive to these choices.

The 15 GHz twin (12,16) gives 4e-06 TE and 4.8e-09 TM against cubic Galerkin, compared with 2.29e-6 TE against its own (16,20). The (16,20) field still has 1.7e-06 TE and 9.5e-10 TM disagreement. The last two cubic references move by 1.3e-09 TE and 5.4e-10 TM. The independent quadratic check differs by 1.1e-07 TE and 2.8e-08 TM. The TE discrepancy is resolved even against the larger quadratic-cubic spread; sub-part-per-billion TM differences are more reference-sensitive.

Extending the simultaneous Nyström order-and-depth change from (12,16) to (16,20) on the twin gives a TE error/change ratio of 0.743. Claude's earlier 0.44 maximum holds for the original 16 comparisons. An empirical maximum from those levels cannot serve as a safety factor on unseen levels. For twin TE, refining depth alone from (8,8) to (8,12) changes the field by 3.41e-07, while the finer field is 7.04e-05 away from the independent reference.

The fixed-setting Nyström measurements support continued research on conductors. They do not establish an automatic choice of order, a reliable field-accuracy certificate or a general speed advantage. Production code was unchanged. Windows and a physical 32 GB desktop were not tested. The later fresh-process records confirm both libghost_far.so and libghost_table.so mapped into GHOST on Linux.

## Reproduction

From this directory, point GRIM_ROOT at an export of 0ebf027 containing tools and GRIM_Backend. The original jobs use the shipping project requirements on Linux. The score command takes the methods-survey results/jobs from 0914b0a. Geometry validation checks closed loops, solver panel and basis counts, distance to original edges, perimeter, angular grid and the discrete gate.

```sh
export GRIM_ROOT=/path/to/main-0ebf027
sh run.sh
sh refine.sh
sh sensitivity.sh
sh recover.sh
python verify.py --out geometry-check.json
python score.py /path/to/methods-survey/results/jobs --notch notch-p3-h37-d20-r0.56-g1-floor8e-09 --twin twin-p3-h32-d17-r0.54-g2-floor1e-08
python make_report.py
```
