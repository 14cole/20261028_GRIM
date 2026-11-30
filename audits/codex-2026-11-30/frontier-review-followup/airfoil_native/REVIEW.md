# Mesh refinement on the stock airfoil in native GHOST

The archived 5 GHz Standard field agrees with a separate, spatially finer GHOST solve to 4.37e−6 TE and 8.79e−6 TM. The independent P4 conforming finite-element field agrees with the finer GHOST field to 1.87e−5 TE and 5.19e−5 TM. At 15 GHz, spatial refinement changed the released GHOST field by 2.01e−6 TE and 7.36e−6 TM. Use these as cross-method differences for this geometry and angle grid. A single refinement of either method supplies no universal error bound.

## Input and native configuration

The source geometry is the literal repository `airfoil.geo`, 350 directed line segments grouped under 19 named boundaries, with two complex magnetic dielectrics and four three-way junctions. Input SHA-256 is `b167517986a9d549b024b16f37c692e0ece3382bdcaaf35fe1a036a3c5a82d70` and Git blob is `dc9e7a5279ef4d8415a400e1630ac4086391df46`. All comparisons use inches, VV/TE and HH/TM over −90 through +89 degrees in steps of one degree. The metric is maximum absolute difference divided by the peak of the comparison field for that channel. No fitted amplitude or phase factor is applied.

The release arrays under `release/` came from the Linux desktop job on `cfd8b3fd6e89789a05a7672292d9acb982bc5739`. Their evidence commit was `714981170c499487b247efff27b2a7bdf22c325f`. Archived earlier Automatic solves and the release exports use the same 1,334 and 3,744 panel counts. The release worker's Standard check compared P2 and P3 on exactly the same panels and published P3. Normalized changes were 1.03e−5 TE / 3.48e−5 TM at 5 GHz, and 2.01e−6 TE / 9.27e−6 TM at 15 GHz.

For the fresh checks we kept every input byte and all material assignments, generated distinct panel breakpoints on the submitted primitives, and solved fixed P3 Galerkin equations with the production GHOST code at `394f7826bd80e69c71cd0d749424bcf45331c0be`. Git identifies only a UI change under the GHOST backend between the release execution and current source. The complete numerical twod and compressed subtrees are identical. The native hp panelizer enforces the maximum panel length used by its quadrature. We deliberately disabled endpoint grading in the fixed controls to use a different panel distribution from release, which had grading enabled. We decreased the coarsening of the submitted 20-points-per-wavelength primitive counts from eight to five at 5 GHz and to six at 15 GHz. These are implementation factors applied before quadrature constraints and per-primitive rounding, so the actual panel counts in the table describe the resulting mesh. Compressed double-precision solutions used strict system quality gates, condition estimates, one Linux CPU and one thread. The low-level fixed-mesh entry point omits Automatic's solve-pair search. The 5 GHz control solved all submitted right-hand sides directly. For 15 GHz we kept the native Automatic right-hand-side compression with a-posteriori residual checks. The archived release jobs used the same Automatic right-hand-side setting. These workload differences preclude a matched speed comparison.

| Frequency | Release panels / largest unknowns | Refined panels / largest unknowns | Release vs refined TE / TM | Refined job wall / peak RSS |
|---|---:|---:|---:|---:|
| 5 GHz | 1,334 / 6,100 | 1,936 / 8,860 | 4.37e−6 / 8.79e−6 | 114.13 s / 824.6 MiB |
| 15 GHz | 3,744 / 17,086 | 4,830 / 21,994 | 2.01e−6 / 7.36e−6 | 309.85 s / 2,252.1 MiB |

At 5 GHz the largest TE discrepancy is at +40°, TM at −90°. The refined solve reached 3.50e−14 maximum linear residual. The P3 FEM fields at successively finer volume resolutions disagreed with the finer native fields by 7.07e−4 / 1.04e−3 and 1.64e−4 / 1.92e−4. The P4 comparison then reached 1.87e−5 / 5.19e−5. The accepted native mesh is considerably closer to the refined one than the P3 FEM comparisons. At 15 GHz the largest TE discrepancy is at +46°, TM at −90°. The refined native solve reached 1.62e−14 maximum residual. P3 FEM at four points per wavelength and three grading layers differs by 1.887e−3 TE / 2.068e−3 TM against refined GHOST. The larger P3 FEM run at five points per wavelength and one grading layer reduced the discrepancy to 0.0005836 TE / 0.0006202 TM against refined GHOST over all 180 angles. That run used 416,991 unknowns, 697.37 s and 4,426.9 MiB, after the initial 4 GiB limit stopped the same mesh. Both spatial density and grading depth changed. The native reference change is far smaller. Underlying true-field error remains unknown.

The optional panel preview in the fresh-job log runs with default grading before entering the fixed solver's ungraded execution context. At 15 GHz it predicted 4,838 panels, compared with 4,830 in the actual solve metadata. A dry run of both exact settings reproduces those counts in `results/panel_grading.json`. Every result in the table uses actual solver metadata.

## Reproduction

Set `MAIN` to an export of the stated GHOST source commit (including `tools` and `GRIM_Backend`). Set `FEM_RESULTS` to the sibling volume research results. The two `.grim` files are unmodified exports. Each `.npz` contains complex amplitudes and the complete angle vector. `summary.json` scores both normalization directions against release and scores the complete FEM fields against the finer native fields.

```sh
mkdir -p results
taskset -c 2 python bounded.py results/5-c5 python native.py "$MAIN" inputs/airfoil.geo 5 5 3 compressed results/5-c5
taskset -c 2 python bounded.py results/15-c6 python native.py "$MAIN" inputs/airfoil.geo 15 6 3 compressed results/15-c6 --rhs auto
python score.py --fem-results "$FEM_RESULTS"
python check_mesh.py "$MAIN" inputs/airfoil.geo
```

The monitor records full process lifetime, samples tree RSS every 50 ms and stops a job above 4 GiB or 1,100 seconds. Concurrent FEM jobs used other cores; these single samples are unsuitable as speed comparisons. Historical release runs used automatic thread selection. Windows and a physical 32 GB machine were untested in this refinement.
