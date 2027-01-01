# Four original drawings, one missing fin and one physical layer

[Review input tree](https://github.com/14cole/20261028_GRIM/tree/3a24b0fa18d9957d63466f554bdc97f2c4ed7163/orchestration/reviews/accuracy_goal) at `3a24b0fa18d9957d63466f554bdc97f2c4ed7163`. [Input digests and axes](vehicle_inputs.json). [Supplied F arrays](vehicle_controls.npz). Each grid contains all 724 monostatic directions. Use VV and HH for the comparisons with archived fields. Preserve both complex cross channels for the mesh comparisons.

**Absolute threshold.** Compute σ = 4π|F|² in m². If the comparison value is at least −40 dBsm, count a miss for an absolute difference greater than 3 dB. Otherwise count a miss if the test reaches or exceeds −40 dBsm. A crossing from below counts even for a difference smaller than 3 dB. A weak look can get arbitrarily weaker. Worst dB and the percentage within 1 dB cover the first group only. Complex is max |F − F₀| divided by max |F₀|, across all listed channels in one run. Combined rows take the worst of these fractions and pool the sample counts.

[Every miss](vehicle_misses.csv) gives the zero-based sample row, nose angle, tab azimuth, elevation, channel, control and computed levels, signed error, reason and complex difference magnitude in meters. [Machine-readable scores](vehicle_scores.csv) and [all run warnings](vehicle_alerts.csv) accompany it. Group prefixes keep repeats separate. No run uses a mixture of samples from competing grids.

The arrays have rows in increasing elevation 0°, 10°, 20°, 30°. Within each cut the azimuth decreases from 90° to −90°, or 0° to 180° from the nose. The input coordinates are rotated from (x,y,z) to (y,z,x) to match the tab. The public GRIM archive uses ascending azimuth. Both vertical signs cancel in VV. Surface impedance is 1.4 + 65j Ω. For body-only cases, faces with a vertex beyond the polygonal barrel by more than 0.1 mm are bare. All reference solutions are finer numerical controls, with their own geometry and discretization uncertainty.

Use the four CAD files unchanged in these comparisons. The initial grid requests 0.115 wavelengths at 1.5 GHz and 0.154 at 3 GHz with edge grading 0.50. The second uses fine quadrature, 0.085 and 0.115 wavelengths, grading 0.425. Both refine fins and tips. The bare combined equation has magnetic weight 0.01. The impedance equation uses separate electric and magnetic currents. See `checks/vehicles.py`.

### Geometry and paired grid definitions

For `seven` remove the +x aft fin on the 84 in canards drawing in its original frame. Repair the opening on the two original polygon flats, then retain the +y half and its mirror to remove small triangulation asymmetries. The intact mirrored skin differs by up to 0.126924 mm in two-way sampling at CAD vertices, edge midpoints and centroids. The modified skin has 2,120 faces and one detected mirror, y = 0. The closed volume fell by 214.18 cm³. PEC and full impedance coverage use the same underlying geometry. The constitutive law can change the automatic mesh.

For `layer` use the repository’s 100 in scaled finned rocket (`rocket.stl`) with a conformal 2 mm dielectric on PEC, relative ε = 2.72 − 0.08j and μ = 1. Resolve both surfaces by transmission equations. At sharp edges cap miters beyond three thicknesses. These are physical changes at the edges. For both sets, A requests 0.240 wavelengths and B 0.208 using survey quadrature. The layer target accounts for its shorter wavelength. A is coarser than survey. Agreement between the two meshes cannot establish the error against truth. See `checks/vehicle_sizes.py`.

### Resources and checks

Use four native workers and four BLAS threads, one process per measurement. Linux has a four-core quota and a 16 GiB memory ceiling, shared with short development checks. Windows uses hosted x64 runners. Wall and process CPU seconds include preparation by the solver, meshing, assembly, solution and field evaluation. They exclude fixture preparation, GRIM export and reload. Peak MiB is the process high-water mark through the solve, RSS on Linux and working set on Windows. Scratch GB is the maximum logical temporary file extent in decimal GB. It excludes grid files and includes reused extents only once. See each `scratch_io` record for cumulative reads and writes. Residual is a projected check on the solved equations. Inside is maximum sampled interior electric field relative to incidence, where available. Neither is a bound on RCS error.

| Host | OS | CPU | Threads | Python | NumPy | SciPy |
|---|---|---|---:|---|---|---|
| H1 | linux | AMD EPYC 9V74 80-Core Processor | 4 | 3.12.14 | 2.3.5 | 1.17.0 |

## Linux repeat of complete cases

[Records](vehicle_linux.jsonl) and [all complex fields](vehicle_linux.npz).

| Test | Host | Currents | Sectors | Wall s | CPU s | Peak MiB | Scratch GB | Residual | Inside | Alerts |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cruise-pec-1.5 | H1 | 19,836 | 1 | 446.54 | 1433.95 | 1697.9 | 1.024 | 7.521e-06 | 0.02354 | 1 |
| seven-pec-3-A | H1 | 9,357 | 2 | 53.27 | 180.73 | 311.2 | 0.337 | 9.172e-06 | 0.1692 | 5 |
| seven-pec-3-B | H1 | 13,017 | 2 | 118.69 | 376.85 | 418.6 | 0.670 | 1.027e-05 | 0.09601 | 2 |

### Against supplied controls

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| cruise-pec-1.5 | 34,644 currents | 1,447 | 99.378 | 0 | 2.1967 | 1 | 0 | 0 | 0.0056948 |

### Mesh differences

B is the finer comparison mesh. No truth field is available. The two-channel row is a subset of the four-channel row. The CSV counts each sample once.

| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| seven-pec-3-A all | seven-pec-3-B | 2,829 | 90.385 | 19 | 6.3558 | 67 | 17 | 36 | 0.0060567 |
| seven-pec-3-A VV HH | seven-pec-3-B | 1,442 | 94.730 | 5 | 4.9496 | 6 | 3 | 8 | 0.0060567 |

## Repeat

Run from `tools/FULL_WAVE` in the repository. Recreate the retained report with `python -m checks.vehicle_report` offline. To reproduce new measurements on either system use the commands below. The first command needs Git access to the public repository.

~~~sh
python -m checks.vehicles fetch
python -m checks.vehicle_runs review
python -m checks.vehicle_runs fine
python -m checks.vehicle_runs seven-pec-3-A seven-pec-3-B seven-all-3-A seven-all-3-B
python -m checks.vehicle_runs seven-pec-6-A seven-pec-6-B seven-all-6-A seven-all-6-B
python -m checks.vehicle_runs seven-pec-10-A seven-pec-10-B seven-all-10-A seven-all-10-B
python -m checks.vehicle_runs layer-3-A layer-3-B
python -m checks.vehicle_report local
~~~

A single tag also works, for example `python -m checks.vehicles seven-all-10-B plan` for the estimate and `python -m checks.vehicle_runs seven-all-10-B` for the actual solve. The driver tests the GRIM archive after timing and prints compressed fields for CI. Local grids and the fresh score files are in `scratch/vehicles`. The full-scale timings can take hours. Use a local drive with free space for the forecast or accept a possible cap refusal. A preflight estimate is never counted as a solve.
