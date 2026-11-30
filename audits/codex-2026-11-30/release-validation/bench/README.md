# Full release job on the checked-in airfoil

Run against an export of main at `cfd8b3fd6e89789a05a7672292d9acb982bc5739` with the root requirements installed. Each command starts a fresh process. The output directory for each solve must be new. This test uses the root `airfoil.geo` unchanged, reads its coordinates in inches, requests both polarizations over 180 monostatic angles (−90° to +89° at 1° spacing), and uses the desktop's Standard, Automatic mesh and Automatic factorization. The Linux benchmark used the shipped native libraries, the pinned root requirements, and unmodified Automatic thread settings.

```sh
python run_airfoil.py /path/to/main 5 results/airfoil5
python run_airfoil.py /path/to/main 15 results/airfoil15
python compare_airfoil.py results
```

The script loads the geometry and calls the actual desktop worker synchronously, including its setup check, run-owned recovery, mesh selection, both polarization solves, and transactional GRIM export. The timer starts immediately before the input is opened and ends when the final file is published. It excludes interpreter and GUI startup, rendering, and reference verification. A fresh-process peak covers the Python interpreter, imported desktop libraries and the full workflow. Timestamped progress events and nested inclusive numerical stage timings are retained with each run. The latter overlap. The OS high-water mark measures the worker process. The solver's sampled process-tree peak is recorded separately.

The root input has 19 named segments, 350 line primitives, a PEC boundary and two lossy magnetic dielectrics. At the default inch scale its bounding box is 11.8717 by 0.9992 inches (0.30154 by 0.02538 m). The relative permittivity and relative permeability input pairs are (101.19−11.88j, 3.45−3.47j) and (7.41−0.40j, 2.02−0.62j).

The reference arrays were generated on the earlier stock tree `95f87190956de9197f0d021b0497772818c6f532` before this validation. All three are copied byte-for-byte from `experiments/runs/` in the fresh-run workflow study's `EVIDENCE.zip`. The comparison matches signed angles modulo 360, checks both complex channels against their own reference peaks, and applies a preselected cross-version regression limit of 1e−8. At 5 GHz the archive includes runs with Dense and forced Compressed. At 15 GHz the archived run used Compressed. This is a release regression test against earlier solver fields. An independent physical error bound is outside its scope.

## Measurements on Linux

The host reported an Intel Xeon Platinum 8573C with 5 logical CPUs visible, a 4-CPU quota and a 16 GiB memory limit. Each number below is one fresh-process run. No other release-validation job was scheduled concurrently. File inputs, solver state and process memory were fresh on each run. Filesystem cache state was uncontrolled.

| GHz | Selected backend | Accepted mesh | Largest system per polarization | Geometry read to final export | Process peak RSS | Max complex change against earlier Automatic, VV / HH |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 5 | Dense | P3, 1,334 panels | 6,100 | 30.19 s | 2.185 GiB | 1.34e−14 / 5.35e−13 |
| 15 | Compressed | P3, 3,744 panels | 17,086 | 159.11 s | 1.971 GiB | 7.33e−13 / 8.63e−13 |

Both Standard mesh checks and native solver quality gates passed. The 5 GHz fields also agree with the earlier forced Compressed run to 2.59e−12 (VV) and 2.62e−12 (HH). These are maximum complex differences normalized by each reference channel's peak. GHOST maps VV to TE and HH to TM. The accepted panels and largest systems match the archived jobs.

The geometry reader took 1.45 ms and 0.80 ms at 5 and 15 GHz. Final export took 0.093 s and 0.128 s. On Dense, factorization occupied 11.61 s, versus 6.12 s for operators and 3.79 s for linear solves. On Compressed, assembly occupied 110.21 s (69% of end-to-end wall), factorization 15.75 s, linear solves 14.25 s and condition estimation 12.23 s. The 160.48 s operators counter at 15 GHz totals time from parallel calls inside other stages. Adding it to assembly would count time twice. All three shipped shared libraries were mapped. The geometry is a two-dimensional, approximately 12-inch case. These time and memory numbers apply to this fixture and host.

Both raw exports are under `results/airfoil5` and `results/airfoil15`. Each directory also contains the exact request, inclusive stage times, CPU/RAM evidence from the runtime profile, convergence/quality metadata, all progress events and software versions. The maximum complex differences and their azimuths are in `results/comparisons.json`.
