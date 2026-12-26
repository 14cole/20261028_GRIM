# GHOST solver and feature workflows

For wheel installation, clean source archives and release checks, see
[distribution and installation](DISTRIBUTION.md).

Open `Launch_GHOST_GUI.bat` to start GHOST. For guided propagation and diffraction around circular cylinders, see the
[traveling- and creeping-wave study](studies/surface_waves/README.md) and
the [PEC cylinder step diffraction benchmark](studies/creeping_wave_step/README.md).

BOR controls include a bounded coefficient cache for compressed solves. See
[BOR controls and angle conventions](BOR_PERFORMANCE.md) and the shared
[driver workflow](#local-and-hpc-drivers) for local/HPC transfer.

| Folder | Contents |
| --- | --- |
| `ghost_backend/twod/`, `bor/` | 2-D and body-of-revolution solvers. |
| `ghost_backend/linalg/`, `compressed/` | Factorization, sweep reuse, matrix compression, and RAM forecasts. |
| `ghost_backend/assembly/` | Feature placement, field combination, body estimates from a mesh, and assembly validation. |
| `ghost_backend/io/` | Dataset loading, export, and filename operations. |
| `ghost_backend/runs/`, `execution/`, `hpc/` | Run configuration, CPU resources, provenance, and batch scheduling. |
| `ghost_backend/ui/` | Desktop geometry and solver controls. |
| `ghost_backend/data_tools/` | Dataset subtraction, joining, renaming, conversion, and their GUI/CLI. |
| `ghost_backend/geometry/` | Geometry loading, materials, mesh checks, rotation, sample geometries, and placement CSV templates. |
| `ghost_backend/validation/` | Analytical references and runtime feature-comparison services. |

The GUI, local/HPC batch launchers, and standalone exploratory script are in
`ghost_backend/`. Native source, libraries, and build tools are under
`ghost_backend/bor/native/` and `ghost_backend/twod/assembly/native/`; runtime support is under `ghost_backend/execution/`.

Batch drivers save new runs under `ghost_backend/results/rcs_runs` or
`ghost_backend/results/rcs_runs_bor` by default. Explicit output paths and saved
configurations keep their selected destinations.

Use the [backend folder map](#ghost-solver-and-feature-workflows) to find solvers, data I/O,
geometry operations, feature assembly, and run management.

The 2D monostatic GUI defaults to the **Automatic** linear solver, corner grading, and
**Find converged mesh automatically**. Threads and memory admission remain
automatic; completed frequencies are saved for recovery and export. Each
new run computes fresh results. Geometry and material checks run automatically
when **Run Solver** is pressed.

On the Solver tab, choose the geometry, units, solver, and scattering mode in
**Model**. Set frequencies and angles in **Sweep**, choose the file destination
in **Output**, and press **Run Solver**. Each completed frequency adds its curves
to the plot. The counter beside the progress bar shows how many frequencies have
finished and stays visible after the run. The `.grim` export contains the full
frequency and angle grid. Use **Save .grim after solving** or **Export Last Result**.
If you cancel after a frequency finishes, its curves stay on screen. Use
**Advanced → Recover Completed Run** to open or export the saved partial result.

For a 2D bistatic pattern, set **Scattering** to **Bistatic**. Choose the incident
azimuths, then choose **List** or **Range** under **Observation azimuth (°)**.
For example, an incidence of 0° and an observation range from 0° to 180° in
1° steps gives 181 receiver directions per polarization. Each incidence shares
its solved fields across all receiver directions. On a multi-frequency sweep,
GHOST can run eligible frequencies together within the CPU, RAM, and scratch
budgets.

Use **Mesh workflow** above **Run Solver** to choose how GHOST selects and checks the mesh.

- **Solve specified mesh** runs one mesh per frequency. For a manual 2D
  monostatic or bistatic run, choose **Polynomial order** and **Mesh density** directly
  above the run button. For example, select **P3 (cubic)**, **Panels per
  wavelength**, and enter **10**. **Use geometry settings** uses the file's
  segment densities. **Panels per primitive** applies a fixed count to each
  drawn primitive before grading. Overrides apply only to the run, and results
  are marked uncertified. For a fixed bistatic mesh, **Advanced → Linear solver**
  defaults to **Dense**. Choose **Compressed** if the matrix is too large for
  available RAM. Both use double precision and support P1, P2 and P3 with
  global sizing. To check convergence yourself, increase the panel
  density at the same order and compare both complex polarization fields
  across the requested receiver angles.
- **Check specified mesh** compares that mesh with a finer copy and publishes
  the finer result only if both polarizations pass. This preserves the selected
  backend and polynomial order for monostatic. Bistatic checks use Dense P1.
  Local monostatic sizing can retry Global sizing if needed.
- **Find converged mesh automatically** enables the 2D monostatic
  P2/P3 candidate search, refinement, and P1 fallback when needed.

For 2D monostatic runs, **Advanced** also contains the linear solver choice
(**Automatic**, **Dense**, or **Compressed**), global or local material sizing,
corner grading, the minimum-density check for single runs, the accuracy/performance
report, and boundary-density tools. Switching mesh workflows
preserves the backend, grading, and manual mesh settings. **Comparison target**
appears in Advanced for workflows that compare meshes.
A mesh comparison measures numerical agreement, not physical-model validity.
See [run profiles](RUN_PROFILES.md) for setup details and speed tradeoffs.

In Geometry, **Segment tools** contains corner/junction selection, refinement,
and direction reversal. **Add surface material** offers constant impedance,
CSV impedance, and thin dielectric layers (2D only). Select compatible conductor
segments and one impedance row to enable **Assign material**. These menus retain
the existing editing actions without dedicated buttons for each action.

In Geometry, **Validate** opens a report with counted **Errors** and **Warnings**
tabs. **Information** appears when there are notes, including a single count for
segments joined at both ends. The report opens on the most severe finding. Scroll
to read every reported finding or click a row number to locate its segment.
The geometry checker reports up to 30 intersecting primitive pairs per validation
and displays a warning when it reaches that limit.

Mouse-wheel scrolling over GHOST dropdowns and numeric fields does not change
settings, even when focused. Use clicks, typing, or keyboard arrows to edit;
opened dropdown lists retain normal scrolling.

Both 2-D monostatic batch scripts expose the same choices in their CONFIG blocks:

| Setting | Recommended default | Alternatives and behavior |
| --- | --- | --- |
| `FACTORIZATION` | `"automatic"` | Selects an admitted backend for each mesh using its size, formulation and storage forecast. Explicit `"dense"` and `"compressed"` stay fixed. Legacy `"auto"` means Dense. |
| `MESH_STRATEGY` | `"adaptive"` | Adaptive certification selects polynomial meshes. `"local"` and `"global"` use the manual order. |
| `BASIS_ORDER` | `1` | Choose 1, 2, or 3 for local/global meshes. Ignored for adaptive meshes; the GUI displays **Automatic**. |
| `MESH_GRADING` | `True` | Grades corners, open ends, and material junctions. |
| `MESH_CERTIFICATION` | `True` | Checks mesh convergence before certifying a result. `False` is **Survey — mesh convergence not checked**; adaptive survey uses a single P1 reference mesh. Other quality checks still apply. |
| `PANELS_PER_WAVELENGTH` | `None` | Positive run-only wavelength density on all primitives, such as 10. |
| `PANELS_PER_PRIMITIVE` | `None` | Positive run-only panel count for each primitive before grading. Use only one density override. |
| `ENFORCE_MESH_DENSITY` | `True` | Keep the minimum panel density. Disabling it or overriding a density requires an uncertified global or local mesh. |

Local and HPC run summaries print these choices, and saved execution profiles
carry them into workers and resumed runs. These controls apply to 2D monostatic
solves; bistatic and BoR keep their own settings. See [running 2D solves](RUN_PROFILES.md).

For 2D batch sweeps, edit the CONFIG block of `run_local_monostatic.py` or
`run_hpc_monostatic.py`. BoR drivers also accept
`--config path/to/settings.config.json` (with `"driver": "bor"`) and
automatically load an adjacent file with the same stem and the `.config.json`
suffix. Each BoR driver declares its accepted setting names in `_CONFIG_KEYS`;
omitted settings keep its defaults. Portable HPC bundles package BoR requests.

The recommended desktop workflow is the top-level GRIM application. Its
**GHOST** tab embeds the same `ghost_backend/run_gui.py` workspace and the same
2-D/BoR numerical implementation found here; no solver is duplicated.

The 2-D diagnostic API defaults to `auto`; `direct` and `experimental_cpu`
remain available to Python callers for tests and diagnostics. NumPy and SciPy are required for
numerical methods and condition-number checks.
BoR supports its separate optional native streaming kernel.
BoR also has [bounded aspect batches, incident-basis reuse, and experimental
compressed modal assembly](BOR_PERFORMANCE.md), with separate controls in
the BoR solver options and local/HPC driver configurations.

In the Solver tab, select **BoR** under **Model**. Under **Sweep**, enter the
radar **Azimuth** and **Elevation** using **List** or **Range** for each.
Elevations range from -90 to +90 degrees; azimuths may cover any one turn, such as
0 to 360 or -180 to 180 degrees. The body axis is horizontal with its nose
toward azimuth 0. Elevation defaults to 0 for a single horizontal cut.
The setup check reports the output grid size. The solve computes all unique
body aspects needed by that grid, then exports one monostatic `.grim` with
the requested azimuth/elevation axes and radar-frame VV, HH, and VH channels.
The embedded body model and geometry remain available for feature placement.
Assembly consumes this completed grid; it does not solve additional elevations.

The [phase and quadrature guidance](NUMERICAL_METHODS.md) describes corrected
2-D complex phase, bounded BoR near storage, and quadrature convergence
checks. Read the phase-compatibility notes before combining legacy complex
exports with newly generated results.

2-D assembly supports three optional native libraries in
`ghost_backend/twod/assembly/native/`: the kernel-table evaluator, the
far-field block quadrature and scatter, and the near-pair arithmetic of the
close-pair box recursion and the thin-gap moments. For identical quadrature
nodes and weights, the first two match the NumPy path bit for bit within
the kernel table. Native far integration uses one rule per tile. See [separated panel
integration](NUMERICAL_METHODS.md#separated-panel-integration).
The near-pair library takes its Hankel, Bessel, logarithm and arctangent values
from NumPy/SciPy and matches the NumPy path bit for bit everywhere. All are
skipped when they cannot load. The checkout includes Windows x64 and Linux
x86-64 libraries beside their loaders. For standalone installation, see the
[package instructions](DISTRIBUTION.md#optional-python-packages).
After editing `table.c`, `far.c` or `near.c`, run
`py ghost_backend/twod/assembly/native/build.py`. Both native builders discover
MSYS2 UCRT64 in its standard Windows location and accept `--compiler` and
`--output-dir`. They compile to a temporary file, check it in a fresh process,
and replace the previous library only after validation succeeds.

To reproduce the published Windows x64 far DLL, use the original Git
line endings and a separate output directory. Run from `tools/GHOST`
on Linux x86-64 or Windows x64. An explicit `--compiler` can name a Zig
0.13.0 executable in place of the Python package.

```sh
python -m pip install ziglang==0.13.0
python ghost_backend/twod/assembly/native/build.py --reproduce-windows-far --output-dir build/verify
```

The release recipe restores the recorded COFF timestamp and verifies the
source and binary SHA-256 values in `NATIVE_LIBRARIES.json`. Windows also
loads the rebuilt DLL and checks its exports before publishing the copy.
Cross-building on Linux only checks the bytes. Run the regression suite
and `python scripts/benchmark_twod_asymmetric.py foil2 audit` on Windows
to exercise the installed native path.

Build the native BoR sampler on the worker machine with:

```powershell
py ghost_backend/bor/native/build_kernel.py
```

On Windows, install MSYS2 in its default `C:\msys64` location, open the
**MSYS2 UCRT64** terminal, and install the compiler with:

```bash
pacman -Syu
pacman -S --needed mingw-w64-ucrt-x86_64-gcc
```

If the first update asks you to close the terminal, reopen **MSYS2 UCRT64**
and run both commands again. The build script discovers the default UCRT64
compiler automatically; no global PATH change is required. Verify from this
folder with `py ghost_backend/bor/native/build_kernel.py` and restart Python workers.

The build enables OpenMP outer-loop parallelism when the compiler supports it
and automatically retries a portable serial build otherwise. Use
`--no-openmp` to request the serial build explicitly. Result metadata reports
`stream_sampling_backend=native_c` or `numpy`, so production runs do not hide
which path was active.

Bounded far-block streaming is available for PEC/IBC, homogeneous dielectric
PMCHWT, simple coated-PEC bodies, and partial, layered, or banded junction
systems. The budget is enforced across every simultaneously retained self and
rectangular cross-surface block. Peak planning separately includes cached
junction projections and direct near/junction operators, which remain resident
when the far field is streamed. Result metadata records the sampling backend
for each medium side/mapping (a lossy material side uses the complex-wavenumber
NumPy sampler).

## CPU performance and memory

The Windows and Linux CPU paths use the existing NumPy/SciPy stack; these
optimizations require no additional Python package or higher minimum version.
The mesh, precision selection, integration tolerances, retained modes, and
physical acceptance checks keep their existing meanings.

* In-memory 2D CPU Dense solves can use two smaller LU factorizations
  for reflection-symmetric systems starting at 3,072 unknowns. GHOST
  checks the assembled matrix and verifies solutions against the full
  system. Set `GHOST_2D_MIRROR_LU=0` before launch to compare with full LU.
  See [reflection symmetry](NUMERICAL_METHODS.md#reflection-symmetry-in-2d).
* RAM-constrained CPU Dense runs can automatically keep the full original
  matrix on temporary disk, use smaller angle batches, and omit an optional
  second polarization matrix. All requested angles and full residual checks
  are retained. Fast local scratch helps; disk I/O can trade speed for lower
  RAM use. Existing `auto`, `memory`, and `disk` settings remain available.
* Mesh certification requires the base and refined panels to be within the
  quadrature's qualified electrical-length range. Adaptive meshing enforces
  that range after corner grading. Explicit panel counts remain unchanged;
  an unqualified fixed mesh must be made denser before certification.
* 2-D bistatic batches share bounded observation weights. Compressed dielectric
  coefficient queries fuse common kernel work and reuse the existing angular
  compression hint across compatible frequencies. Near coefficient storage is
  capped at 16 MiB in RAM, with larger stores using automatically removed
  temporary files; polynomial integration works in bounded batches. Integer
  near-pair plans still grow with the number of interactions.
* BoR near coefficients combine duplicate nodal destinations while preserving
  source impedance weights and independent reciprocal-pair diagnostics.
  Compressed far blocks retain a shared basis when that reduces storage.
  Angular projection selects complex products, packed real products, or
  DCT/DST evaluation of the same folded quadrature, including their scratch
  memory in the chunk allowance.
* Large material BoR systems can use the existing checked hierarchical
  factorization with dense fallback. Rectangular cross-surface storage can
  compress well-separated tiles only after checking every original tile's
  coefficients; nearby tiles remain dense. Mode ranges and temporary disk
  spilling remain available. Closely spaced layers may offer little compression.
* Hierarchical factorization uses bounded matrix panels and shared solve
  destinations. GMRES retains both orthogonalization passes while avoiding
  repeated copies of the growing conjugated basis.
* Batch planning reads CPU allocation once per plan and reuses each candidate's
  thread reservation across its proposed schedules. A new plan reads current
  allocation again; exhaustive searches avoid repeated OS and optional-import
  work without changing their scheduling choices.
* GUI and local/HPC BoR results use shared float64 sample arrays through
  certification and export. Public Python calls still return ordinary lists
  unless wrapped in `ghost_backend.twod.samples.compact_samples()`. GRIM
  formats, channel ordering, amplitudes, phase, and diagnostics are preserved.

Runtime reports retain the original main-process RAM measurement and add
parent-plus-worker samples. Shared pages can be counted more than once in
those sums. Windows private committed memory, when available, is reported
separately from resident RAM. These samples include other concurrent work and
are not an exclusive allocation peak.

### Reproducing the 2D checks

From `tools/GHOST`, run `python -m unittest discover -s tests -v` for the
numerical, storage, recovery and export regression tests. Its
`test_twod_exact.py` compares Dense and the FMM with the exact fields of solid
and coated round cylinders. Run
`python studies/surface_waves/curve_convergence.py` to compare cylinder
amplitude and phase with an analytical solution as the contour is refined.

For a before/after performance comparison, use the same
`scripts/benchmark_twod.py` in both checkouts. First run
`python scripts/benchmark_twod.py mixed --save reference.npz` in the
baseline checkout, then use `--reference` with that file in the revised
checkout. The script checks all returned complex fields and the existing
quality gate. Use `--help` for the other cases. Run each trial in a new
process, keep thread counts and native libraries identical, and report
median time and peak RSS. Linux RSS includes the process and native
libraries. Fixed-mesh timings do not establish mesh convergence.

For the bundled airfoil, use `airfoil` for the 2 GHz specified P2 example
from [Running 2D solves](RUN_PROFILES.md), or `airfoil-checked` to run the
independent 2 GHz P1 mesh comparison at the file's original density. Both
use 180 looks and both polarizations. The checked run publishes the fine
mesh only after both channels pass. It requires substantially more RAM.
For example, from this folder run

```sh
python scripts/benchmark_twod.py airfoil --threads 3
python scripts/benchmark_twod.py airfoil-checked --threads 3
```

The lighter `airfoil-disk`, `airfoil-compressed`, `airfoil-cubic` and
`airfoil-bistatic` cases run at 0.5 GHz. The `step-mixed` case adds a
separate impedance strip to the stepped PEC contour in memory. The
regression suite also checks the airfoil's mirror symmetry, stored
complex amplitudes and cut ordering, and rotation of the stepped scene.

### Asymmetric 2-D compression benchmarks

Run one timing per process. The following commands compare 72 monostatic
looks in both polarizations on a cambered version of `airfoil.geo`. The
script deforms every occurrence of shared endpoints in memory and disables
reflection splitting. Use `foil` for the lower frequency, `step` for the
stepped PEC contour or `trap` for a skew magnetic dielectric quadrilateral.
Use `foil3` (2 GHz), `step2` (265 GHz) or `trap2` (42 GHz) for larger cases.
The compressed report includes per-operator geometry queries, coefficient
counts and the fraction of a full matrix requested. When
`shared_query_targets` is two, both operators report the same shared
requests. Count that work once when comparing sampling strategies.

```sh
python scripts/benchmark_twod_asymmetric.py foil2 dense --save dense.npz
python scripts/benchmark_twod_asymmetric.py foil2 compressed --reference dense.npz
python scripts/benchmark_twod_asymmetric.py foil2 audit
```

The audit retains all compressed solutions and checks them against every
row of the independently assembled dense matrix. It requires enough RAM for
a full in-memory dense solve. A channel's field error is its maximum complex
amplitude difference divided by its own dense peak. The audit fails above
`1e-10` on that metric or `1e-12` on either full-matrix backward error.
Use the separate single-method commands to measure elapsed time and Linux
peak RSS. For changes between revisions, run the same driver in both source
trees with identical thread settings. These fixed-mesh checks isolate algebraic
error. Mesh convergence requires a separate refinement study.

### Far integration and iterative solver experiments

Run these from `tools/GHOST` with the native 2-D kernels installed.

```sh
python scripts/check_twod_far_quadrature.py
python scripts/benchmark_twod_matrix_free.py small --stream-solve --steps 240
python scripts/benchmark_twod_matrix_free.py large --stream
```

The quadrature check compares separated panel blocks with direct Hankel
evaluation at 48 Gauss nodes on each panel. It fails above a scaled error
of `1e-12`. The GMRES benchmark takes the first physical right-hand side
of a checked compressed solve. It measures restarted GMRES with a leaf
block Jacobi preconditioner. Use `--stream` to also time one matrix product
by regenerating coefficient tiles and `--stream-solve` to iterate with
that product. Regeneration can be very slow on large cases. Inspect
`converged`, the true residual and the solution difference in the JSON.
The reference operator and inverse stay resident for comparison, so
process RSS includes both. The benchmark never publishes iterative
results or changes the production solver.

## Thin-layer and reactive-sheet qualification

Enter thin-layer thickness in the drawing’s geometry units (inches or meters).
For example, a 20 mil film uses `0.020` in an inch drawing.

The 2-D thin-dielectric model is a first-order thickness approximation. Along
with thickness and curvature checks, it compares local reflection/transmission
and guided-wave dispersion against an independent finite-thickness slab. Cases
outside these local comparison limits require explicit bulk geometry. Matched
guided waves inside the thin-layer expansion's domain enter the mesh-size
estimate and the achieved-resolution check. Higher spatial-frequency modes
outside that domain remain unchecked and are identified in the report.
The solve report shows these comparisons separately from mesh convergence:
passing local slab checks does not establish the full geometry's error against
a bulk model, especially near resonances or open ends.

BoR transmitting impedance sheets use both local surface-wave branches when
planning the meridional mesh. Unresolved surface waves cannot receive a mesh
certificate. Oblique-incidence modal convergence also accounts for the
surface-wave azimuthal bandwidth; exact axial incidence retains its single
azimuthal order. These prerequisites preserve panel, mode and memory limits,
so a strongly reactive sheet may need explicit refinement or exceed available
resources instead of receiving a certificate from an unresolved mesh plateau.

## GPU scope

Configured 2-D solves, including GUI, driver, survey, and certified entry points,
currently select the CPU backend. Setting `GHOST_DENSE_BACKEND=gpu` does not
change that execution profile. GPU support exists only in the low-level dense
linear-algebra diagnostic functions, using optional CuPy and a cuSOLVER health
check; it is not a production solver acceleration option. Release condition
estimates and the configured CPU assembly/factorization path use SciPy.

## Standalone GHOST

Run commands from this folder:

```powershell
py ghost_backend/run_gui.py
```

On Windows, `Launch_GHOST_GUI.bat` first changes to this folder and then opens
the same workspace.

## Local and HPC drivers

Edit the configuration block in the relevant driver. From `tools/GHOST`, run one of:

```powershell
python ghost_backend/run_local_monostatic.py
python ghost_backend/run_local_bor.py
python ghost_backend/run_hpc_monostatic.py
python ghost_backend/run_hpc_bor_monostatic.py
```

Use `python`, not `py`: the scripts' `#!/usr/bin/env python3` line makes the
Windows `py` launcher pick the Microsoft Store `python3` alias, which exits
without running anything.

These four scripts hold only user parameters. Their workflow, scheduling and
worker code lives in `ghost_backend/hpc/bor_driver.py`, `hpc/twod_driver.py`,
`runs/local_bor_driver.py` and `runs/local_twod_driver.py`. Like an HPC run,
a local run freezes a copy of the backend and of its parameter script in
`<run_dir>/runtime` and `<run_dir>/driver_configured.py`, so editing the
checkout while a sweep runs does not affect it.

The 2-D production path co-solves VV/TE and HH/TM and writes them into one
GRIM artifact per geometry/frequency. The BoR path produces a combined
body artifact after its per-frequency restart units complete.

New `.grim` archives use GRIM format version 2: the solver's raw complex
far-field amplitude is stored once as `rcs_complex` (with the
`grim_format_version`, `storage_kind` and `storage_domain` framing GRIM itself
writes), and GRIM and GHOST derive power and phase from it under
`units.rcs_linear_quantity`. The archives are about a third smaller than the
version-1 layout and GRIM loads them faster in less memory. Set
`GHOST_GRIM_FORMAT_VERSION=1` (or pass `format_version=1` to
`export_result_to_grim`) to restore the version-1 layout with `rcs_power`,
`rcs_phase`, `rcs_amp_real` and `rcs_amp_imag` for older GRIM installations.
Every GHOST reader loads both versions.

Each newly prepared HPC run contains its own `runtime/ghost_backend` source
and native-kernel snapshot. The saved worker and generated Slurm scripts use
that snapshot, so editing the original CONFIG block or updating the checkout
cannot alter an already prepared run. Keep the `runtime` folder with the run.
The snapshot is still integrity checked; changing it invalidates that run.
Python, NumPy, SciPy and their numerical build configuration must remain
compatible between submission and workers. Kernel-release and processor
labels are recorded as host information rather than compatibility requirements.

BoR workers refresh resource estimates inside their compute allocation and
bind each solve to its selected backend, CPU count and memory reservation.
Submit-host estimates are planning hints, not worker memory reservations.

BoR TYPE 1 sheets and connected sheet/PEC profiles export their complete
solved profile and radar response. Sheet-containing artifacts identify their
profile as a sheet and cannot be used automatically as an opaque body surface
for feature placement or shadowing. Geometry/export compatibility is checked
before solving; ordinary conductor and dielectric body exports retain their
feature-surface workflow.

See:

- [driver configuration](#local-and-hpc-drivers) for local/cluster operation and resource controls.
- [GEOMETRY_INPUT_CHEATSHEET.md](GEOMETRY_INPUT_CHEATSHEET.md) for `.geo`
  boundaries, regions, materials, winding, and units.
- [BoR conventions](BOR_PERFORMANCE.md#geometry-and-angle-conventions) for BoR geometry, polarization,
  phasor, loss, and RCS conventions.

## Feature assembly service

The GRIM Assembly form and automation wrapper both call
`ghost_backend/assembly/workflow.py`. `ghost_backend/assembly/place_features.py` remains a thin
settings-based wrapper for unattended work. Source certificates, solver-version
tags, and feature/surface manifests are normally advisory. Explicit phase,
amplitude, time-sign, and polarization conventions must be compatible; missing
supported declarations are recorded as assumptions. Numerical units, fields,
axes, and placement geometry are checked. Strict library metadata and certified-body profiles
are optional. Only an explicitly selected strict profile or a large workload
review requires a warning acknowledgment. The GUI uses the same placement,
phase, expansion, and shadowing implementation.

The integrated tab supports editable placements, point rows/circles/polyline
patterns, line paths, explicit surface projection and normal derivation,
body-only baselines, exact stored-grid subsets, and body/feature/total response
comparison. Newly selected BoR bodies can generate their own bounded-error
shadow mesh. The integrated [Assembly workflow guide](../../GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md) describes the user workflow.
The 2-D `amplitude_version` is advisory during subtraction and line loading.
Operations record convention assumptions without inferring a field conversion.
Feature responses need no "delta" tag or declaration: any response with the
physical 2-D (line) or cavity-frame 3-D (point) convention, compatible units,
and grids is accepted. A different phase origin or normalization is still
rejected. Older files tagged `power_domain="delta_amp_sq"` /
`rcs_domain="delta"` are converted to standard samples when they are read;
`declared_coherent_delta` arguments are deprecated and ignored, and
`tag_as_delta` is a deprecated no-op.

FREDDY nominal IBC and dielectric CSVs store frequencies in Hz and are readable
with or without headers. GHOST converts Hz to its internal GHz scale and
preserves signed complex material values. Analysis/uncertainty CSVs are separate
from nominal material tables.

Create and check a reviewed feature-response sidecar with:

```powershell
py ghost_backend/assembly/create_feature_manifest.py create --help
py ghost_backend/assembly/create_feature_manifest.py check --help
py ghost_backend/assembly/create_feature_manifest.py create-surface-binding --help
py ghost_backend/assembly/create_feature_manifest.py check-surface-binding --help
```

For `validated` libraries this is now an evidence-binding and integrity tool:
it consumes the full-wave validator report, re-hashes all four case artifacts,
and proves that the assembled prediction used the exact response. Team review
is still required because software cannot establish external-solver
independence or mesh convergence. The supplied ghost_backend/validation/reconstruction.py compares independent full-wave evidence; use its --help for the supported input format.

Use `python ghost_backend/data_tools/run_cli.py subtract OPN FRD Deltas` for
OPN-FRD 2-D feature responses (written with standard tags). General joins and dataset conversion use the same
CLI. See [the CLI command definitions](ghost_backend/data_tools/run_cli.py).

## Material and IBC files

Use headered, comma-separated `.csv` files with frequency in Hz, following the
[shared GHOST/FREDDY file format](MATERIAL_CSV_FORMAT.md). FREDDY material
and nominal IBC exports can be used directly. The geometry editor validates
CSV selections before adding them. Space/tab-separated tables, headerless
CSVs, and implicit `mat.<flag>` references are not accepted.
