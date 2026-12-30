# Running 2D solves

The GHOST solver tab separates the choice of the mesh from the linear solver.
Automatic is the default linear-solver policy for 2D monostatic runs. Dense and
Compressed remain explicit Advanced choices. Changing the mesh does not reset
the selected backend, manual polynomial order, or corner grading.

## What you choose

| Setting | Values |
| --- | --- |
| Geometry and units | A `.geo` file or the Geometry tab; inches or meters. |
| Frequencies | A list or a start/stop/step sweep in GHz. |
| Azimuths | A list or a start/stop/step sweep in degrees. |
| Scattering mode | Monostatic, or bistatic with a separate observation azimuth list or start/stop/step range. |
| Mesh | Automatic; Fixed, compared with a finer mesh; Fixed, not checked. See below. |
| Comparison target | Standard, or tight (1% maximum complex change) for the base/fine comparison. The dB and phase changes are compared where the pattern is above -30 dB of its peak (deep nulls are judged by the complex change). |

## The mesh in the GUI

**Mesh** is directly above **Run Solver**.

- **Fixed, not checked** is the usual choice for 2D monostatic runs. It keeps every
  drawn point and divides the pieces between them by the geometry's N values, or 20
  panels per wavelength where N is 0. Set the
  polynomial order beside the mesh density for a 2D monostatic or bistatic run. It solves
  one mesh per frequency with `mesh_convergence_certified=false`. Condition
  estimation, residual checks, and quadrature checks apply to every solve.
- **Fixed, compared with a finer mesh:** solve that mesh and a finer copy at the same
  polynomial order, using the selected linear solver. Publish the finer result
  only when both polarizations pass the existing comparison criteria. Failed
  Local sizing can retry Global material sizing, with the same backend.
- **Automatic:** eligible cases start with P2/P3 candidates, coarsened from
  512 reference panels on;
  comparison failures can trigger refinement and a P1 reference fallback.
  This option applies to 2D monostatic runs only. BoR and bistatic have the
  two fixed choices. Bistatic mesh checks use Dense P1.

Mesh agreement is numerical evidence for the requested fields and tolerances;
it is not proof that the geometry or material model represents the real object.
The reported certificate and quality metadata retain their existing meanings.

The order and sizing of a fixed mesh are retained when visiting
Automatic and restored when returning. Monostatic mesh checks preserve the selected
linear solver. Bistatic mesh checks use Dense P1 and restore the manual choices
when you return to **Fixed, not checked**. Monostatic Automatic may select different
backends as mesh size changes;
explicit Dense and Compressed requests remain fixed. Backend-specific details and
fallbacks remain part of the chosen solver. There is no universal fastest backend.

For an already validated mesh, select **Fixed, not checked** and match its
polynomial order and density. Global or local sizing and corner grading are in
**Advanced**.
An existing certified result's refined mesh is not automatically reused.
Leave the linear solver on Automatic for budget-aware selection, or compare explicit
Dense and Compressed on the same mesh and frequency for your particular workload.
A larger single P1 solve can take longer than an automatic checked P2/P3 pair.
The GUI makes no promise that an unchecked solve is the fastest configuration.

For a manual density study in **2D monostatic or bistatic**, choose **Fixed, not
checked** and set **Polynomial order** to P2 or P3. Choose one of three settings
under **Mesh density**.

| Mesh density | Effect |
| --- | --- |
| Use geometry settings | Reads each segment's saved N, including mixed settings in one file. |
| Panels per wavelength | Enter a positive count. For example, **10** requests the same mesh as N = −10 on every segment, using the selected global or local material sizing. |
| Panels per primitive | Enter a positive count. For example, **4** starts each drawn primitive with four panels before corner grading. |

The override applies at every frequency in the run. The source file and
Geometry tab retain their original values.

For the difference of two runs, such as a panel with a gap less the same panel
without it, solve both with **Fixed, not checked** and the same settings. With P3 and
**Local material sizing**, the usual choices, all sides away from the gap then get the
same panels in both runs, if the drawing without the gap keeps the two points where the gap's
walls meet the skin. Automatic can give them different ones, and a difference
about 80 dB or more below the panel's own return can then be several dB off.
`NUMERICAL_METHODS.md` has the measured errors.

In **Advanced**, **Enforce minimum panels per wavelength** is checked by default. Clear it to
try explicit counts below the usual floor. A warning about `|k|L > 3` means
at least one panel exceeds the calibrated electrical length. Its field can
be inaccurate even with a small residual. If quadrature fails, increase the
panel density. To judge convergence yourself, keep order and grading fixed,
increase the chosen density, and compare both polarizations over the angles of interest.
Each run is exported as uncertified.

The two 2-D monostatic batch scripts start with the same fixed mesh as the window. Batch
configuration field names and solver entry points are unchanged. New profiles use
`factorization="automatic"`; older versions cannot read that new value. Saved explicit
Dense/Compressed choices are preserved.

## What is automatic

Monostatic runs:

- **Backend.** Automatic first admits candidates against the solve RAM budget.
  It prefers dense LU below 6,000 forecast unknowns and compressed execution
  at or above that size, using an admitted alternative if the preference cannot
  fit. Where Compressed cannot use its [fast multipole operator](NUMERICAL_METHODS.md#fast-multipole-operator),
  the limit is 10,000. This conservative policy is not a universal speed crossover. It does not
  read or write timing history. Adaptive refinements are admitted again.
  When a frequency runs serially in a certified solve, Automatic rechecks Dense RAM and scratch
  requirements on the current mesh if only Compressed was admitted and its hierarchical
  condition estimate stalls before solving for fields. A funded Dense retry uses the
  existing settings and goes through the usual quality and mesh checks.
  When Dense finishes the quadratic pass after that Compressed probe stalls,
  a serial Automatic solve tries Dense first on the cubic pass over the same
  panels if both backends were admitted. Compressed stays available for a
  retryable Dense failure. Frequency workers and batch jobs keep their planned order.
  Before allocating a new regional system matrix, this Dense retry checks the
  additional bytes against its current RAM allowance. The check covers that
  allocation. Automatic also checks new regional matrices when it selects disk-backed
  Dense LU in its original backend list. In an exclusive process, possible pressure at
  the subsequent spool check can trigger an early release of unused heap pages. The
  solver checks the matrix before assembly and the spool workspace when factorization
  starts. Overlapping solves use request-owned memory for the matrix check. Later
  assembly and solve work can still raise the process peak.
  Compressed uses the fast multipole operator from 1,024 unknowns, and the
  hierarchical matrix where that is not possible. Tiles remain for small systems,
  excluded formulations and rejected assembly. Dense uses LU
  unless an explicit hierarchical/launch or legacy timing override requests HODLR.
  BoR retains its existing factor policy.
  Within compressed solving, the planner prices operator storage, inverse
  construction, assembly workspace and angle batches. A tile build reserves RAM
  for new worker processes only when the coefficient provider and execution
  context allow them. A retry in the parent uses the parent's settings.
  The planner continues to account for workers already resident in memory.
  If hierarchical assembly fails, the tile retry must fit its own RAM forecast.
  Retained storage uses
  the remaining reservation after phase workspace, without a 2-GiB minimum.
  The fast multipole operator assembles each polarization alone.
  Paired hierarchical assembly is used only when the active plan admits it;
  otherwise the polarizations are assembled separately. Eligible smaller
  systems may use hierarchical assembly when the tile forecast exceeds the
  reservation and the hierarchical forecast is lower. A reusable polarization
  partner retains its existing representation when it is repriced.
- **Memory.** The current reservation starts from 90% of available physical
  RAM, subject to explicit user and scheduler limits and live physical/commit
  checks. It remains tied to that initial physical allowance; verified growth
  in the operating system's commit limit does not remove the physical cap.
  Assembly sample growth receives incremental checks across concurrent tasks.
  Forecasts are estimates, not guarantees of completion for every geometry.
- **Mesh in the automatic workflow.** An adaptive polynomial mesh: a quadratic candidate with a cubic
  accuracy check, local refinement when the comparison fails, and a global
  linear mesh as the final fallback.
- **Numerics.** Double-precision LU, automatic incident-field basis reuse, and
  up to 256 angles per batch. Large hierarchical interaction lists start from
  a cheaper compression proposal; the probe checks, backtracking and error
  thresholds remain unchanged. Small dense blocks inside the compressed inverse
  can avoid unnecessary mesh retries; they do not select the dense backend.
- **Threads.** Automatic BLAS uses one thread for H-matrix condition probes,
  inverse applications and the full RHS compression/solve operation. Dense LU
  retains its parallel BLAS policy. Explicit numeric BLAS settings remain honored.
  Assembly threads default to the physical cores of the solving
  machine (at most 16), or the per-unit allocation a batch driver computed for
  a scheduled solve. Eligible Compressed tile operators can use up to eight
  worker processes within the assembly and RAM allowances. Frequency workers
  disable nested tile processes. Factorization and
  angle solves choose a BLAS pool by system size within the CPU reservation:
  one thread through 256 unknowns, up to four through 1024, up to eight through
  2048, then the available reservation. Explicit integer `blas_threads` values
  are caps and are never widened. `linear_algebra_execution` records the actual
  library pools used; these thresholds are a policy, not a speed guarantee.
- **Frequency scheduling.** The desktop leaves one available logical CPU for
  other work, with at least one available to GHOST. Fresh headless runs and
  unattended local or Slurm batch runs use the full CPU allocation. CPU affinity,
  Slurm limits and Linux CPU quotas bound the allocation. These are total thread
  budgets shared by concurrently running frequencies. For eligible fresh 2D
  monostatic and bistatic sweeps, the planner chooses the worker count from the requested frequencies,
  CPU budget and RAM needed by the solves and their worker processes. It tries
  smaller pools when needed. Windows supports up to 61 processes in this pool.
  After choosing the worker count, the planner can reserve space for a second
  in-memory Dense matrix so both polarizations share an assembly pass. It funds
  the larger reservations only if every possible group of concurrent frequencies
  still fits. The reservation is the worker's total RAM budget. Certified
  Automatic uses that budget when choosing a backend on a refined mesh, so
  extra RAM can move a later step from Compressed to Dense. The same mesh
  comparison and numerical quality checks apply. Automatic with automatic
  residual storage includes its normal RAM margin, so it can reserve more
  memory than an explicit Dense run.
  When completed fields stay in memory, the scheduler first accounts for the
  fields and active workers. It can fund the larger reservations only when the
  remaining frequencies can all start together. If slots free one at a time,
  only the last frequency can benefit, provided it is eligible.
  Higher-cost frequencies have priority. Before starting 2D Dense frequencies
  together, the scheduler also accounts for their expected temporary matrix
  files on the shared scratch volume. If only one file fits, those frequencies
  can still finish sequentially. The active count can fall below the pool size,
  particularly near the end of a sweep. Concurrent workers share the CPU budget.
  Pooling can finish the sweep sooner even when the first field takes longer
  to appear. With a few large Dense systems, serial frequencies can finish
  sooner because each factorization can use more BLAS threads.
  This also applies to thin magnetic films when Automatic selects in-memory Dense.
  To compare schedules in the Python API, use `run_fresh(..., frequency_workers=1)`.
  Small sweeps and sweeps that cannot fit two frequencies run sequentially.
  BoR automatic sweeps use up to two frequency workers. Results retain the
  requested frequency order. The parent retries a frequency that outgrows its
  worker reservation after the pool drains.
- **Compressed assembly reuse.** Admission samples retain up to 32 MiB of
  verified tiles for assembly of the identical operator. An already assembled
  polarization partner supplies its actual storage size. Assembly workers
  persist for the run and refresh their geometry and coefficients before each
  operator; their retained memory is included in later phase forecasts.
- **Run recovery.** Every Start Run computes fresh results. Each completed
  frequency is saved in this run's unique recovery folder with both
  polarizations and its accuracy information. Parallel workers save directly
  to disk and release their completed fields instead of sending a growing
  collection to the GUI. Earlier runs are never reused by Start Run.

For **2D bistatic**, the GUI and the fresh-sweep API can pool double-precision
CPU Dense and fixed-mesh Compressed solves. Each worker owns one frequency and both polarizations.
Admission accounts for the incident by observation angle grid at each frequency,
including the finer mesh when checking convergence. Small sweeps can finish
sequentially. A single-frequency run still uses threaded linear algebra where
appropriate. Each exported incidence file contains both polarizations, the full
receiver grid, and the run diagnostics. Each file lists receiver azimuths in
ascending order, with the field values at their labeled angles. The supplied
local and Slurm batch drivers target monostatic runs.

Bistatic uses global mesh sizing. In **Fixed, not checked**, P1 and Dense
are the defaults. **Advanced → Linear solver → Compressed** can reduce matrix
memory at the cost of a longer build. Both backends support P1, P2 and P3
in double precision. Each reuses its factor across incident angles. Adding
receiver angles increases field evaluation and output storage.
Increasing order retains the panels and adds interpolation nodes inside
them. A coarser higher-order mesh can reduce solve time if it still resolves
the fields. Compare both polarizations over the full incident and receiver
grid when changing density. On bodies with corners, keep corner grading fixed
when comparing the time and accuracy of different orders. **Fixed, not
checked** still checks the numerical conditioning of the system and can refuse
a solve on a fine mesh. **Fixed, compared with a finer mesh** compares two meshes using Dense P1.

Select P1 for a collapsed thin dielectric layer. This model requires every
segment to use the same layer and cannot be combined with a separate PEC
boundary. An ordinary TYPE 1 impedance sheet combined with a separate TYPE 2
PEC conductor requires Dense P1. A coating drawn with explicit inner and outer
boundaries can use P2 or P3.

Bistatic uses the same validated CPU kernel tables and native far assembly
as monostatic runs. Their bounded
table state spans polarization and certification passes and is released when
the request completes or is canceled. `cpu_kernel_execution` records table
validation and use. On P1, explicit mixed-precision API calls use the same kernel
tables and factor with mixed-precision LU; explicit GPU calls keep their
existing execution path.

## Batch drivers

Edit the CONFIG block in `ghost_backend/run_local_monostatic.py` or
`ghost_backend/run_hpc_monostatic.py`. Run from `tools/GHOST` for the default
relative paths. Set `FRD_DIR` and `OPN_DIR` to your input folders. Each is
searched recursively, and its role is preserved under `results/FRD` or
`results/OPN`. An unused role may point to an empty folder. The example folders
are created by the user; the distribution does not include paired FRD/OPN data.

For a first run with the supplied airfoil, create fresh example folders.
Start in the repository root. These commands work in PowerShell and in a
Linux shell:

```sh
cd tools/GHOST
mkdir demo-FRD
mkdir demo-OPN
cp ghost_backend/airfoil.geo demo-FRD/
```

Use these settings in either 2-D batch script for one P2 solve per frequency
at 10 panels per wavelength. Leave `FACTORIZATION = "automatic"` to let GHOST
select the linear backend independently for each mesh.

```python
FRD_DIR = "demo-FRD"
OPN_DIR = "demo-OPN"
GEOMETRY_UNITS = "inches"
FREQUENCIES_GHZ = [2.0]
AZIMUTHS_DEG = list(range(0, 360, 2))
MESH_CERTIFICATION = False
MESH_STRATEGY = "global"
BASIS_ORDER = 2
PANELS_PER_WAVELENGTH = 10
PANELS_PER_PRIMITIVE = None
ENFORCE_MESH_DENSITY = True
```

Use `BASIS_ORDER = 3` for cubic interpolation. Choose `"local"` to size each
boundary using the adjacent materials. For a fixed count per primitive, set
`PANELS_PER_WAVELENGTH = None` and `PANELS_PER_PRIMITIVE` to a positive
integer. Grading can add panels. For counts already in the geometry, leave
both overrides at `None`. The input files stay intact. A single-mesh run is
exported as uncertified; its algebraic and quadrature checks still apply.

For a checked fixed mesh, use `MESH_CERTIFICATION = True` with `"global"`
or `"local"`, the selected order, both density overrides at `None` and the
density floor enabled. The comparison starts from the file's density.
`True` with `"adaptive"` lets GHOST choose the mesh and order.

| Batch setting | Meaning |
| --- | --- |
| `FREQUENCIES_GHZ`, `AZIMUTHS_DEG` | Requested frequencies and monostatic azimuths. |
| `OUTPUT_DIR` | Output root. Each run gets a new timestamped directory. |
| `ACCURACY_TARGET` | Standard or tight mesh-comparison limits for checked runs. |
| `WORKERS` (local), `MAX_WORKERS_PER_NODE` (HPC) | Optional ceiling on concurrent solves. |
| `MAX_SOLVE_GB` | Optional per-solve RAM ceiling in GiB. |
| `N_NODES`, `N_JOBS`, `ARRAY_THROTTLE` (HPC) | Slurm array size, submissions, and concurrency. Set the partition, account, time, CPUs and memory to match the site. |

From `tools/GHOST`, run `python ghost_backend/run_local_monostatic.py`.
On a cluster, run `python ghost_backend/run_hpc_monostatic.py` from the
same relative directory on a shared filesystem. Set `SUBMIT = False` to
write the job files without calling `sbatch`.

Both drivers forecast work for each geometry/frequency pair and admit concurrent
solves against available memory. The Python CONFIG block supplies 2-D batch
settings. JSON configuration files and portable HPC bundles apply to BoR.

## User-controlled exploratory 2D run

Use `ghost_backend/run_local_monostatic_exploratory.py` for a single-mesh
VV/HH solve with user-owned convergence. Edit its CONFIG block and run:

```powershell
python tools/GHOST/ghost_backend/run_local_monostatic_exploratory.py
```

The current configuration uses a global P1 mesh at 20 panels per controlling wavelength,
with corner grading off and compressed factorization by default. Choose
panels per wavelength or panels per primitive, P1/P2/P3 interpolation, optional grading and factorization.
CPU counts, memory admission, incident-field compression and compressed storage
use automatic backend defaults. Frequency and azimuth sweeps use the configured
NumPy ranges, including their requested endpoints.
The original geometry and initial certification-candidate modes remain available.

No mesh comparison, error-driven refinement, condition estimation, strict
quality-gate rejection, or explicit-N density-floor rejection runs. Input,
resource and algebraic checks remain. Every completed frequency is exported
immediately, with requested settings saved alongside the uncertified results.

See [the exploratory run guide](EXPLORATORY_RUNS.md) for all mesh modes,
factorization tradeoffs, points versus panels per wavelength, and how to judge
convergence yourself. This runner supports 2D monostatic scattering only.

## Recovering an interrupted desktop run

2D and BoR desktop runs create `Run_Recovery/run_<timestamp>_<unique ID>`
beside the input geometry. Unsaved Geometry-tab inputs use the application's
Documents/GRIM Outputs directory. The folder contains:

- `inputs/`: the captured geometry, material CSV contents and solve settings.
  Workers read these captured copies, so later edits to the original files do
  not change an active run. Open `inputs/geometry.geo` in the solver to run it
  again, using the units recorded in `README.txt`; keep its material CSVs beside it.
- `completed/`: ordinary `.grim` files written as each frequency finishes.
  Open or drag these into GRIM's results viewer just like a final export;
  `run.json` is not needed for viewing an individual file. BoR files preserve
  the requested radar grid and embedded body model. Bistatic runs have one
  file per frequency and incident azimuth.
- `frequencies/`: internal recovery records plus checksums. Files
  are flushed and published atomically; incomplete or damaged outputs are
  excluded from recovery.
- `run.json`: the run's identity, requested frequencies, input checksums and
  status. Completion is checked against the actual frequency files, so an
  abrupt process exit does not require a final status update.

The `.npz` records support exact solver-result recovery and should not be
renamed to `.grim`. The directly loadable files are in `completed/`. Older
recovery folders from before this feature can still be opened through
**Open interrupted run…** and exported using **Export Last Result**.

On the Solver tab, choose **More → Open interrupted run…** and open
that run's `run.json`. Completed frequencies become available for plotting
and **Export Last Result**. Missing frequencies stay missing, and a partial
export is marked as partial in its metadata. Recovery does not start or
resume a solve; Start Run always starts a new run.

Bistatic solves store one receiver cut at a time from each incident batch.
Distinct angles that round to the same six-decimal filename get a stable
`_cutNNNNNN` suffix in numerical order. Other filenames stay unchanged.
The exact incident angle is in each cut's history. Format 2 writes that
cut's diagnostics and the run summary, with `sample_diagnostics_scope` set
to `incidence` and `incidence_angle_deg` in the metadata envelope. Call
`export_result_to_grim(..., bistatic_diagnostics='all')` for the full table in
each cut. Format 1 defaults to the full table.

The standard 2D format-2 bistatic writer indexes verified completed cuts
by SHA-256 and checkpoint identity. Final export uses private copies of
matching cuts, updates the output history and source, and joins diagnostics
for each incidence independently. A missing or stale cut triggers rebuilding
that frequency from its verified checkpoint. Previous recovery folders,
custom writers and format 1 continue through the regular checkpoint reader.
The checks detect damaged local recovery data. Use trusted run directories.

Final `.grim` export joins frequency planes incrementally and includes the
captured input files for provenance. It does not assemble the entire field
grid in memory. Successful complete exports are verified before publication
is recorded. Their recovery folders are removed when the result is no longer
being viewed, provided the final exported files still match their checksums.
Interrupted, unexported, partially exported and failed-export runs are kept.
The cleanup includes `completed/`, so copy individual frequency `.grim`
files elsewhere if you want to retain them separately from the final export.
Writing these native files adds per-frequency disk space and I/O; it does not
retain completed frequencies in RAM or rerun the numerical solver.

Solve-time output memory is limited to active frequencies; result viewing
loads one frequency at a time. Solver matrices, run metadata and arrays used
for a particular plot still require memory. Recovery preserves completed
frequencies, not an unfinished frequency's matrix or factorization.

## Status reporting

The status text reports assembly, factorization, angle solving and mesh
certification work, with elapsed solve time and sampled process RAM. Base and
fine mesh phases are identified separately. The percentage can remain fixed
while a long stage runs. RAM is sampled every 50 ms and includes other work in
the same process; it is not an exact allocation peak. Stage timings in exported
metadata are inclusive and may overlap.
For parallel frequency runs, the largest individual worker peak is reported
separately from reserved RAM. It is not the simultaneous process-tree peak;
aggregate sampled RAM is left unavailable when it was not measured.

## Python API

Public 2D solve functions still accept `execution_options` for tests,
benchmarks and diagnostics. Production runs do not need it; they use
`ghost_backend.execution.options.automatic_run(scattering)`.

Every desktop Start Run computes fresh results for both 2D and BoR. Cross-run
solve caching and automatic resume are disabled. Existing application-cache
checkpoints are ignored. Run recovery is used only for explicit inspection
and export of completed outputs, never to skip a requested calculation.

`ghost_backend.execution.fresh_sweep.run_fresh(..., frequency_workers='auto')`
retains the desktop's bounded parallel frequency scheduler. The desktop passes
a newly created `RecoveryRun` as `recovery=...`; completed fields are saved
and the returned sample sequences load a frequency only when needed. Without
that argument, API results remain in memory and count against the run's RAM
allowance. Direct solve calls retain their normal sequential frequency loop.
Legacy explicit checkpoint utilities remain separate from desktop execution.

The explicit experimental option below remains off in automatic runs:
`compressed_far_method='verified_cur'` proposes low-rank far tiles but checks
every coefficient before acceptance. It is not a general speed guarantee.
Every frequency builds a fresh inverse; experimental frequency inverse reuse
has been removed. Saved profiles with `frequency_preconditioner='off'` still
load, with that retired field removed. An explicit request to enable reuse
raises an error asking the caller to remove the setting.
