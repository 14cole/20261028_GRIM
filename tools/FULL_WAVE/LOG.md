# Full wave work log

Read this first on resuming. Repository 14cole/20261028_GRIM, branch
codex/full-wave-solver only. Start 6312c43428a4ee664236a4b226a226a34e881754.
Keep all work here except the Windows workflow. Commit and push each step.
No PR. Use generic commit identity. Scratch outputs stay in ignored scratch/.

## References

Preserved the four requested Python files under their original relative
paths here, verbatim from 8ec6105e5396e4ed876f6f1ea22594f58182d51f. Run
`python orchestration/reviews/UPD-264/exact.py` and
`python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd`
from this directory. The series self-check passed. Compare the separate
dense solver at 9f3ea0a0147df0587cea2e44eb8eae80a0510d09 as a black box.
Its outputs and binaries must stay out of the implementation.
Next build a slow independent surface-current solver, measure alternatives,
then implement the chosen fast method, materials, optimizations, challenge
cases and handoff. Record unsuccessful tests and outliers too.

## Slow reference

All supplied fixtures generated on Linux. Independent flux-normalized
RWG electric equation in checks/reference.py. It uses a distance-power
recurrence for near integrals and edge grading for test integration. Verified
the scalar and first moments against direct quadrature away from the plane.
Reproduce results/reference.jsonl with OPENBLAS_NUM_THREADS=4 and
`python -m checks.reference_run LEVEL ORDER` for the pairs in that file.
At 0.5 GHz the sphere worst errors fell from 1.974 to 0.394 to 0.0905 dB
under subdivision. This is a discretization comparator, vulnerable at
interior resonances. Next compare candidate formulations and costs before
starting production. The repository rocket spans 60 units, use a documented
uniform scale to 100 inches. Scratch holds the generated references.

## Reference exchange

Built the standalone surface readers and field archive writer to support the
comparison harness. Exodus is the repository's own reader from the pinned
main revision with a provenance line, retained to match solid side tables.
No external source license was assumed. See `python -m unittest checks.test_files`
for exact GRIM comparisons, including raw complex and linear power, and the
cancellation test for same-directory replacement. The baseline sweep is
running with the external code in scratch only. Method experiments follow.

## Material table input

`python -m unittest checks.test_materials` exercises GHOST CSV aliases,
frequency conversion, complex interpolation and refusal of extrapolation,
active loss, duplicate frequencies, bad quantities, headers and widths.
An initial test compared interpolated floats bitwise. Changed the assertion
to allow rounding in NumPy's complex interpolation.

## Geometry checks for reference and candidate meshes

`python -m unittest checks.test_topology` verifies plane-cut union of the
crossing and stacked boxes by exact volume, rechecks manifold closure and
geometric intersections on both fin fixtures, keeps gaps open, removes a
buried PEC sphere and refuses point or edge-only solid contacts. This
operation is for closed PEC parts. Arbitrary junctions need field-aware
connectivity. Generalized CAD remeshing and equation selection remain.

## In progress

Baseline (checks/baseline.py) running on the scaled assembly rocket, then
checks/investigate.py. The local reference process uses `scratch/fixtures`,
`scratch/base-rocket-{1.5,3,4}.npy` for later comparison. Preserve it.
The first rocket remesh raised false intersections on nearly coplanar STL
triangles. Added in-plane separating axes and adjusted line-cut tolerances.
Tips now retain anchors. Run `python -m checks.meshes` for geometry metrics.
Zig 0.13.0 is installed in /workspace/scratch/zig/ziglang for development.
Set ZIG_GLOBAL_CACHE_DIR=/workspace/scratch/cache and
ZIG_LOCAL_CACHE_DIR=/workspace/scratch/loc if needed here.
Next finish the preselection table, choose field equations and implement
production kernels. Untracked prototype scripts belong to this step.

## Geometry prototype and first native build

Zig generated x64 Windows and Linux geometry libraries with identical
hashes on repeat build here. Commands `python native/build.py --install`
and `python native/build.py`. Quick tests pass here via
`python -m unittest discover -s checks -t . -p "test*.py"`. The
candidate remesher preserves feature lines through splits, flips and
link-checked collapses and projects to the input surface. Sector reflection
uses sampled surface distances for each label, not just matching vertices.
Windows jobs are requested by the branch-specific push workflow.

## Baseline complete

First sweep in results/baseline.jsonl, command `python -m checks.baseline_suite`.
The 100-inch assembly example took 304.54 s and 5169.55 MiB at 3 GHz,
965.55 s and 10417.44 MiB at 4 GHz. Four-thread EPYC 9V74 Linux host.
These measurements include some contention during development and the
first cross-compile. Fields saved locally to score after a finer reference
is available. Do not assign them zero error. The other rows already
include absolute errors, including the two >3 dB weak spindle samples.
Workflow 52961674646 passed the current Windows quick and long checks.

## Prototype decision

`python -m checks.investigate`, `python -m checks.tables` and
`python -m checks.meshes > results/geometry.jsonl` completed. See METHOD.md
and results/INVESTIGATION.md for thresholds and counterexamples. Windows
run 52961674646 also reproduced both libraries byte for byte.
Choose RT0, analytic near moments, small closed-PEC CFIE share, exact
connectivity, two-current material boundaries, direct factors and symmetry.
Avoid blind interpolation. Next implement the fast metal system independently
of the comparator. Then impedance and sheets, material junctions, spatial
variation, optimization, challenge runs and handoff. Keep testing actual
phase and weak returns, not just matrix residuals.

## First production metal kernel

Native double complex matrix and symmetry-reduced LU share incident
directions. With the same edge ordering the high rule agrees with the
Python matrix to 3.6e−6 on the level-one sphere and 2.5e−5 on a thin box
(relative Frobenius norm). `python -m unittest checks.test_metal` checks
integration, translation and symmetry. `python -m checks.profile NAME GHZ`
for the cases in results/metal_initial.jsonl reproduces the first
profile at this commit. At 1.5 GHz the scaled rocket took 13.35 s and
1202 MiB with 13 samples over 3 dB versus the other solver above the
floor. Too early to claim equal accuracy. Ordinary can and spindle also
missed individual looks. First targets are excitation, resolving sharp
features, near testing and dense memory. Windows 52961674646 passed
including both initial geometry rebuilds.

## Excitation profile

At 1.5 GHz on the scaled rocket the native wave projections plus
symmetry-related look folding reduced excitation from 3.57 to 0.29 s
and total time from 13.35 to 9.85 s. See results/metal_waves.jsonl and
the same profile commands. The peak-normalized complex difference was
2.61e−14 or less across those cases. Raw angular columns were retained
on the first run. Next resolve mesh bias before measuring speed at scale.

## Closed-metal standalone path

`python -m fullwave examples/box.json --plan`, then without --plan.
GRIM loaded the resulting complex grid. Python entry point is
`fullwave.solve`. Default includes the fitted CAD correction. Compare
results/metal_waves.jsonl with results/fitted.jsonl using the profile script
with --fit. Reproduce results/refine.jsonl by passing --high, then
--spacing .135 --minimum 2800 --grading .55, then --spacing .102
--minimum 5100 --grading .6 (last run omitted for the rocket). Use the
cases and frequencies listed in those files. CAD chord correction made
the largest improvement. Changes in near-integration order alone did not
fix geometric bias. Current large sweep cost is excessive because a dense
representative row slab is retained and copied. Windows workflow
52962974251 passed. Next implement open and resistive sheets and
two-current opaque boundaries, then materials, then revisit resource use.

## Impedance and sheets

`python -m unittest checks.test_boundary` and
`python -m fullwave examples/sheet.json` passed. The two-current mixed
opaque boundary stops M at a PEC rim and continues J. The sheet path uses
the jump current in air, including zero-sum sheet-to-body seam fluxes.
`python -m checks.impedance` produced results/impedance.jsonl on a
coarse mesh. The +300j ohm sphere at 1.3091 GHz missed by 1.10 dB.
At a matched impedance, exact backscatter vanishes, the measured leakage
is reported in meters. Next build the multi-region surface operator and
test against the solid and layered spheres. Then spatial variation,
optimization including large-memory paths and a fresh independent audit.

## Multi-region transmission

Implemented regional surface operators, shared electric and magnetic
flux cycles, named interfaces, physical PEC coatings with explicit rim
walls, winding checks and identical-material removal. See
`python -m unittest checks.test_regions` and `python -m checks.material_runs`.
All 12 rows in results/regions.jsonl at 0.76 GHz were below 0.48 dB
worst error. These small tests do not establish high-contrast, very thin
or high-frequency performance. Next develop a separately guarded volume
path for spatial and anisotropic variation. Then optimize and challenge
the implementation including held-out subjects, all supplied shapes,
Windows and Linux. Keep the large finned-body targets explicit.

## Varying and directional media

Added a second discretization for graded and tensor regions in air.
Use `python -m fullwave examples/graded.json`. The FFT volume integral
equation has an independent convolution check, partial cell integration,
signed magnetic coupling, a local tensor preconditioner and a residual
test. `python -m unittest checks.test_volume` also rotates the anisotropy,
compares callable, table-grid and ramp representations and keeps a split
medium unchanged. Run `python -m checks.volume_runs` and
`python -m checks.volume_convergence` with OPENBLAS_NUM_THREADS=1.
The magnetic sphere at ka = 1.6 misses by 3.33 dB with 8 cells and
1.34 dB with 20. The default uses a two-grid linear extrapolation in
cell width. Keep its warning on coarse versus fine discrepancies.
Junction cells, low-loss resonances and unresolved small features on
large volumes remain risks. No volume-to-metal coupling. Windows
52964742099 passed for the regional implementation. Next profile and
optimize the reduced assembly, factor and sweep paths on the rocket.

## First memory optimization

Use a common physical representative for all lifts and all characters
of one edge orbit. Reduce short slabs of the raw matrix, release each
slab and factor the largest reduced matrix first. On the original fitted
rocket at 1.5 GHz this cut physical rows from 2082 to 1147. Time and
peak RSS fell from 9.46 s and 1083 MiB to 8.06 s and 699 MiB. Other
solver disagreement is unchanged at 4.18 dB worst above the floor and
8.15 dB below it. EPYC 9V74 Linux, four threads. See results/reduced.jsonl
and results/fitted.jsonl. Rerun `python -m checks.profile NAME GHZ --fit
--save scratch/reduced-NAME-GHZ.npy` for their five pairs. Compare
with the saved fields from the earlier commit via `python -m checks.deltas
fitted reduced results/reduced.jsonl`. Maximum change 2.54e−15 of peak.
The next profile should exercise the public API at larger sizes and
target reduction, the paired panel kernel, LU, look redundancy and memory.

## Native signed projection

Windows 52965892427 passed for the volume path. Commissioned the public
benchmark command `python -m checks.measure rocket 3 --options
'{"quality":"survey"}' --compare scratch/base-rocket-3.npy --save
scratch/projected-rocket-3.npy`. See results/rocket_stages.jsonl. The first
run is commit 80c495f, then the new signed projection. On the four-thread
Linux EPYC 9V74 the 3 GHz reduced and projected versions took 52.82 and
53.91 s, 2475 and 2480 MiB, both 5.19 dB worst disagreement above the
floor with the external solver. Identical fields despite reducing
projection of the matrix from 5.80 to 1.39 s. Overall timing is noisy.
Run the same command with 1.5 for the smaller profile. Next reduce the
number of solves and target the largest component, panel assembly.

## Independent right-hand sides

Repeating checks.measure at survey quality on the 1.5 and 3 GHz rocket,
the signed row sketch plus pivoted QR required 303 and 494 out of 1078
nonzero columns. Random row selection alone (checks.rank_profile) missed
important support and both runs fell back to all 1078 columns. Every
column is checked against the original excitation. The peak-normalized
change in any scattered polarization was below 1.84e−12. Reproduce
results/rocket_sampled.jsonl and results/rocket_sketch.jsonl by changing
the module name and save prefix as indicated. Use `python -m checks.deltas
projected sketch results/rocket_sketch.jsonl` for the field changes.
This saves solve and residual work. Wall times remain dominated by matrix
assembly and factorization. Next specialize the far air kernel and test
its change relative to scalar integration in repeated trials.

## Far air panel pairs

The paired SSE2 path specializes the same three-point rule and evaluates
the phase by a polynomial with range reduction. Scalar fallback for loss,
long ranges and other quadrature rules. Compare `python -m checks.panel_speed`
(results/panel_speed.jsonl). The small trials overlap in wall time, with
Frobenius change 4.21e−15. Survey rocket 3 GHz, four threads EPYC 9V74,
2324 MiB peak, 41.73 s and the same 5.19 dB worst above-floor difference.
Reproduce results/rocket_paired.jsonl by changing save prefix to paired and
`python -m checks.deltas sketch paired results/rocket_paired.jsonl`. The
field change was 7.42e−15 of peak or less. The largest components are now
matrix generation and factorization. Next cluster physical test supports
before partitioning across workers, then improve the LU path.

## Clustered supports and initial 4 GHz survey

Grouping nearby supports reduced triangle pair evaluations by 28.3% at
3 GHz and 27.7% at 4 GHz (`python -m checks.cluster`). Wall time at
3 GHz was still 43.2 s and 2325 MiB with 5.19 dB worst disagreement.
4 GHz survey on the four-thread Linux EPYC 9V74 completed in 107 s
with 4877 MiB RSS. The external solver took 965.55 s and 10417 MiB.
Above-floor differences reached 2.13 dB and 19 weaker samples exceeded
3 dB, worst 10.56 dB. No assertion of equal accuracy on this target yet.
See results/rocket_cluster.jsonl via checks.measure, prefix local and
frequency 3 or 4. Windows 52967117914 passed including both new binaries.
Next address the 4 GHz factor time and stop latency.

## Cancellable factors and mixed precision

Use SciPy's named Cython BLAS and LAPACK capsules only after checking
signatures. Pivot each column panel, update the Schur complement in
strips and check for a stop between calls. Correct single-precision
solutions against the original double system, retrying in double if
needed. The matrix at 3 GHz survey took 31.83 s and 1680 MiB end to end
on four Linux EPYC 9V74 threads. The worst above-floor disagreement with
the external baseline stayed at 5.19 dB. Change from the double fields
was below 2.92e−12 of peak. Repeat checks.measure with prefix mixed and
`python -m checks.deltas local mixed results/rocket_mixed.jsonl`.
For 2 and 3 GHz run `python -m checks.factor_trial --ghz F --prepare`
then the same command without --prepare for results/factor_trial.jsonl
and results/factor_trial_large.jsonl. The 6192-by-6192 block runs are
noisy. Single factors reduced memory, the fastest mixed trial used
a panel of 128. The smaller block sometimes favors double. Keep a
precision override. Next add a real disk factor path and investigate
rank and the cost of hierarchical factorization on actual currents.

## Disk and real-matrix rank tests

Set scratch_dir to an existing local folder to stream the original
matrices and pivoted factors using temporary files. Pivots are applied
during the panel's forward solve so old columns stay unchanged. The
3 GHz survey on the four-thread Linux EPYC 9V74 took 59.41 s and
628 MiB peak RSS, with 5.19 dB worst difference above the floor. See
results/rocket_disk.jsonl, command checks.measure with the displayed
options and filenames. `python -m checks.deltas sketch disk
results/rocket_disk.jsonl` bounds the 3 GHz difference from the earlier
double sketch run by 3.64e−12 of peak. Stop tests inspect closure even
while a file is in use. `OPENBLAS_NUM_THREADS=1 python -m checks.rank_blocks
--ghz 3` after checks.factor_trial --prepare --ghz 3 measures off-diagonal
ranks. At 1e−5 relative Frobenius tolerance, rank ranges from 16 for
well separated axial ends to 430 near a cut through the fins. A fixed
rank will fail. Next run the general solver on the full reference family
and test adaptive low rank elimination before choosing its limits.

## First complete metal reference family

Git HTTPS briefly returned HTTP 401 after 96055fb. The GitHub connector
published the disk change as 2fe8e2a with identical tree
f4d76a4219be97ee69fb5abc0dd3216c2e950ada. Fetched it and matched the local
branch to that exact commit. Windows 52968744171 passed. Git access is
working again. For the reference bodies run `python -m checks.family
--prefix before_rings --options '{"compress_rhs":true}'` and again with
prefix no_subset and false. Summarize results/standard_general.jsonl and
results/all_columns.jsonl via `python -m checks.overview FILE ...`. The
19 cases took 124.93 and 75.61 s at 787 and 785 MiB peak respectively,
on a four-thread Linux EPYC 9V74. Both placed 27229 of 27303 above-floor
samples within 1 dB. One missed by 3.67 dB at 1.5 GHz on the spindle,
VV at azimuth −84 and elevation 30. Of 209 weak samples 25 missed by
over 3 dB, worst 20.01 dB. Deltas via checks.deltas before_rings no_subset
results/all_columns.jsonl. Default to selecting columns only on larger
blocks. Next study the spindle, cyclic symmetry and rank-adaptive solves.

## Hierarchical pilot and fine spindle

Fine spindle (checks.measure with quality fine and compress_rhs false on
the three frequencies in results/spindle_fine.jsonl) brought all above-floor
cases within 1.94 dB, with 4 weaker misses, worst 6.89 dB. The whole
3 GHz rocket's largest symmetry block is now a spatially sorted pilot.
`python -m checks.lowrank_trials` after checks.factor_trial --prepare
--ghz 3 measures the individual range and full hierarchical trials. With
a local 1e−5 target the single-precision factors take 44.38% of their dense
equivalent, maximum sector reaction change <0.00005 dB. The four-thread
trial was slower than dense on this case. It also starts from an already
assembled matrix. Next stream the row reductions and evaluate whole fields.
`python -m checks.baseline_family` running for comparison across all
reference cases. Use the external comparator only as a black box.

## Full external comparison against reference fields

`python -m checks.baseline_family > results/base_round.jsonl` and
`python -m checks.overview results/base_round.jsonl results/all_columns.jsonl`.
External total 264.14 s and 2040 MiB peak, 27190 of 27303 within 1 dB.
Five exceeded 3 dB above the cutoff and 16 below. The general solver
has fewer misses above the cutoff and more below it. Four-thread Linux
EPYC 9V74. The final external spindle runs overlapped short unit tests.
Generate results/early_outliers.csv with `python -m checks.outliers
results/base_round.jsonl results/all_columns.jsonl results/spindle_fine.jsonl`.
The streamed hierarchy is undergoing whole-rocket tests, next evaluate
the accuracy and cost of cyclic sectors on truly repetitive polygon rings.

## Streamed hierarchical factors

`python -m unittest checks.test_hierarchy` verifies the streamed compressed
solve against the full residual and the standard radiation result. During
a real solve an independent 64-row signed projection estimates residuals,
so this check is statistical. `python -m checks.stream_trial` produced
results/stream_trial.jsonl. At the 3 and 4 GHz survey mesh, EPYC 9V74
Linux four threads, 52.23 s and 980 MiB then 83.50 s and 1561 MiB.
Largest sample changes including weak looks relative to dense fields at
the same mesh were 0.00134 and 0.00063 dB or less. External differences
remain 5.19 and 2.13 dB above the cutoff. The initial production path
chooses hierarchical when dense would not fit. Next measure 10 GHz
planning, reduce runtime and review weak cases. A separate cyclic
experiment is in progress. Windows 52969170870 passed for the prior
dense implementation.

## Cyclic and 10 GHz preflights

Cyclic pilot commands: OPENBLAS_NUM_THREADS=1 python -m checks.cyclic_trial
NAME GHZ --spacing MULTIPLIER with --high or --share 0 where indicated in
results/cyclic_trials.jsonl and results/cyclic_refine.jsonl. Four native
threads on Linux EPYC 9V74, one BLAS thread. On the 1.5 GHz spindle, ordinary
spacing missed by 8.69 dB, half spacing by 1.63 dB. The latter took 10.40 s
and 1348 MiB with direct sampling. Two weak samples still missed by over
3 dB. The cyclic modal solve agrees with direct testing on the exact same
mesh for metal and opaque boundaries. The many-look projection dominates.
Next test checked Fourier sampling in a rotating polarization frame.

For results/rocket_10_plan.jsonl use checks.measure rocket 10 --plan
--options '{"quality":"survey"}', then again with --model
'{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}'.
Initial estimates of 27.39 and 66.06 GB exceed this host's cap. Reduce
these and time a real large run. A finer mesh with stricter rank tolerance
is running for the lower-frequency comparisons. Keep these distinct from
an independent measurement of truth.

## Checked angular sampling

Windows 52970933857 passed the streamed hierarchy. Cyclic sectors now
serve complete regular cophasal rings on a closed metal or opaque part.
Use algorithm cyclic to require them, dense to bypass the automatic
choice. Bound meridian edges and limit grading to rows near corners.
The monostatic angular shortcut uses a polar Fourier series in a rotating
frame and removes the analytic translation phase before fitting. Check
17 requested directions and switch to direct fields on failure. Tests
include an intentionally aliased signal. Run python -m unittest
checks.test_cyclic. An early trial (results/cyclic_angular.jsonl,
checks.cyclic_trial spindle 1.5 --spacing .5) had 216 evaluations including
held-out checks. The spindle missed by 1.63 dB above cutoff and by 6.04
below. With one BLAS thread and four native threads, EPYC 9V74 Linux,
12.88 s, 409 MiB, including contention with the fine 3 GHz benchmark.
Centering at the axial midpoint instead of the vertex average now uses
fewer samples. Repeat first with --direct and then without, in isolation.
Next reduce the working set and cost of the streamed hierarchy.

## Spool and solve in angular batches

Run python -m unittest checks.test_hierarchy checks.test_disk checks.test_metal.
Windows 52971847161 passed the earlier angular work. The new hierarchical
scratch_dir path stores each strip in one anonymous file with a byte
limit, reads its factors on demand, consumes one shared F-order stack,
and reuses a sector factor across bounded groups of incident fields.
Waves follow assembly. The tests check disk against memory, interrupted
operations, short budgets and dense projections. See python -m
checks.spill_plans for results/spill_plans.jsonl. The earlier 10 GHz
survey meshes now estimate 10.39 GB bare and 25.23 GB impedance with
disk budgets of 26.19 GB and 71.56 GB respectively. These use assumed
ranks. Next test actual compression, optimized panel evaluation and
the angular workspace. Wait for the higher-accuracy 3 and 4 GHz
comparisons in session 37697 before starting heavy new timings.

## Exterior continuation check

Use python native/build.py and python -m unittest checks.test_interior.
The new kernel agrees with a separate direct quadrature of both
off-surface potentials. Verify a closed object's exterior representation
at up to 20 area-seeded interior points, checked by winding. The maximum
field is relative to a unit incident electric vector. Alert above 0.15.
This tests physical consistency and cannot certify any far-field sample.
At 1.3091 GHz on a coarse sphere, the maximum went from 0.0421 for EFIE
to 0.0127 at 3% magnetic share. Worst errors were 0.418 and 0.413 dB.
An opaque 1+310j ohm sphere reached 0.137 and missed by 1.82 dB.
See results/probe_sweep.jsonl via OPENBLAS_NUM_THREADS=1 python -m
checks.probe_sweep --minimum 550. Four native threads with one BLAS
thread on Linux EPYC 9V74, shared CPU with the 3 GHz mesh study.
Next assess the indicator in finer frequency sweeps and quantify weak
look discrepancies under refinement, then optimize the kernel over size.

## Weak samples and output cancellation

Run python -m unittest checks.test_files checks.test_api checks.test_volume.
RcsGrid.load accepted the extended archive. The signed fine-minus-coarse
dB change is retained for every sample as full_wave_change_db when
multiple meshes are evaluated. Compare before volume extrapolation.
Store all counts and up to 128 sample indices per threshold in JSON.
Warn about differences over 1 dB through 40 dB down and over 3 dB from
there to 80 dB down. Further null discrepancies are still in the file.
Use NumPy array streams in a ZIP with interrupt checks during long writes.
Next use physical invariants and held-out targets to test the solver.

## Cache descriptors and use affine source moments

Windows 52972801285 and 52972972299 passed the interior and archive
changes. At 3 GHz the 61260-current fine comparison took 623.94 s
and 2517 MiB on Linux EPYC 9V74, four threads. Assembly used 488.09 s.
The worst difference above −40 dB from the external run was 4.65 dB
when scored with the external fields as reference. Score in the reverse
direction for comparing the solvers with the finer mesh. The 4 GHz
case is still running. Cache immutable face descriptors across all
slabs, skip unsupported test halves and form three local source entries
as affine functions of the opposite vertex. Run OPENBLAS_NUM_THREADS=1
python -m checks.cache_trial for results/cache_trial.jsonl. With one native
and BLAS thread, Linux EPYC 9V74, 131.1 MiB peak, the median time per
48-row strip fell from 1.987 s to 1.212 s with tiles of 384. Relative
matrix error below 5.4e−16. Time was noisy during the fine 4 GHz run.
Repeat in isolation. Next target the cost of higher order quadrature.

## Higher-order paired waves

OPENBLAS_NUM_THREADS=1 python -m checks.paired_high and
python -m unittest checks.test_metal.Metal.test_higher_order_paired.
One native thread, Linux EPYC 9V74 during the longer 4 GHz trial.
Median wall time for a 36-row strip fell from 1.372 to 0.866 s and
process CPU from 1.085 to 0.696 s. Peak 74.94 MiB, change in relative
Frobenius norm 4.21e−15 or less. See results/paired_high.jsonl. Use
paired sin and cos and separate accumulators on even lossless rules.
Leave loss and the singular recurrence on their original path. Next
challenge reciprocity, energy and the two-current formulations.

## Power balance and transformations

Commands OPENBLAS_NUM_THREADS=1 python -m checks.balance and python -m
checks.rigid with the same environment. See results/balance.jsonl and
results/rigid.jsonl on the four-core Linux EPYC 9V74, one BLAS and
four native threads, while the 4 GHz reference continued. The largest
lossless imbalance was 0.365% for the tensor grid and 0.155% for hard
reactance. The lossy models absorbed power. A rigid translation on a
sheet changed one sample by 0.161 dB and moved the current count from
410 to 404. Rounding altered the choice among equal-length edges in
the remesher. The largest reciprocal discrepancy was 0.00166 dB.
Next stabilize geometry in an intrinsic coordinate frame. The receive
and transmit frames and the absolute phase must follow any such change.

## Working coordinates for rigid motion

Use OPENBLAS_NUM_THREADS=1 python -m checks.rigid again for
results/aligned.jsonl. Move both polarization frames to the local
geometry frame, use the original analytic round-trip phase and map
probe sites back. With symmetry disabled take axes from long independent
edges. Otherwise try principal directions of the area distribution and
a fourth moment for fin planes. The subsequent full surface and label
tests still decide symmetry. Round below the ordinary weld tolerance,
disable rounding with an explicit weld_m, disable all alignment with
align=false. Spatial volume models stay in the user frame. The largest
field difference on the rigid motions fell below 3e−15 relative to peak,
reciprocity remained within 0.0023 dB. The rotated assembly rocket still
has eight sectors. Linux quick set passed. Windows 52974027301 passed
the preceding invariants. Next test exchanged disconnected materials
and nonmatching contacts between independently supplied closed solids.

## Exchanged components

A reflection may exchange disconnected dielectric bodies. Discover
component permutations from projected face centers and clip all members
of a symmetry orbit together. Keep distinct nested coatings separate.
python -m unittest checks.test_regions.Regions.test_reflected_components
passed including a no-symmetry comparison and an interior check. Next
support assembly of independently triangulated touching material blocks.

## Coincident and nonconforming solid contacts

Run python -m unittest checks.test_contacts checks.test_topology
checks.test_regions. As a fallback separate complete named blocks or
consecutive closed STL shells before welding. Cut intersecting and
overlapping polygons, reclassify the two sides by winding, merge
same-material regions and retain just one common interface on unlike
touching solids. Reject co-occupied volumes of distinct media. Full and
partial box contacts preserved both volumes, including nonmatching faces.
Checks against explicit interfaces include dielectric-to-metal and
dielectric-to-dielectric. This does not select an arbitrary priority
between overlapping unlike materials. A complex assembly may still need
a clean exterior and manually marked interfaces. Next test highly
dispersive media and compare full two-current fields with a separate
slow discretization. The fine 4 GHz reference still has priority on CPU.

## Independent benchmark adapter

Windows 52974854940 passed for the contact recovery. Use
python -m checks.austin_download --descriptions to obtain the license
and pinned UT Austin benchmark data in scratch. The download is optional.
Rerun with --offline to verify hashes. python -m unittest checks.test_austin
passes without network or downloaded files. Use python -m checks.austin
NAME --band 0 --plan for IIA through IIF and IIIA through IIID, then
remove --plan for fields. Only compare identical frequency headers on
the half-degree grid, scoring VV and HH magnitudes, and keep simulation
and physical measurements separate. Omit the second measurement scale.
These are additional validation targets. No Austin data, third-party
meshes or outside library code are distributed. Initial IIB and IID
preflights at 2.56 GHz gave 4152 and 107232 unknowns. The coated metal
plate estimates 37.77 GB with no symmetry at the junction. Next support
signed actions on sheet and multi-region basis functions and a PEC sheet
between media for IIID. The 4 GHz comparison is still running.

## Symmetry at sheet seams and region junctions

Use the same command as above with OPENBLAS_NUM_THREADS=1 for each
listed name in results/austin_plan_before.jsonl (at 47d5f23) and
results/austin_plan_split.jsonl. Signed actions now check all triangle
halves of a flux function, including axial magnetic currents. Avoid
cuts coincident with whole panels. If the reflection mixes different
basis functions keep the full system. The estimate for IIE fell to
17.28 GB with four sectors. This is a preflight, not an observed peak.
python -m unittest checks.test_joint_symmetry checks.test_metal passed
including a sheet on a body, an isolated square, a three-way contact
and a metal-to-dielectric termination. Initially symmetry on the square
differed from the full solution by 1.26e-10 m. A centroid pair exactly
at four panel diameters switched quadrature under reflection. Moved the
switch up by a small margin. Both libraries rebuilt reproducibly with
python native/build.py. Next include both sides of a conducting sheet
at a material boundary and compare with an independent sphere series.

## A conducting sheet on a transmission interface

Added separate electric traces on two sides of a conducting film, with
one magnetic trace that ends at a PEC rim. The electric jump and the
magnetic trace carry reciprocal half-weight mass terms for nonzero
sheet impedance. The open-tail IIID preflight now has 7156 unknowns.
Run python -m unittest checks.test_screens. With OPENBLAS_NUM_THREADS=1
use python -m checks.screen_runs --minimum 380 --threads 1 and python -m
checks.balance --names aperture film film_loss for results/screens.jsonl
and results/screen_power.jsonl. Against radial admittance jumps the six
sphere cases had maximum error 0.1944 dB. The largest relative complex
error was 0.0617. For a partial coating, extinction and scattering
agreed to 0.384% in the lossless cases. Positive absorption with loss.
These short tests shared the four-core Linux EPYC 9V74 with a finer
rocket comparison. No same-medium embedded sheet or automatic screen
contact repair. Next investigate highly lossy thin regions and compare
the production transmission operator with a separate current solver.

## Independent dual operator on held-out hulls

Windows 52976338883 passed the symmetry changes. Added a second dense
double-precision formulation with exact static edge and solid-angle terms
and direct quadrature of the bounded dynamic curl remainder. Independent
illumination, edge ordering and test integration. python -m unittest
checks.test_dual passes. With OPENBLAS_NUM_THREADS=1, use python -m
checks.random_runs for results/random.jsonl and repeat --seeds 913
--kinds solid --order 9 then 11 for results/random_orders.jsonl. Measurements
share a process high-water mark and one thread on Linux EPYC 9V74 during
the fine rocket run. The same-mesh comparison isolates numerical error
in the solver. It does not establish the physical accuracy of a coarse
basis. The random dielectric at seed 913 missed by 4.09 dB with standard
integration, 0.52 with high. Raising reference order to 11 still leaves
3.93 and 0.37 dB. Next address the numerical error, including a user
tolerance for near pairs and reporting of any unresolved comparisons.

## Resolve nearby panel pairs

Windows 52976688222 and 52977078165 passed. Both x64 binaries rebuilt
byte for byte. New test commands and numbers in METHOD.md under
production near-pair control. python -m unittest checks.test_near
checks.test_joint_symmetry checks.test_dual. The controlled route
refines analytic-source pairs through order 28 and warns on unresolved
changes. Production now splits test cells on close nonmatching projections
with magnetic coupling, and uses higher default orders on dual operators.
The independent random solid discrepancy at order 9 fell from 3.95 to
0.385 dB in standard mode. The 4 GHz mesh comparison is complete. Next
rescore the previous runs on that common finer mesh, time current defaults
and test the survey spool at 10 GHz.

## Common comparison mesh and isolated repeats

Windows 52977078165 passed the previous random checks. After checks.baseline_suite,
run python -m checks.rocket_suite run ref for the three frequencies in
results/rocket_reference.jsonl (hierarchy around c3656fe through 33ebd81,
before the paired higher order speedup). For results/rocket_agreement.jsonl
pass these results filenames, in order, to python -m checks.rocket_suite
score: baseline.jsonl, rocket_stages.jsonl, rocket_cluster.jsonl,
rocket_mixed.jsonl and stream_trial.jsonl. Paths must start with results/.
Their scratch fields are intermediate files from the earlier commands.
Use checks.rocket_suite run standard for the new production run, which
scores automatically. The reference is the same class of discretization
and does not give true error. Max disagreement of the external baseline
above −40 dB was 5.38, 4.04 and 4.10 dB. Weak samples up to 13.31 dB.
The earlier 4 GHz hierarchical survey took 83.50 s, 1561 MiB and had no
above-floor samples over 3 dB, worst 2.17 dB. Of the weak samples 34
exceeded 3 dB, worst 5.97. The finer 4 GHz run cost 1992 s and 5573 MiB.
All Linux EPYC 9V74, four threads. Some contention with development.

Repeat the previous two cyclic_trial commands and checks.cache_trial in
isolation, OPENBLAS_NUM_THREADS=1. See results/cyclic_iso.jsonl and
results/cache_iso.jsonl. The spindle fell from 13.43 s to 5.90 s, 395
and 396 MiB, 1.63 dB worst above the threshold with four native threads.
The 48-row strip with one native thread took a median 0.540 s uncached
and 0.471 s with affine source moments and no tiling, 132.65 MiB peak.
The 384-panel tile was slower at 0.565 s, maximum relative error <5.5e−16.
Next time whole runs before selecting a tile policy. Current standard
rocket runs are in progress.

## Public defaults, 360 directions

See results/ROCKET.md. Run python -m checks.rocket_suite run standard
for results/rocket_standard.jsonl and python -m checks.rocket_suite
score results/rocket_standard.jsonl for results/standard_agreement.jsonl.
The table and all greater-than-3 dB misses regenerate with python -m
checks.rocket_report. On Linux EPYC 9V74, four threads in isolation,
standard took 8.16, 69.11 and 192.45 s. At 4 GHz, 7461 MiB peak,
98.05% within 1 dB above the cutoff with none missing 3 dB, 4 weak
misses up to 3.91 dB. The 3 GHz case had 8 weak misses up to 9.70 dB.
Common finer mesh agreement, not truth. Standard did better than the
external run at all three frequencies on these measures, with 4.41 to
5.53 times speedup. The reference and earlier trials used the earlier
kernel versions in this log. Current Linux quick tests passed. Next
compare the automatic cyclic path and run the 10 GHz disk trial.

## Long-run visibility and first usage guide

Windows 52977925581 passed the new adaptive integration and library
rebuild. The current Linux quick set (82 tests) and checks.long (4)
passed. Add progress for long solves, limit uninterrupted disk transfers
to 16 MiB and keep the native worker interruptible during single-thread
adaptive calls. Correct the a priori transverse planes in checks.spill_plans
to x and z. Output unchanged. README.md includes standalone CLI and Python
instructions, conventions, examples and the optional HDF5 dependency.
Next score the automatic round-body sweep against the same GHOST fields,
then run the large metal survey with scratch recording the measured cost.

## Automatic cyclic validation

Windows 52978869428 passed. On Linux use python -m checks.family
--prefix auto for results/family_auto.jsonl and python -m checks.outliers
results/family_auto.jsonl for results/auto_outliers.csv. Run
python -m checks.overview results/base_round.jsonl results/all_columns.jsonl
results/family_auto.jsonl to compare all 19 runs. On the four-thread EPYC
9V74 the public defaults took 115.92 s total with 415 MiB maximum peak.
27,292 of 27,303 above-cutoff VV/HH values were within 1 dB. Worst
2.16 dB at spindle 1.5 GHz, VV, −84° azimuth and 30° elevation.
Of 209 weaker points six missed 3 dB, worst 7.06 dB. Baseline
264.14 s and 2040 MiB, 27,190 inside, five above-cutoff errors over
3 dB and 16 weak misses. Times include remeshing and field evaluation.
Next check the 10 GHz metal spill run and independent coating, cavity,
thin material, junction and hard surface cases against GHOST.

## Cyclic reduction on junctions

Use python -m unittest checks.test_modal_regions checks.test_cyclic
checks.test_joint_symmetry. The ten tests passed here including
independent full-matrix fields for an open resistive disk, a partial
coating, unlike touching dielectrics, a buried PEC and a resistive
film across a three-way seam. Rotate the entire signed flux basis of
every propagation region, including traces hidden from air. Require
every meridian strip to be complete with a constant block label in angle.
Added checks.ghost_compare for held-out meridians against independent
GHOST fields. Next score these with --prepare then without, one process
per case. The metal trial remains in progress.

## Separated physical row pilot

Windows 52979919515 passed. Reproduce results/axial_pilot.jsonl with
OPENBLAS_NUM_THREADS=1 python -m checks.axial_trial --threads 1.
These one-thread EPYC 9V74 process times shared the host with the
metal survey. Validate on columns excluded from training, then on
sampled rows of the whole width. Compare the full reconstructed
384-row panel with the uncompressed integration. On the left block
at 3 GHz, 144 training columns gave relative Frobenius error 4.14e−6
yet the worst column was 1.36e−4. Increasing to 288 cut those to
8.91e−7 and 3.42e−5. On the right block the first interpolation used
0.51 CPU s with 9.26e−7 relative error compared with 1.26 s to
assemble directly. Next implement a guarded hierarchical variant with
exact rows retained for current checks and direct fallback. Benchmark
whole sweeps before recommending its use.

## Axially aligned hierarchy

Run python -m unittest checks.test_axial checks.test_hierarchy. Eight
tests passed, including a known complex matrix with signed rotations
and both repeated and scalar sectors. Reproduce results/axial_small.jsonl
using OPENBLAS_NUM_THREADS=1 python -m checks.measure rocket 1.5
--compare scratch/projected-rocket-1.5.npy --options with the exact
options objects there. Same mesh as the earlier dense profile.
At leaf size 384, no interpolation and 0.0093 dB worst above cutoff.
At 512 with scratch, one accepted group out of two, 5,815,180 integrated
entries versus 6,131,664 full, 0.0093 dB worst above and 0.0258 dB weak.
Linux EPYC 9V74 one thread, 12.01 s and 252 MiB then 17.51 s and
174 MiB during the 10 GHz job. The smaller problem favors dense. Keep
the experimental mode opt-in until larger isolated comparisons. Next
address the storage and work in the merged blocks and audit the odd
meshes. Current long-run progress is in scratch/spill10.log.

## New controls for the awkward meshes

Windows 52981218352 passed. python -m unittest checks.test_multipoles
checks the orthonormality of vector spherical waves, independent Mie
series with translation for PEC, impedance and complex eps/mu, a mixed
pair, reciprocity and the volume of four independent exterior meshes.
The GHOST metal solver required one connected meridian and refused
the separated balls. Use outgoing spherical waves with direct surface
projection to translate between the spheres. For
results/odd_round_controls.jsonl use OPENBLAS_NUM_THREADS=1 and
OMP_NUM_THREADS=1 python -m checks.challenge --prepare can_without_lid
two_balls_apart. The peak-normalized difference between degree 7 and
11 was 2.10e−9 for the pair. The open can changed 0.1304 dB worst from
16 to 32 GHOST panels per wavelength. Both during the disk trial.
Next run the entire challenge script with --prepare, --solve and then
no arguments for all-channel scoring. This is separate from tuning.

## Trim the last QR batch

From the 3 GHz dense pilot in scratch/factor-3.npz, set
OPENBLAS_NUM_THREADS=1 and use python -m checks.compression_profile,
python -m checks.trim_trial and python -m checks.trim_sweep --threads 1
for their namesake result files. The latter uses the 1.5 GHz saved dense
survey. All on the Linux EPYC 9V74, one thread during the 10 GHz trial.
On the first block, projections and residual updates took 0.55 and
0.43 of 1.25 s compression time. Retention on the five blocks fell
from 39,232,512 bytes to 30,514,176 at worst 3.86e−6 relative
Frobenius error, recomputed with double products. The variable-batch
variant used 31,925,952 and more CPU time there. At 1.5 GHz the
untrimmed run took 14.61 s, 251 MiB, worst 0.0092 dB through the
floor and 0.0256 dB weak. Fixed trimmed 14.54 s, 248 MiB, 0.0092
and 0.0258 dB, factors 33.54 versus 39.65 MB. Variable 11.52 s,
247 MiB, 0.0092 and 0.0258 dB with 32.31 MB of factors. Keep the
fixed batch for large matrices pending isolated repeats at larger
sizes. Trim the excess under a norm bound by default. Next reduce the
factor workspace and test if the memory model predicts the large run.

## In-place leaf factorization and parent row views

Use OPENBLAS_NUM_THREADS=1 python -m checks.workspace with defaults,
then --leaf 2048 --depth 0. Compare the fullwave package from b9b5dcc
(original) with this one (--label views). Linux EPYC 9V74 one thread
during the 10 GHz test. See results/workspace.jsonl. With 7,168 currents
and 192 known columns, the factor and substitution took 1.77 s and
2.45 s respectively for the old and new versions, peaks 212 and 200 MiB.
For a single leaf, 0.81 and 0.62 s, peaks 124 and 98 MiB. Relative
current errors below 3.05e−7 in both. Adopt for memory, repeat timings
on an idle CPU. The factor ledger now charges the dense diagonal once.
python -m unittest checks.test_axial checks.test_hierarchy
checks.test_blocked checks.test_cyclic passed, including offset
substitution in both precisions, unrelated rows unchanged. Next test
work-limit decisions at large ranks and complete the physical-method
notes while the large job continues.

## Reciprocal quadrature

Both libraries built twice with matching hashes (python native/build.py
--install then python native/build.py). Use OPENBLAS_NUM_THREADS=1
python -m checks.reciprocal followed by --reciprocal to recreate
results/reciprocal.jsonl. Linux EPYC 9V74 one thread during the large
survey. The one-sided source analytic rule gave relative transpose
defects up to 1.54e−4 even in symmetric formulations. Averaging the
two orders on close pairs reduced all four defects below 3.4e−16.
The CFIE remains nonsymmetric. This is a discrete equivalence test
against the full matrix, no claim of absolute field accuracy. Next
use the reciprocal matrices for a symmetric HODLR variant, including
scaling by orbit size and direct physical rows for residuals.

## One reciprocal half and a symmetric inverse correction

python -m unittest checks.test_symmetric checks.test_axial
checks.test_hierarchy passed all twelve tests. The symmetric option
stores only the upper siblings after correcting the left normalization
by orbit multiplicity. For a symmetric child A, Uᵀ A⁻¹ b can be
computed as (A⁻¹ U)ᵀ b, so release both original outer factors.
Verify with new physical rows covering both triangles. Reprice the
10 GHz, 100+15j ohm survey with python -m checks.spill_plans --symmetric
for results/sym_plan.jsonl. The preflight is now 17.79 GB including
interior checks and 38.05 GB disk. This host has a smaller budget.
Next profile real coated blocks, address high-rank recompression and
use bounded factor storage. The 10 GHz metal survey is still running
from 49b7cd2 at this step.

## Adjacent layer stacks and risers

A common vertex offset on covered faces now joins stacks of different
depths. Intersect the two sets of vertical material intervals at each
seam. Split both ends of each riser at all incident height breakpoints,
including third stacks. A uniform coating can follow a joined solid.
python -m unittest checks.test_stacks checks.test_regions passed. The
tests check three different stack heights at a corner, a stepped planar
coating, exact enclosed volumes, reciprocity and a fused metal support.
Reproduce results/stack_balance.jsonl with OPENBLAS_NUM_THREADS=1
python -m checks.balance --names step step_loss --threads 1 --minimum 100.
Linux EPYC 9V74 during the disk run. Lossless optical theorem mismatch
0.086% or smaller. With loss, absorption fractions 11.70% and 5.12%.
Added the two shapes to checks.long. Next evaluate the coated survey
and improve large-factor memory limits.

## Two coated rocket inputs

Windows 52984564311 passed. For results/initial_coated_plans.jsonl, run
python -m checks.coated_suite KIND survey --ghz 1.5 --threads 1 --plan
with KIND loaded and layer. EPYC 9V74 Linux during the metal run. At
1.5 GHz, the uniform 100+15j ohm model gave 13,272 currents. The
physical 0.002 m layer was refused at the sharp fin bevels. A layer
extended to the intersection of offset planes can change the tip
position by many layer thicknesses. Check whether such a construction
is geometrically valid and require an explicit choice before using it.

## Paired physical layer mesh

Uniform stacks transport the CAD offset on a single frequency-dependent
mesh. Keep the default miter bound and give an explicit miter_limit for
a truly sharp offset intersection. Refuse inversions and self-intersections.
Sample the geometry discrepancy on the corresponding material interface.
python -m unittest checks.test_stacks passed including the sharp wedge,
exterior volumes with a distant origin, and duplicate media. The original
1.5 GHz rocket layer still refuses by default. On Linux EPYC 9V74,
python -m checks.coated_suite layer survey --ghz 1.5 --threads 1 --plan
--options '{"miter_limit":12}' during the metal run produced
results/paired_plan.jsonl. The planned model has 56,772 currents. On
this surface, the longest miter is 10.25 times the normal thickness,
so the solver warns about the physical tip. This is a geometry result.
The electromagnetic solve and refinement check are still outstanding.
Next separate workspace by phase and bound recompression by actual rank.

## Separate hierarchy workspace budgets

The regional and modal checks passed here. Thirteen tests passed with
python -m unittest checks.test_hierarchy checks.test_symmetric
checks.test_axial. These include hard disk cap refusal with scratch
cleanup and the three actual phase limits. For results/phase_plans.jsonl
run python -m checks.spill_plans --symmetric --leaf N for N of 1280,
896 and 448. The largest impedance survey at 10 GHz, leaf 896, now
estimates 12.51 GB RAM including probes and 36.92 GB disk. Factorization
can use the memory released by the physical assembly slabs. An explicit
scratch_gb option caps compressed storage below forecast if needed.
Next measure rank-aware merges and the final metal profile. Keep the
original 10 GHz results separate as they use the earlier memory logic.

## Progressive range workspace

Run OPENBLAS_NUM_THREADS=1 python -m checks.merge --mb N --label L
with N of 450, 95 and 48. For L=before use fullwave from 82aa999.
For L=progressive use this step. Compare results/merge_before.jsonl
and results/merge_after.jsonl. Linux EPYC 9V74, one thread during
the metal solve. Original 450 MB pilot, 3.76 s including validation,
156 MiB process peak, 2.93e−6 Frobenius error. Smaller allowances
refused because the prior guard reserved 169.28 MB. Progressive 95 MB
pilot, 5.66 s including validation, 156 MiB, same error and 68.81 MB
managed. At 48 MB the recursion took 7.92 s, 141 MiB, 2.09e−6 error,
47.95 MB managed. Only solver block workspace counts against this
experimental cap. Allow for interpreter, pilot generation and comparison
products separately. The QR cap shrinks the final batch rather than
raising the residual tolerance. Thirteen hierarchy, symmetry and trimming
tests passed, plus the tight recursion test after the batch adjustment.
Next reuse expensive wave projections between blocks when scratch permits.

## Scratch reuse for incident waves

In results/axial_small.jsonl the chunked 1.5 GHz profile spent 5.54 s
of 17.51 s in excitation (timing conditions and errors in the axial
entry above). The same waves were regenerated for every block. Reuse
them in spare spool space. De-duplicate the receive array when it is
the incident array. Add cache_waves=true for an explicit allowance
and false to disable. Seven tests passed via python -m unittest
checks.test_disk including full-field equivalence and partial cache
with the low cap. Run python -m checks.cache_sweep on an idle CPU for
the comparison with scratch/projected-rocket-{1.5,3}.npy. The first
10 GHz run is still factoring the symmetry blocks.

## Production surface derivation

Windows job 52986250279 passed. METHOD.md now includes the one-sided
potential jump convention, closed-conductor blend, two-current opaque
load and its exterior trace check, regional cycle basis, film terms,
and geometry of layer ends and uniform shells. The four smaller sectors
of the 10 GHz job have passed through substitution. Next check the
largest block and document the volume and factor equations.

## Production solution and volume equations

Documented the source-cell Hessian, polarization coupling signs, partial
cells, GMRES residual and extrapolation. Also recorded the symmetry
reduction, Fourier and QR angular checks, direct Woodbury formulas,
error tests and the distinction between dense refinement and a
projected hierarchical test. See METHOD.md. The metal job is still
working through the largest block. Next measure the actual profile,
cache sweeps, coated fields and the independent meridian cases.

## High-degree narrow-gap control

Windows 52986467622 passed. python -m unittest checks.test_multipoles
passed all six tests. For collinear spheres use a separate degree matrix
per azimuthal index. The reference integrates the illumination exactly
in longitude via the Jacobi-Anger expansion and the translations on
one meridian. Check against full vector-harmonic translation, including
a rotated mixed pair. For results/gap_pilot.jsonl and gap_high.jsonl
run OPENBLAS_NUM_THREADS=1 python -m checks.gaps pec .25 --prepare
--degree D for D of 48 then 96. EPYC 9V74 Linux one thread while the
10 GHz run was active. At gap 0.25 mm, 1.05 GHz and 400 polarization
samples, the difference from degree 24 to 48 was 0.2621 dB worst
(1.82 s, 72 MiB for the higher reference) and from 48 to 96 it was
0.00757 dB (3.58 s, 106 MiB). This controls the reference only.
Next compare the 3-D solver on both irregular and ring input meshes.

## Classic 64-bit Exodus

The repository Exodus implementation refused CDF-5. Added a fixed-array
XDR reader including 64-bit mesh sizes, offsets and node indices. Run
python -m unittest checks.test_files.Files.test_exodus_classic for the
three classic encodings and a truncated file. Fixtures are generated
here with python -m checks.exodus_examples using netCDF4 1.7.3 and
cftime 1.6.5 as test writers only. The script also emits two netCDF-4
files. Keep those for the following HDF5 step. Match all five to the
same two named blocks without adding packages to the user's install.

## First 10 GHz metal survey finished and flagged

Linux EPYC 9V74, four threads, assembly rocket scaled to 100 inches,
360 looks, 237,204 currents, code at 49b7cd2. Repeat with
python -m checks.measure rocket 10 --options '{"quality":"survey","algorithm":"hierarchical","scratch_dir":"scratch"}' --save scratch/spill-rocket-10.npy
in results/rocket_10_spill.jsonl. The run took 3578.50 s and 7605 MiB
peak RSS with 18.04 GB on disk, including some contention with short
tests and builds. All scratch factors were released. Projected linear
residual 8.50e−6, reciprocity error 8.22e−16 of peak. No independent truth
for this body. **Do not claim success on accuracy.** The interior check
warned at a point near the nose. Maximum uncanceled field 0.549, RMS
0.0428 of the incident wave. The direct profile spent 1560 s integrating,
231 s reducing, 552 s compressing and 932 s factoring. The time goal
was narrowly met for this coarse survey only. Test current axial and
cached paths, then compare the same and finer meshes at 10 GHz. First
measure the speed and errors of the modified code on smaller metal and
loaded problems before committing to another long sweep.

## Standalone netCDF-4 Exodus path

Added a read-only subset of the HDF5 file format. It checks metadata
checksums, follows local compact and dense group links, reads fixed
primitive arrays and rebuilds common deflated, shuffled chunked meshes.
Unsupported layouts fall back to h5py only if it is present. Metadata
damage and external storage are refused. No HDF5 binary is bundled.
The checksum is a Python implementation of the public-domain Jenkins
lookup3 algorithm required by the HDF5 format. Run python -m unittest
checks.test_files. All six tests passed without h5py, including the
five Exodus encodings, damaged-header refusal and GRIM interoperability.
The optional writer test python -m checks.exodus_examples --stress
repeats the comparison on up to 210 compressed block arrays. Those
counts all passed in the pilot. Next inspect the cache and axial timing
pairs, then compare the loaded surface models and meridian controls.

## Cached sweep timing

Use python -m checks.cache_sweep for results/wave_cache.jsonl. EPYC
9V74 Linux, four threads, some light file checks during the first
pair. Against the original dense survey fields, worst above-cutoff
and weaker differences were 0.00935 and 0.02543 dB at 1.5 GHz with
or without reuse. Time and peak were 13.95 s, 174 MiB without and
10.41 s, 174 MiB with reuse. At 3 GHz these were 0.01450 and 0.02418 dB,
78.50 s and 534 MiB versus 73.82 s and 533 MiB. The latter projected
waves once for 0.85 s, wrote them in 0.19 s and read them in 0.38 s
versus 4.81 s repeated excitation. Both 3 GHz results trigger the same
interior warning (0.205). This is a speed test against the same mesh.
Next score the axial profile with the ordinary leaf size then investigate
the small number of interpolation acceptances and frequency reuse.

## Whole axial solves

Reproduce results/ax_trials.jsonl with python -m checks.rocket_suite
run ax --options '{"quality":"survey","algorithm":"axial"}' --ghz 1.5 3 4,
then python -m checks.rocket_suite score results/ax_trials.jsonl for
results/ax_agreement.jsonl. Against the common finer control, EPYC 9V74
Linux four threads, with a short development test at 4 GHz. At 1.5,
3 and 4 GHz elapsed 5.64, 42.85 and 92.79 s, peak 264, 876 and 1477 MiB.
Worst above-cutoff differences 3.888, 3.738 and 2.171 dB. Weak worst
4.882, 15.401 and 5.978 dB. All seven 3 GHz interpolation groups
passed, reducing 81.34 million matrix evaluations to 59.52 million.
At this size that does not pay back the overhead relative to dense.
Keep the shortcut optional. Next compare dense and symmetric two-current
surveys and check whether frequency interpolation reduces work safely.

## Explicit, checked short-band sweeps

Run python -m unittest checks.test_frequency. All three passed. The
generator retains directly solved frequencies in original grid order,
including independent checks. It tests a second polynomial at all
predicted positions. Cases with a spike in the validation set, a mesh
change or a solver warning ran every frequency directly. The option is
disabled by default and unavailable in verification or material runs.
Next use python -m checks.frequency_trial direct then with a separate
tag, --reference direct and --tolerance 0.001 to measure actual end-to-end
cost versus the independent series. Look for redundant remeshing.

## Dense impedance comparison fields

Reproduce results/loaded_dense.jsonl with python -m checks.coated_suite
loaded dense --ghz 1.5 3 --options '{"algorithm":"dense"}'. Linux
EPYC 9V74 four threads with one short probe pilot near the end. At
1.5 GHz, 13,272 unknowns, 12.90 s and 572 MiB with full residual
3.68e−13 and worst interior leakage 0.0544 of incident. At 3 GHz,
49,536 unknowns, 138.26 s and 5498 MiB with full residual 1.10e−12
and worst leakage 0.0946. These are algebra and consistency checks,
not absolute accuracy. Next compare the symmetric solve with these
two fields and compare both to a physically finer mesh.

## Symmetric loaded comparison

Windows job 52989166067 passed including frequency reuse. Use
python -m checks.coated_suite loaded symmetric --ghz 1.5 3 --reference dense --options '{"scratch_dir":"scratch","cache_waves":true}'
for results/loaded_symmetric.jsonl. On the same EPYC 9V74 Linux with
four threads the symmetric run at 1.5 GHz took 35.03 s, 250 MiB and
differed from the dense run by at most 0.0000891 dB above the cutoff
and 0.000825 dB below. At 3 GHz timing was 138.09 s, 960 MiB and
differences were 0.000251 and 0.00226 dB. This saves memory more
reliably than time. Next compare with independent controls and add
interior constraints to the symmetric solve for closed metal.

## Fine sweep through a discrete cavity pole

OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.resonance
gives results/poles.jsonl. Linearized the discrete electric operator at
1.3091 GHz, twice. The pole center on this mesh of 576 currents is
1.31509574 GHz. At 21 frequencies and 90 co-polar returns per frequency
the electric solve reached 19.59 times unit incident field in the
independent probes. CHIEF using 20 other points reduced this to 0.00101.
Blends of 1%, 3%, 5% and 50% reached 0.0443, 0.0144, 0.00882 and
0.00938 respectively. Worst dB errors against the metal sphere series
in that order including electric and CHIEF were 0.632, 0.629, 0.629,
0.627, 0.626 and 0.765. No weak co-polar samples. The inexact resonance
is much more visible inside the sphere than outside. EPYC 9V74 Linux
one thread, peak 94 MiB. Each record separates shared assembly and
algebra elapsed time. Next try a low-rank correction using the symmetric
factors and measure its accuracy against the rectangular solve.

## First frequency profile

For results/frequency_trial.jsonl on EPYC 9V74 Linux one thread run
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.frequency_trial direct
then repeat with checked --reference direct --tolerance .001. The 65
frequencies from 0.66 to 0.81 GHz took 16.79 s and 67.37 MiB directly
or 5.43 s and 67.27 MiB with 21 direct solves and 44 interpolated.
Both reached 0.31633 dB worst error against the sphere series. No weak
co-polar samples. The methods differed by 4.74e-11 of complex peak.
Meshing cost 6.19 and 1.80 s despite a constant mesh target. Reuse
the mesh only when its inputs agree exactly, then repeat this profile.

## Interior least squares on symmetric factors

python -m unittest checks.test_chief passed all five. Compared with
rectangular column-pivoted QR on all physical rows, including opaque
loads, repeated mirror sectors, fixed transmitter, reduced angular
batches, disk and identity. Also matched the boundary change and
held-out probe maximum. Kept all illuminations in this mode as the
fit points need not share mirror symmetries. The small system uses
two extra triangular substitutions per field component per lift.
The normal condition near a numerical pole can still spoil these
inverse operations. Keep the combined field as the default. Next
check the rocket survey at 1.5, 3 and 4 GHz against the fine controls.

## Independent GHOST controls

See results/MERIDIANS.md for the commands, hardware, peak memory, elapsed
and per-target differences from the reference and all misses over 1 dB.
The nine qualified GHOST controls used 16 then 32 panels in their own
meridian solver. Reference changes were at most 0.061 dB through the
floor and 0.147 dB below. The production standard profile was within
0.877 dB on every above-floor return. Weak VV on the thin metal disk at
87.5 and 92.5 degrees was high by 3.57 dB. GHOST refuses a two-medium
partition without a conductor, so keep that comparison open for the
volume method. A separately identified split coating on a metal core
tested a type 5 material junction successfully. Next check the fin
at higher resolution and the same controls without cyclic sectors.

## Exact mesh reuse within a sweep

Run python -m unittest checks.test_frequency. All five passed including
independent coarse and verified meshes, frequency-dependent removal
of a whole region and unchanged constant-media fields. Keep one mesh
per refinement level when the target and geometry are identical.
Rebuild the operator and its integrals. Bulk tables can change topology
and bypass this cache. For results/frequency_mesh.jsonl repeat the
previous profile on EPYC 9V74 Linux one thread with tags reused and
interpolated, both with --reference direct and the latter also with
--tolerance .001. Elapsed times fell to 11.40 and 3.80 s, peaks 67.38
and 67.29 MiB. Meshing and setup took 0.609 and 0.240 s, respectively.
The reference difference was unchanged at 0.31633 dB worst. No complex
change for the direct run. Next check the new reciprocal constrained
sweep and the narrow-gap references.

## Reciprocal constraints on a long body

For results/rocket_chief.jsonl use python -m checks.rocket_suite run chief --options '{"quality":"survey","algorithm":"symmetric","share":0,"chief_points":20}' --ghz 1.5 3 4.
EPYC 9V74 Linux, four threads with a short test during the middle
run. Against the common finer control, 1.5 GHz took 18.43 s, 319 MiB
with 4.010 dB worst at the cutoff and 4.422 dB weak. Fitting did help
the independent interior field (0.218 down to 0.0214 of incident).
The default compression settings refused 3 and 4 GHz on high projected
residuals (0.000497 and 0.000727). Keep the blend, try double precision
at tighter tolerance and do not loosen the test. The narrow-gap control
runs are complete. For results/gaps_control.jsonl use one thread, run
python -m checks.gaps KIND MM --prepare --degree D for each of pec, mixed,
bulk and opaque. At 0.25 mm use 96 and at 2 and 12 mm use 48.
Worst reference change for higher degree was 0.0138 dB. Next test
geometry protection on these cases. The first 0.25 mm mesh was refused.

## Local clearance refinement

The coarse surface fit closed the 0.25 mm gap on an irregular icosphere
pair. Search for opposing faces, protect minimum-clearance vertices,
grade the local edge length using a chord-sag estimate and cap the fit.
Record the measured result. python -m unittest checks.test_proximity
checks.test_remesh passed all eight checks. Verified both binaries with
python native/build.py after installing the new clearance tree. Previous
Windows run 52990897486 passed.
For results/gap_pin.jsonl set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to
one, then python -m checks.gap_grades S for S of .06, .0225 and .01.
On EPYC 9V74 Linux one thread overlapping the four-thread ring tests,
the minimum stayed at 0.250 mm. Worst of 400 polarizations versus
degree 96 was 0.7060, 0.6323 and 0.5928 dB respectively. No weak
samples. Times 16.07, 18.05 and 38.78 s, peak 349, 386 and 453 MiB.
Keep the middle setting for standard and the smallest for fine.
The input is faceted even before remeshing. No claim of convergence
to a mathematical sphere. Next repeat on the mixed and loaded pairs
and verify convergence with dense and ring controls.

## Fourier cuts on arbitrary volume grids

On EPYC 9V74 Linux set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to
one. These trials overlapped the ring benchmark. python -m cProfile
-o scratch/volume.profile -m checks.volume_angles direct --count 80
gives results/volume_pilot.jsonl. The sphere test took 6.44 s and
69.3 MiB with 0.3144 dB co-polar worst against Mie. Convolution took
3.29 s of 5.16 s in the field loop. For results/volume_direct.jsonl
and volume_interpolated.jsonl run python -m checks.volume_angles MODE
--kind NAME with direct then checked for sphere and tensor. For 360
azimuths the shifted sphere took 20.82 s, 65.9 MiB direct or 7.26 s,
65.8 MiB with interpolation. Both within 0.315 dB for co-polar returns.
The graded anisotropic box took 35.89 s, 63.5 MiB with relative residual
2.00e-7 or 4.54 s, 63.8 MiB. Each new solve used 51 training samples
and 13 separate checks. The tensor comparison differed by 0.000229 dB
worst through the floor. Two weak cross-polar samples at 180 degrees
showed up to 148.7 dB due to leakage of 5.37e-10 m versus direct
values below 3e-18 m. Next resolve these isolated nulls explicitly.
python -m unittest checks.test_cuts checks.test_volume passed nine.

## Deep nulls in sampled volume sweeps

Reproduce results/volume_checked.jsonl with the same checked commands
as above. Repeat the earlier values at 71d1128. Match a likely null
in a channel with visible energy to a direct solve. Kept the general
angular cache and its holdouts. On EPYC 9V74 Linux one thread with
the other gap benchmark active, sphere 67 of 360 looks, 4.49 s, 65.86
MiB, 0.3144 dB co-polar worst against Mie. Box 65 of 360 looks, 9.43 s,
63.73 MiB. Differences from direct volume iteration up to 0.000229 dB
above and 0.000396 dB below the cutoff for the tensor case. This is
a numerical consistency test on a coarse grid. No exact result known
for that medium. python -m unittest checks.test_cuts passed including
explicit null reevaluation. Next improve complex media assembly.

## Paired absorbing-media integration

Before changing native code, profiled two-current operator strips
with python -m checks.kernel_pair --stages 0 1 --count 32 --repeats 2.
One thread on EPYC 9V74 Linux overlapping the ring job. The legacy
paired stage has no effect in lossy media, confirmed by exact equality
there in results/kernel_before.jsonl. See results/MATERIAL_KERNEL.md
for the independent timing comparison, hardware, all errors and
commands after the change. Apply binary range reduction to passive
attenuation, account for the imaginary wavenumber in the gradient
and reuse the affine source moments in the lower-order dual kernel.
At standard order the coating and absorber assembly times improved
by 21% and 13% respectively, and at fine order by 26% and 13% with
the chosen settings. Strip errors under 6e-15 relative Frobenius.
Both new binaries matched on rebuilding. python -m unittest
checks.test_material_kernel passed. Next check the two-current
spheres, actual Austin targets and geometry challenge controls.

## Matched ring and unstructured tests

Reproduce results/gaps_standard.jsonl and results/GAPS.md with the
commands in the latter table. These are the original unstructured
results with gap_refine disabled, plus all 12 ring cases. The ring
benchmarks used cyclic solution on the full mesh, 96 sectors, 70
sampled directions including checks. All four channels here compare
with the collinear sphere multipole solver after a fixed rotation.
Largest above-floor difference for the ring tests was 0.3102 dB for
the closest loaded pair. Some timings included simultaneous short tests
and builds. The separate results/gaps_refined.jsonl run uses the new
unstructured defaults, including local clearance refinement. Compare
the finished records when available. Austin and challenge suites follow.

## Narrow-gap repeat after local refinement

Run the ico commands in results/GAPS.md with four threads and default
options, then python -m checks.gap_report results/gaps_refined.jsonl.
All 12 updated irregular inputs solved. At 0.25 mm the largest
above-floor difference from the higher-degree control was 1.739 dB on
the loaded pair. This was the only above-floor miss over 1 dB in that
case. For the same gap the PEC, mixed and bulk pairs stayed within
0.633, 0.043 and 0.063 dB respectively. No error over 3 dB in the
four-polarization table. Per-run measurements with cpu and memory are
in the table and corresponding raw JSON. Next compare with the held-out
plate and almond records. Keep measurements distinct from the benchmark
simulation and compare the two Austin data sources directly.

## Austin low band

See results/AUSTIN.md for all commands, problem names, UT Austin
source revision, machine, timings, peak memory and errors. No per-target
tuning. The new table also compares the published calculations against
measurements without involving this solver. IIC at 2.56 GHz differs
from the benchmark computation by at most 0.449 dB through the cutoff,
yet misses measurement by 46.52 dB at 61.5 degrees HH. The benchmark
simulation has a discrepancy of 48.15 dB there. IIIA at 3.5 GHz has
one miss versus the published computation, 3.861 dB at 130 degrees
HH, with no warning. See results/austin_misses.csv for all misses.
The four-thread Windows workflow 52993260030 completed successfully
on the new material kernel. Next check the almond at higher resolution,
then the prepared odd inputs and axial rank pilots.

## Axial pilot at the target frequency

Use four threads, python -m checks.axial_cost --kind pec --stride 8
then python -m checks.axial_cost --kind loaded --leaf 896 --stride 16
to create results/axial_cost.jsonl. Run python -m checks.axial_summary.
These are training and withheld-column calculations only, with no
fields or factors. The 10 GHz PEC sample accepted 11 of 25 trials at
a worst checked column error of 1.193e-5. Projected integration count
65.65% of direct. Setup plus pilots took 130.82 s at 281.84 MiB peak.
For 100+15j ohms, 474408 currents with leaf size 896, none of 29
trials passed. Including witness rows and unsuccessful trials gives
120.50% of direct upper-half entries. Setup plus pilots 101.79 s at
383.52 MiB. Both EPYC 9V74 Linux overlapping challenge and volume
runs. No wall extrapolation from these counts. Interpolation of a
sparse pivot subset activates neighboring panel halves, and row
checks can still reject accepted column interpolants. Next increase
leaf size in the loaded pilots. Profile fast paths for the fallback.

## Austin verification and large dual strips

Regenerate results/austin_verify.jsonl with the second group of commands
in results/AUSTIN.md. Overlapping the other classification runs. Mesh
verification flagged the HH samples at indices 260 and 261 (130 and
130.5 degrees) on IIIA. The worst computed comparison improved to
1.055 dB, versus 4.307 dB against measurement. IIIB improved to
0.285 dB against the benchmark simulation, with a warning at 160.5
degrees. IIC still differed from measurement by 47.73 dB with no
warning. The verification checks can only test numerical consistency.

For results/axial_size.jsonl set BLAS and OMP threads to one. Run
python -m checks.axial_cost --threads 1 --kind loaded --leaf N --stride 8
with N = 1280 and 2048. Run python -m checks.axial_summary
results/axial_size.jsonl. Same Linux EPYC processor with the odd inputs,
Austin and volume checks running. At 10 GHz for 474408 unknowns, N =
1280 accepted 4 of 28 trials, 100.88% predicted entries, worst column
error 2.06e-6, 83.59 s at 372.52 MiB. N = 2048 accepted 6 of 14,
74.07%, 9.25e-6, 104.20 s at 372.89 MiB. The setup time and ID
alone are included. Try the wider layout if the workspace fits.
Next compare vector kernels without other multi-threaded tests.

## Seventeen challenge inputs

See results/CHALLENGE.md for command sequence, per-run processor,
threads, time, peak memory, errors and which controls are independent.
The four contact and crossing cases have separately constructed
exteriors. Of 17 inputs, 14 solved and the three expected refusals
gave reasons. The greatest through-floor discrepancy was 1.321 dB
on the open can. Five weak discrepancies exceeded 3 dB, all cross
returns for the intersecting boxes at 45 degrees azimuth. Worst
7.817 dB. This is a geometric mirror plane where leakage should be
checked in absolute units. Preserve all these comparisons. Next
investigate how the principal axes choose a plane on repeated moments.

## Native CPU dispatch

The 10 GHz profile in results/rocket_10_spill.jsonl motivated
vectorization over separate source panels. See results/WIDE.md
for the pilot and larger repeat with commands, hardware, CPU and
wall medians, peak memory, and numerical errors. No abscissae
or near integration changed. The widest implementation improved
one-thread real combined-field assembly by 1.609 times, pure
electric by 1.582 times and paired currents by 1.437 times on
the larger repeat. Relative Frobenius differences below 8e-15
versus direct scalar waves. Tests exercise partial groups and sparse
supports. Use four- or eight-lane instructions only inside targeted
functions after CPUID and OS state checks. Older x64 machines stay
on SSE2. Rebuilt both libraries and confirmed the bytes with python
native/build.py. All 12 tests passed with python -m unittest
checks.test_wide checks.test_metal checks.test_projection
checks.test_material_kernel. Next run the axial 10 GHz sweep.

## Threefold symmetry and zero leakage

With two equal inertia eigenvalues and no fourth harmonic, use a
sixth surface moment for a candidate mirror normal. Keep testing the
actual surface before splitting the matrix. python -m unittest
checks.test_alignment passed all three tests including rotated and
overlapping boxes. See the repeat commands in results/CHALLENGE.md.
With the new vector kernel and alignment the 45 degree amplitudes
fell below 6.31e-17 m in both cross-polar channels. Maximum dB change
among the other 2888 samples was 0.2184 versus an independent finer
exterior. No samples over 3 dB. The original score list is unchanged.
Next document the independent volume refinement experiment. The
10 GHz axial run is in progress with the vector dispatch at 649222d.

## Independent volume check of a dielectric junction

See results/PARTITION.md for the command sequence, all errors, CPU,
time and memory. For a cylinder split into two magnetic and dielectric
media, the normalized maximum complex difference from the fine surface
calculation decreased for every grid from 14 through 56 cells across
the length. The largest dB error increased from 2.204 dB at 28 cells
to 10.763 dB at 40, then decreased to 8.461 dB at 56. The 30 degree HH
return is the problem. Extrapolation in cell width on the finest
pair reduced that miss to 1.598 dB. It was less reliable on coarser
pairs. Retain the experimental and junction warnings. Use the surface
method for piecewise homogeneous materials. Next work on memory
consumption of the largest reciprocal factors while the 10 GHz
comparison runs.

## Reuse of consumed disk sections

The original 10 GHz profile retained 18.04 GB of packed leaves
until the end of the run. Release each temporary strip only when
its diagonal or combined off-diagonal block has been recovered.
Use sorted free intervals and split a request across several holes
when necessary. Report peak file length, reads, writes, reused
bytes and remaining live bytes under hierarchy.scratch_io. The
default wave cache can use this space, preserving the hard cap.
The new solver checks that no live arrays remain before success.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest
checks.test_disk checks.test_hierarchy checks.test_symmetric passed
20 tests, including fragmented C- and F-order transfers, cancellation
and a disk-versus-RAM field check. Next allow completed subfactors
to use that space when their resident footprint exceeds the budget.

## Disk-backed subfactors

Use the benchmark in results/FACTORS.md. Before committing the
implementation, ran the same harness against f1e3122. Both variants
rejected 16 MiB and 8 MiB factor caps. Register only completed
arrays and move them to reusable file extents under pressure, counting
one maximum-sized transfer in RAM for each BLAS operation. Forecast
both the resident factor estimate and an active panel allowance.
A solve requiring dynamic storage warns up front. Ranks and failed
compressions can still exceed a hard cap. Now both variants pass
at 16 MiB with the same column errors as at 100 MiB. Symmetric also
passes at 8 MiB. The general solve still refuses that cap. All costs,
column errors, and commands are in the table. python -m unittest
checks.test_disk checks.test_hierarchy checks.test_symmetric
checks.test_axial checks.test_factor_store passed in two groups
of 23 and two with one BLAS thread. Windows runs 52995982949 and
52996137060 passed. Next reduce the lifetime of pending corners.

## Pending coupling arrays

Tracing the failed 8 MiB general case showed 7620608 bytes already
counted before a diagonal needed another 2099200. Keep an ordered
list of parent matrices that can go to disk while descendants are
active. Reacquire all of them before using the join. Account for
in-place general inverse images and the largest child correction.
The deferred rows of results/FACTORS.md give the before and after
commands, all resources and exact solution differences. The general
8 MiB factorization now finished at 8375616 working bytes, maximum
relative solution error 5.56e-7. The reciprocal test used 8368704
bytes, 2.70e-7. Same peak file sizes as initially assembled.
python -m unittest checks.test_factor_store checks.test_symmetric
checks.test_hierarchy passed 13 tests on one BLAS thread. The 10 GHz
run is still using the previous storage algorithm. Next quantify
redundancy after the symmetry projection to reduce its disk demand.

## Compression within each projected block

Measured the first axial group against the remote half of the
survey rocket before changing the solver. On the two 3 and 4 GHz
targets the accepted physical interpolants were much larger than
needed by each symmetry projection. See results/FOLD.md for all
measurements, methods and commands. Retain 19.54% to 21.82% of the
original bytes for these specific blocks with the full residual
sketch method. Relative errors under 3.34e-6. The sampled covariance
exceeded the 4e-6 target once. The full covariance used more CPU
for each test. Do not extrapolate the local storage reduction to
whole factors. Added the measured-residual path to both axial methods
with the original fallback. OPENBLAS_NUM_THREADS=1 python -m unittest
checks.test_axial checks.test_hierarchy checks.test_symmetric
checks.test_factor_store passed in a group of 17 plus the new test
of different ranks across a complete synthetic system. Next run
the finned-body comparison when the existing sweep releases the CPU.

## Checked arbitrary surface cuts

Profiled all directions before enabling interpolation. On the shifted
asymmetric case the direct run spent more time in incident fields,
substitution and residuals than in assembly. Use a full-period FFT
of the reaction with 13 additional off-grid directions per cut.
Account for the fixed transmitter, translation, rotations and
symmetry reduction in the plan. See results/ANGLES.md for complete
commands, timings (concurrent with ax10), memory and all-channel
errors. On the two loaded cuts the number of independent angles
dropped from 2880 to 81. The largest relative complex change across
the five tests was 1.16e-14. These test the interpolation only.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest
checks.test_cuts checks.test_api checks.test_hierarchy
checks.test_frequency checks.test_cyclic initially had two planning
errors after symmetry folding and one disk test with too few
directions for batching. Lowered the planner threshold and made
the disk test explicitly request direct evaluation. All eight
tests of checks.test_cuts and
checks.test_hierarchy.LowRank.test_spill_and_chunks passed on rerun.
Windows passes through 6124b85 in run 52998334672. Next check the
largest storage forecasts and a compression option for adjacent
axial strips. The earlier ax10 job is still assembling.

## Physical strip merge experiment

See results/EARLY.md for commands and complete measurements.
The directly integrated upper corner of the largest 2 GHz loaded
sector took 17.42 MB as separate compressed pieces and 11.90 MB
after a single merge. A quarter at a time gave 14.64 MB peak
and 11.85 MB final, increasing the merge time. Keep the extra pass
for jobs under explicit disk pressure. These checks compare every
matrix entry with the direct calculation. Fixed the previous
checks.merge synthetic driver to regenerate original data from
the RNG state, because consumed scratch arrays are now released.
OPENBLAS_NUM_THREADS=1 python -m checks.merge --leaf 96 --parts 6
--rank 24 --shared 32 --width 512 --mb 12 --label release passed
the reconstruction check at 1.16e-6 relative Frobenius. Next
implement the earlier merges with a bounded recovery path.

## Bounded early merges

Attempt a complete merge only when enough RAM can be reserved
and both disk arrays together would save at least 4%. Under an
explicit cap below the forecast also try quarter merges. The tests
exercise a full disk, an inadequate RAM budget, high ranks and
the solution of each D4 sector. Windows 52999428486 passed long
checks and caught a second multi-batch disk test shortened by the
new angle sampling. Made its direct angle requirement explicit.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest
checks.test_disk.OutOfCore.test_reuse_waves checks.test_hierarchy
checks.test_axial checks.test_factor_store checks.test_symmetric
passed 21 tests. For results/loaded_early.jsonl run

    python -m checks.coated_suite loaded early --ghz 1.5 --threads 1 --options '{"leaf_size":320,"scratch_dir":"scratch","scratch_gb":0.14,"angular_interpolation":false}' --reference dense

Against the prior dense run the Linux EPYC 9V74 one-thread result
during the large assembly took 50.20 s and 241.4 MiB. Five successful
merges, 16.30 MB to 12.25 MB. Maximum difference 0.000155 dB above
the floor and 0.00334 dB below. No physical truth implied. Next
monitor the final five sectors of the 10 GHz run and benchmark
the latest version on moderate sizes.

## Reciprocity test for a coupled volume and conductor

The variable-material path still excludes all metal. Before changing
it, test a direct link to a remeshed electric-current skin. For b
tested with the surface fluxes and normalized volume polarizations
p and q, reciprocity gives the load jk d³(C_Eᵀ p − C_Hᵀ q). C maps
surface coefficients to E and normalized H at the cell locations.
Test both terms against independent Cartesian derivatives of the point
Green function integrated on a box. OPENBLAS_NUM_THREADS=1
OMP_NUM_THREADS=1 python -m checks.hybrid_link > results/hybrid_link.jsonl.
Linux EPYC 9V74 one thread during the axial sweep, 0.694 s, 99.64 MiB,
relative Frobenius error below 4e-15 on the close group and 2.67e-7
for more distant sources. Next implement the Schur complement, retain
an independent set of inside-metal probes and compare with the exact
concentric series and vector spherical waves for separated targets.

## Coupling development

Windows 53000271664 passed both suites and the library check at
3667b11. The initial hybrid pilot used a plain rectangular
least-squares solve. The bistatic tensor check missed 0.001 relative
by 0.000035. Replacing the receiver by the stationary reaction reduced
the difference to 1.31e-9. Matching the interior source samples with
the surface test significantly improved the held-out fields. Taking
the entire exterior-only contrast without a static correction failed
a 10-cell shell check by 3.73 dB. The static slab model compared
favorably with the original laminate on three of four trial grids.
See results/hybrid_stages.jsonl, hybrid_ablation.jsonl and
hybrid_trace.jsonl. A finer metal mesh with too few near-wall
quadrature nodes then missed by 4.10 dB in hybrid_mesh.jsonl.
Check higher Gauss orders in hybrid_sampling.jsonl, rerun the final
controls and add the command table with all times and errors.
Before the latest spacing cap the tensor joint optical test passed
in hybrid_energy.jsonl. Repeat it before publishing.
The older 10 GHz axial solve is on its last block.

## Coupled PEC and graded media

See results/HYBRID.md, generated by python -m checks.hybrid_report
using the measurements from python -m checks.hybrid_suite. The
aligned Gauss rule kept all eight comparison sweeps within 0.79 dB
including weak channels. Errors in complex field still reached
12.21 percent of peak. The single shell check at the finer
conductor resolution improved from 4.096 to 0.612 dB by going
from second to third order. The lossless optical balance missed
by 1.12e-5 or less. The applied anisotropic box coating test
exposed a false refusal on shifted grids. When too few interior
check points are available by the original cell-center distance,
test the distance to the actual exterior sources as well as wall
clearance. OPENBLAS_NUM_THREADS=1 python -m unittest checks.test_hybrid
passed all five including the applied layer. Expose the coupled
method as experimental. Fit, algebraic, reciprocity and power
checks cannot bound a weak look. Keep the in-memory conductor
and transfer size limits. Next compare the large PEC run and
measure whether compaction survives a complete factor and solve.

## Second complete 10 GHz bare-metal cut

Commit b7d49d3 passed the Windows quick and long suites and both
library comparisons in run 53003949431. The older 6d6016d axial
solver completed all 360 looks in 3307.97 s on Linux EPYC 9V74
four threads with 7483.3 MiB peak RSS. Short checks, builds and
one-thread experiments shared the CPU. At the same 237204 currents
it agreed with the first cut within 0.000291 dB through the floor,
0.001628 dB weaker. Both report 0.549 of the incident field at
one point inside the nose, so this only measures solver agreement.
Assembly fell from 1560 to 804 s but factorization increased from
932 to 1329 s. See results/LARGE_PEC.md for the commands, profiles
and unrounded co- and cross-polar fields. The plan in ax10_plan.jsonl
uses the same command as ax10 with --plan. Next benchmark the
recompressed axial and loaded paths, try the tighter least-squares
case, and measure a shifted mesh at 10 GHz.

## Cancellation during the coupled conductor QR

Added blocked Householder panels and bounded updates of the trailing
matrix and thin Q. The large factor checks for cancellation during
both passes. OPENBLAS_NUM_THREADS=1 python -m unittest checks.test_blocked
passed five tests. Reproduce results/qr_trial.jsonl with one BLAS
thread and python -m checks.qr_trial --panel P for P in 0 96 160.
On Linux EPYC 9V74 while the loaded case ran, the unmodified LAPACK
entry took 5.88 s and 210.4 MiB between the outer checks. Panel
96 took 5.23 s, 243.0 MiB, with 0.471 s maximum between checks.
Panel 160 took 2.86 s and 233.3 MiB with 0.203 s maximum. The host
load varied. Every relative reconstruction and orthogonality probe
error was below 1.23e-15. Keep 96 to limit the largest individual
panel factorization for taller inputs. The maximum polling interval
depends on hardware and input dimensions. Next isolate BLAS worker
behavior on repeated small strip factorizations.

## Intermediate storage versus time

The four-thread 3 and 4 GHz metal tests and 3 GHz loaded run
at 28a89d9 reduced intermediate block storage by 22 to 29
percent. Final factors barely changed. The extra passes raised
times in these tests. See results/COMPACT.md with the measurements
and commands. Four-thread repeated physical-strip reconstruction
took a median 0.926 s with mixed NumPy and SciPy BLAS, 0.430 s
using SciPy products throughout. Both were within 3.46e-6
relative Frobenius error on Linux EPYC 9V74 with 746.2 MiB peak.
The 10 GHz 474408-current impedance setup in loaded10_plan.jsonl
now passes preflight with a warning about both storage limits.
Repeat with python -m checks.coated_suite loaded spectrum --ghz 10
--plan --options '{"quality":"survey","scratch_dir":"scratch","scratch_gb":29.3,"leaf_size":2048}'.
Next test the common BLAS backend in the solver and run the
preconditioned multipole comparison.

## Keep compressed products in the SciPy library

The hierarchy now uses a stride-checked SciPy BLAS product for
orthogonal projections and Woodbury factors. Never infer a leading
dimension from the shape of a cropped array. Copy reversed, strided
and broadcast inputs as needed. Bound both axes of large products
to retain cancellation points. OPENBLAS_NUM_THREADS=1 python -m
unittest checks.test_blocked checks.test_axial checks.test_hierarchy
checks.test_factor_store checks.test_symmetric checks.test_chief
passed 31 tests, then checks.test_blocked.Blocked.test_product
passed with compulsory two-axis tiles. The first 3 GHz run in
shared_pec.jsonl completed on EPYC 9V74 Linux four threads while
the test suite also ran. Factor phase fell from 12.23 to 5.37 s,
50.09 s total, 872.5 MiB, within 0.00074 dB of the earlier axial
run including weak directions. Repeat the compact commands in
results/COMPACT.md replacing the compact tags by shared. Check
the 4 GHz and loaded profiles before drawing a speed conclusion.

## Retain whole arrays under a hard file cap

RAM retention is limited by every phase and the difference
between forecast and available disk. Skip early merges when
the parts already span both types of storage. Test the complete
resident and disk ledgers at the end of each sector sequence.
OPENBLAS_NUM_THREADS=1 python -m unittest checks.test_hierarchy
checks.test_disk checks.test_axial checks.test_symmetric
checks.test_factor_store passed 30 tests. See results/SHARED.md,
generated by python -m checks.shared_report, for exact commands.
On Linux EPYC 9V74, the single-thread 1.5 GHz impedance check
completed under a 42 MB disk limit with 12.105 MB in RAM for
blocks, 243.0 MiB peak for the process, 24.42 s, 0.00213 dB
worst difference including weak looks from dense. The four-thread
shared-library runs also reduced wall time on both remaining
models. Next complete the single-level multipole benchmark and
retry the rejected 4 GHz CHIEF case.

## Check sensitivity to the CHIEF equations

Windows run 53005722693 passed both suites and rebuilt both
libraries at 592cfeb. The 3 GHz tightened trial passed at
1e-7. At 4 GHz the subsidiary residual first failed at 0.000202
and passed when the rank tolerance was reduced to 1e-8. At
4 GHz the held field fell from 4.525 to 0.09774, but two samples
above the floor and 38 below it still missed by over 3 dB.
See results/CHIEF.md for reproduction commands, measurement costs,
every miss and the failed attempts. The solver now flags large
pre-fit interior contamination and records per-look sensitivity,
including cross-polar returns and weak directions. All six
checks.test_chief tests passed on one BLAS thread. Next finish
the multipole and loaded sweeps.

## Symmetric join high-water mark

Form one projected inverse product at a time and release the
first original basis before solving for the second. The ledger
now charges the larger child instead of their sum for the extra
long array. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m
checks.join_trial before and after reproduce the two array
lifetimes in results/join_before.jsonl and join_after.jsonl.
The first measurement used the previous constructor at 5e9a76c.
On Linux EPYC 9V74, one thread while the loaded layer ran, the
16385-current, rank-512 join and eight-column solve took 0.784 s,
192.66 MiB and 0.893 s, 160.76 MiB, both at 1.554e-7 maximum
relative solution error. This reduces memory. No speed gain
is inferred. The 16 tests in checks.test_factor_store,
checks.test_symmetric and checks.test_hierarchy passed. Next
take the impedance sweep to 10 GHz.

## Diagonal multipole iteration

Windows job group 53007632739 passed at 6dd2787. For the new
comparison run python -m checks.fmm_suite then python -m
checks.fmm_report. See results/FMM.md for processor, threads,
peak RSS, wall and CPU times and every row including failures.
Separated conductors passed the independent spherical series
test. The connected body failed with block Jacobi. Including
all direct neighbors in a pivoted block factor made every
connected iteration converge, but the 64-look runs lost to
dense LU. Retain these as test implementations. All three
checks.test_planes tests passed. A 10 GHz impedance sweep is
running with a hard file cap. Next compare nested butterfly
factors on a physical symmetry block.

## Complete butterfly chain

python -m checks.butterfly_report --measure reproduces the six
connected trials and seven strip trials. Results include the
cost of every transfer, using exact SVDs to avoid inference
from one partition. See results/BUTTERFLY.md and METHOD.md.
On the connected symmetry sector there was almost no storage
gain over ordinary SVD. On electrically long separated strips,
the nested method reduced both storage and application time.
Two checks.test_butterfly tests passed on one thread, including
verification of the summed discarded norm. Next measure real
layer shape fidelity and publish the smaller loaded checks.

## Finned impedance and explicit coating controls

python -m checks.coating_report --collect preserved the 1.5 GHz
raw complex fields for five runs in results/coating.csv. See
results/COATING.md for all commands and timings. Impedance
standard had no differences over 3 dB down to the floor,
but four in weaker samples. The actual material layer finished
with a long-miter warning and no independent reference. The
initial 4 GHz plan refused a folded offset at the fin root.
The 10 GHz physical layer exceeds the surface limit. Next
try changing the shared diagonal on smooth pairs, leaving the
miter and all vertex positions unchanged. Continue the 10 GHz
impedance sweep as a separate resource test.

## Paired coating mesh at a receding junction

Reproduced the 4 GHz failure. The root miter travels along
the smooth cylinder and a nearby vertex cuts across a diagonal
after remeshing. Exchange an admissible common diagonal on
the substrate and all interfaces. This leaves the vertices
fixed but changes the local facets. Check signed projected
area over the entire offset, including the input CAD stack.
Now the outer edges exceeded the panel-length limit. Bisect
long edges on all skins with the same affine map, preserving
every surface. See results/MITER.md for the original failure,
isolated repeat without subdivision, successful plan and all
measurements. Full plan with eight sectors and 363636 currents,
no solve yet. Keep the miter warning. With one BLAS thread,
python -m unittest checks.test_miter checks.test_stacks
checks.test_regions checks.test_boundary checks.test_joint_symmetry
passed 21 tests. Next optimize projection and cost estimation
while monitoring the ongoing large impedance job.

## Fine independent body-of-revolution series

Windows workflow 53010039170 passed at 6ee9a12. All nine
fine profiles in results/MERIDIANS.md finished below 1 dB
through the floor. The only larger deviations were weak VV
on the fin. Peak difference there fell from 3.5700 dB to
2.3145 dB. The report gives all timings, process peaks and
errors. Run python -m checks.meridian_report
results/ghost_standard.jsonl results/ghost_fine.jsonl.
The run overlapped the large impedance task. The cyclic paths
did not use the new signed symmetry projection. Next verify
the projection kernels on all available vector widths.

## Post-mesh cost model

Replace the cubic dense estimate scaled by one discount with
separate integration, factor and application costs. Replay
the old and new estimates using python -m checks.forecast_report.
The sixteen Linux calibration points, their controls and
residuals are in results/FORECAST.md. Median absolute relative
error fell from 69.1% to 14.1%. This is retrospective. No rank,
memory or acceptance criteria changed. With one BLAS thread
python -m unittest checks.test_forecast checks.test_api
checks.test_disk checks.test_cuts checks.test_cyclic
checks.test_symmetric passed 29 tests. Next check the source
projection kernels and the next large merge.

## Projecting signed orbit sums

The original axial 10 GHz profile spent 325.6 s in reduction
on the EPYC 9V74 four-core run, 7483 MiB, maximum 0.00029 dB
change through the floor from the other factorization. Probe
six lifts of physical 4 GHz rows. The faster grouped gather
regressed in natural source order. Keep the sign packed but
use sequential source reads for that path. See results/PROJECTIONS.md
for all four comparisons and commands. Final single-thread
CPU medians fell from 0.1446 to 0.1067 s natural (308.8 MiB)
and 0.1104 to 0.0553 s axial (436.9 MiB). Every complex entry
agreed exactly with sparse multiplication. Rebuilt both libraries
twice with Zig 0.13.0 and verified byte identity. One-thread
python -m unittest checks.test_projection checks.test_wide
checks.test_axial passed eleven tests. Next attack the expensive
large strip merges in isolation. The first 10 GHz impedance
merge was much slower than the individual assembly strips.

## Precision for intermediate blocks

Windows workflow 53011308201 passed on 7623ad4. The large impedance
case is still assembling. Compare packed representations on a real
factorization problem while testing merge algorithms independently.
See results/PACKING.md and python -m checks.packing_report.
Use 24-bit components and a shared float maximum for each 32.
At 2 GHz the matrix error was 1.53e−7 relative and the largest
sector reaction change through the floor was 1.08e−5 dB. There is
no field guarantee. Add the checked native encoder and an array type
that can span work-file holes. A failed write releases its allocation.
Rebuilt and verified both libraries with Zig 0.13.0. With one thread
python -m unittest checks.test_pack checks.test_disk checks.test_factor_store
passed 16 tests. No production path uses this storage yet.
Next finish the stack study, then enable packing as an explicit
option for single-precision intermediate blocks.

## Interpolating a stack of right factors

Integrate actual impedance strips on the 4 and 6 GHz meshes, then
test the same stored arrays under different sketches, block sizes and
projection strategies. Run python -m checks.stack_report for the
timing, memory, error, rank and reproduction table in results/STACKS.md.
A single signed hash failed near the cut by a large margin. Use
endpoint protection, double pivot selection, normalization and a
check of the entire stack. Accepted in three cases, with lifted
errors below 1.15e−6. On the fourth, a wider sample did succeed but
cost nearly the original CPU time. Keep a small bounded attempt with
the original range finder on failure. On Linux with one BLAS thread
python -m unittest checks.test_interpolation checks.test_hierarchy
checks.test_symmetric checks.test_factor_store passed 20 tests.
The 10 GHz run passed the second big merge with the original code.
Next check optional packed storage on whole sweeps.

## Packed storage on a full sweep

Add opt-in pack_scratch for single-precision off-diagonal matrix
pieces only. Charge conversion buffers separately and keep the
original disk forecast. Test the hard cap and both assembly paths.
The first small box test reduced to diagonal leaves only. Disable
symmetry reduction in the test so that it exercises the encoder.
With one BLAS thread python -m unittest checks.test_pack_solver
checks.test_pack checks.test_factor_store checks.test_disk
checks.test_axial checks.test_symmetric checks.test_interpolation
passed 32 tests. For the 1.5 GHz survey rocket see results/PACKING.md
and python -m checks.packing_report. The original dense comparison
used automatic precision. Repeat explicitly in double and rescore
the saved arrays. The worst difference above the floor stayed at
0.0000964 dB with packing, weaker maximum 0.001515 dB. Under the
same 42 MB cap the strips remaining in RAM fell from 32.125 to
26.678 MB. Concurrent timings cannot show a speed gain. Next
measure lossless triangular disk storage on reciprocal diagonals
and vary edge refinement on the small training sweep.

## Triangular diagonal work files

When a reciprocal leaf is stored on disk verify its exact transpose
symmetry and omit one redundant triangle without rounding. Restore
the full leaf for pivoted LU. On Linux the previous seven modules
plus checks.test_triangle passed 34 tests on one thread. Reproduce
via results/PACKING.md. The full and triangular layouts gave
identical fields without quantization. Combining triangular storage
and packing reduced the unspilled strips to 7.565 MB under a 42 MB
cap, with no change over 0.00124 dB including weak points versus
dense double. The full-leaf control reproduces the earlier packed
sweep exactly. Next run dense sampling around an interior pole
for the metal and material equations while the large job continues.

## Frequency checks for materials and hard impedance

Windows passed at 60d8c05 and f8d8fce in runs 53014303510 and
53014869040. Sweep the discrete metal pole and an impedance minimum.
See python -m checks.probe_report and results/PROBES.md for all
five models, timing, process peaks, errors and commands. The electrical
equation left a 19.91 interior field while the combined form left
0.01444. On the standard hard film by the minimum, 0.608 dB of
magnitude error coexisted with 12.27% relative complex error.
Keep the skin warning. In parallel, the loaded 10 GHz case reached
30 of 64 strips. Next finish the separate Fourier ring check and
the independent mixed sheet and impedance junction comparison.

## Moving the accuracy control

See results/EDGES.md for all fifteen mesh and integration variants,
runtime, peak memory and error with full rerun commands. Regenerate
the scored tables with python -m checks.edge_report. Moving to a
34,560-current control at 1.5 GHz brought two misses into the
scored band at 246 and 294 degrees. Standard fell to 93.30% within
1 dB, worst 4.221 dB. The best of the trials targeted the thin
rims at 0.42 times 0.16 wavelengths. It reached 99.44% within
1 dB and 1.321 dB worst. Do not change the public default based
on one frequency. Compare at 3 and 4 GHz next. The impedance
10 GHz test passed an hour while still assembling strips.
The Fourier controls finished and are being scored separately.

## Coexisting free sheets and opaque skins

Allow bonded open branches on closed impedance bodies. Build
magnetic links directly on the skin. Stop them at a zero-ohm
branch, carry them across a finite resistance and add the sheet
law only on free panels. Check the orientation on the closed
subset, and reject current-free isolated panels or patches. The
first eight modules passed 30 tests on one Linux thread
(checks.test_mixed_surface, test_ring_trace, test_boundary,
test_chief, test_modal_regions, test_joint_symmetry, test_screens
and test_regions). The new isolated-panel test plus test_screens
and test_material_kernel then passed six tests.

Reproduce comparisons with results/RINGS.md and results/FLANGE.md.
The separate Fourier meridian implementation matched three series
on spheres with worst 0.017872 dB at 64 chords. The 3-D solver's
worst change against the tight ring reference on four flanges was
1.0224 dB at standard, 0.72484 dB at fine. The largest order-nine
double assembly discrepancy including weak samples was 0.00044817
dB on skew junctions. GHOST rejected the branched generator so
retain the resolved-thickness limit separately. Next add graded
and reciprocal tensor surface laws in the original coordinates.

## Graded and reciprocal surface tensors

Windows passed both suites and the rebuild at 7c85782, run
53018352688. Use one world-coordinate evaluator for scalar fields,
diagonal and symmetric tensors, gradients, regular grids and Python
functions. Project onto the panel tangent basis before testing each
law. Keep the two rotations on the correct side of an anisotropic
admittance. Guard passivity, conditioning and the PEC border. Disable
alignment and symmetry in this step. A different wavenumber estimate
on a constant isotropic tensor initially made the material film
comparison use a different mesh. Use the scalar attenuation check
when the tangential response is isotropic.

The Linux command python -m unittest checks.test_trace_law
checks.test_volume checks.test_screens passed 14 tests with one
BLAS thread. The constant limits now match, including a film on
a dielectric. The fitted surface can overshoot a grid clipped
to the original bounding box. Leave a margin on the material grid.
Next measure genuinely anisotropic examples against the separate
ring calculation. Recover symmetry only if the integrated material
operator respects the same action as the geometry.

## Symmetry verified on the assembled material matrix

At d4f206d both Windows suites and the rebuild passed in run
53019476016. Check the complete sparse material load under every
signed generator. Replan without cyclic meshing after an automatic
failure. Keep the original Cartesian coordinates. Tests compare
projected and full solutions on the same mesh, break a symmetry
using Cartesian tensor axes on a round sheet and include a weak
asymmetry near a large local load. With one BLAS thread python -m
unittest checks.test_trace_law checks.test_screens
checks.test_joint_symmetry checks.test_cyclic checks.test_mixed_surface
checks.test_ring_trace passed 25 tests on Linux.

Extended checks/ring_trace.py with a separate principal-direction
integration. Reproduce the controls in directional_ring.jsonl
using python -m checks.directional NAME --level LEVEL for disk,
drum and bonded, in the order medium, fine, tight per model.
Next score the three-dimensional and cyclic runs against tight
and examine the coarse VV minimum on the bonded model. The 10 GHz
loaded sweep finished assembly and started factoring.

## Directional comparison and circular ring option

At 90e174b Windows passed both suites and byte-for-byte verification
in run 53020141415. See results/DIRECTIONAL.md for times, peak
memory, per-case comparisons and exact rerun commands. Rebuild the
report and the complete 1 dB miss list with python -m
checks.directional_report fine smooth. The coarse 32-sided bonded
example missed VV at 27.5 degrees by 12.266 dB. The standard
automatic solve on that polygon still missed by 3.3631 dB.

Report the radial difference from a circle through the supplied
vertices. Preserve the polygon by default. With smooth_rings true
allow a new angular sampling of the ideal circle, preserving
original vertices and meridian. This reduced the worst error on
the same input to 1.578 dB. A separate 128-sided fine solve stayed
within 0.97228 dB through the floor. The effect is geometry dependent.
On Linux, with a single BLAS thread, python -m unittest
checks.test_cyclic checks.test_trace_law checks.test_frequency
checks.test_modal_regions passed 20 tests. The 10 GHz impedance
run finished its first factor and started solving directions.
Next expose the local thin-rim refinement and measure the savings
available by splitting long interaction intervals.

## Local fin refinement

Expose fin_refine for noncyclic skins. Use inward-facing pairs,
then grade toward the selected rim lines with the rule from the
edge study. For the larger frequencies increase the search radius
to 1.4 targets to include the thicker fins as well. Preserve
outward gap protection and explicit spacing. Free sheets lack an
interior thickness and continue to use the usual edge grading.
The one-thread Linux command python -m unittest checks.test_proximity
checks.test_stacks checks.test_boundary passed 16 tests, including
simultaneous measurement of 2 mm solid thickness and 1 mm clearance.
Keep this opt-in while comparing controls at the higher frequencies.
Next exercise the full compression and error check after splitting
near and far portions of the same block.

## Profiling hierarchical factors

Windows run 53021762907 passed both suites and rebuilt the libraries
on 09765da. Add a wall-time breakdown for every hierarchical factor,
including dense fallbacks. Announce sector changes and report progress
within long trees. Verify time accounting on symmetric and general
matrices and clean up the active profile on interruption. With one
BLAS thread the Linux command python -m unittest checks.test_factor_store
checks.test_axial checks.test_hierarchy checks.test_disk checks.test_symmetric
checks.test_pack_solver passed 33 tests. Rerunning checks.test_factor_store
with the new interruption test passed all three cases.

The ongoing 10 GHz impedance job finished its second symmetry block
without this instrumentation. Do not infer a stage breakdown from
that log. Next measure the factor stages on a smaller job and
compare interpolation of partial siblings against full integration.

## Partially separated intervals

Windows run 53022595893 passed on 609b622. See results/SPLIT.md for
the control commands, CPU and wall times, peak RSS and all measured
errors, including a split forced on a small full solve. The exploratory
10 GHz pilots favored splitting, especially at the center cut. In the
complete block trials the worst relative block difference after
compression was 4.22e-6. Different witness sets in an initial trial
prevented comparison of the projected residuals. Use identical sets.
The 1.5 GHz sweep with a forced low threshold changed VV and HH by at
most 0.000051 dB including weak points. Use conservative geometry,
width and memory gates in the solver. One thread, Linux, python -m
unittest checks.test_axial passed all seven cases including a split
on each side and both declination paths. Next check the interruption
intervals and embedded conducting sheets.

## Work in progress after split assembly

Windows run 53023798758 passed ac2120b. On Linux the range panel
and signed Woodbury product tests passed, including stopping after a
partial projection. A second panel size is under test. The largest
10 GHz impedance run completed three sectors, with the original
assembly code. The 4 GHz rim job is in the factor stage. Both use
earlier libraries. Keep separate results files.

Extended the homogeneous region solver to conducting sheets in one
host. Verify the material around each sheet patch before forming any
unknowns. For the hard inductive embedded sheet, the reduced-resolution
pilot missed the spherical control. Corrected the local wave estimate
to use the host impedance and retained the pilot for comparison.
Full default and fine measurements are in progress. Test commands
are in checks/embedded.py. The next investigations are wide vector
integration for absorbing media and transfer of free sheet currents
to the coupled volume problem.

## Cancellation during projection

Reproduced the original off-diagonal iteration on three physical
strip matrices. See results/CANCEL.md and checks/stopwatch_report.py.
Use the 640 M limit in the range projection. It used less CPU time
than the smaller panel limit while still shortening long intervals
between checks. Keep the existing limit for general products and
apply it also to the Woodbury product and both axes of rectangular
substitution updates. The one-thread Linux command at the end of
the report passed all 24 tests. Next finish validating lossy
integration and the sheet-in-medium solution.

## Free sheets and films in homogeneous regions

Windows run 53025391129 passed 42daf04. Linux passed 24 tests
with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest
checks.test_embedded checks.test_screens checks.test_regions
checks.test_trace_law checks.test_joint_symmetry. Keep the jump
current of each sheet between equal media. Require a closed host
and check the assigned medium on every connected piece after
imprinting. At a PEC fin contact, stop the magnetic trace.
See results/EMBEDDED.md for both frequencies, six sheet laws,
rejected mesh sizes and the commands. A small interior field
missed a 4.117 dB error. Use the host wave estimate and raise
the standard minimum for reactive cases. All 2,592 co-polar
samples then fell within 0.7523 dB on this tuning set. An explicit
override still wins and verification goes finer. Next review the
coupling of separate sheet currents to the volume integral and
the vectorized lossy kernel. The 10 GHz impedance factorization
is in the final symmetry sector.

## Vector propagation through absorbing material

Windows run 53026486149 passed 06c8d92. Added four- and eight-source
paths with passive exponential decay and complex curl and potential
coefficients. Keep x64 baseline dispatch through CPUID and OS register
checks. Zig 0.13.0 python native/build.py reproduced both binaries.
Linux passed the seven tests listed in results/DAMPED.md. See that
report for the rows, CPU, memory, errors and commands. On the larger
strip the CPU time ratios against the paired version were 1.211 for
the coating and 1.691 for the absorber. Both runs were at reduced
priority alongside the 10 GHz impedance calculation. Recheck without
other jobs after that calculation finishes. Next validate the coupling
guards. A hard embedded sheet missed by 19.78 dB even at twelve cells.

## Conducting sheets, films and impedance walls with volume currents

Windows run 53027160252 passed dcc2b7b. Extended the reciprocal
coupling so the electric field and its magnetic dual handle J and M.
Use separate sampling rules for current jumps and one-sided films.
Treat disjoint closed zero-ohm sheets as shields. The previous
lossless outer film stalled in GMRES. The reduced problem agreed
with the radial solution within 0.034 dB. An embedded reactive
sheet missed by 30.96 dB and a high-index absorber by 11.30 dB.
The latter still missed one direction by 3.026 dB after refinement.
Reject these classes. A local planar subcell correction was unstable
and could give a good magnitude with a major phase error. Retain
only the test. See results/CELLS.md for all commands, processor,
timings, peak memory, resolutions and failed controls. Linux passed
all 17 tests at the end of the report. Next check the homogeneous
surface formulation for a loaded metal core in one or more media.
The 10 GHz loaded job is still in its last sector.

## Fin option against the common controls

Rechecked all saved VV and HH fields. See results/FINS.md for
commands, processor, peak memory, mesh size, and every miss in
results/fin_misses.csv. The 3 GHz exploratory rim rule kept every
difference within 2.458 dB, including weak points. At 4 GHz the
public option gave 100% through the floor within 0.776 dB. It also
missed four weak points by just over 3 dB without an interior
warning. This is a training case. Leave the option explicit until
there is evidence on other geometry. The one-thread axial runs
competed with the 10 GHz impedance calculation. Re-time the public
option with four threads in isolation once it finishes.

## Impedance wall under a homogeneous dielectric

Keep a common normalized J and M on a loaded opaque wall.
Continue the magnetic trace through a wall to wall impedance
change and terminate it at a perfect wall. The loading integrals
use the same law as the exterior equation. Linux passed the 29
tests listed in results/WALL.md, including a material seam
terminating at the wall and an optional vertical film. The six
standard radial checks gave 648 co-polar samples, all within
0.2638 dB. The worst relative complex field change was 0.06969.
Fine reduced it to 0.03934 on the inductive example. Commands,
processor details, memory and errors are in that report. Next
investigate higher order vectorization while the large impedance
case is still running, then verify throughput in isolation.

## In progress after wall checks

Under test are the six-point vector routines in native/batch.h,
native/widths.h and native/fields.c. Rebuilt with Zig 0.13.0 and
verified both packaged binaries byte for byte. Have not yet switched
the default for fine. The small Linux comparisons against scalar
passed. The portable CPU runs in results/PORTABLE.md used this build.
QEMU user mode is available under scratch/x64/usr/bin only on the
test host. It is separate from the product. The release metadata for
Debian trixie and package hashes were checked before use. See the
four commands in the report. Larger profiles are running.
The 10 GHz impedance sweep remains active on the old build with four
threads. Do not mix its results file with a new run. The magnetic
plate plans are in results/mag_plan.jsonl. Measure the three controls
once that job releases memory and disk.

## Higher order dispatch and old processors

The two concurrent strip benchmarks are recorded in results/SIX.md.
At 3 GHz widest versus paired gave median CPU ratios of 1.720 to
2.777 in the individual tests. Peak relative Frobenius difference
from the scalar control was below 4.69e−15. The smaller tests were
mixed, with varying solver load. Enable the widest available path for
the six-point far rule. All 11 tests in the report passed on Linux.
The emulation results and exact commands are in results/PORTABLE.md.
Re-time the strips without the competing job. The wall time of the
10 GHz impedance case has already missed the time target. Its launch
commit was 6dd2787 and it is still in the last symmetry sector.

## Distant-first recompression

Windows run 53029981246 passed quick, long and binary reproduction
on 32a71a4. CPU time for the near quarter of the 6 GHz assembly
rocket fell from 13.26 to 4.26 seconds by reusing column bands and a
final SVD. The lifted error was 1.323e−6. Rank increased from 846
to 937, and rank growth was worse on the smaller 4 GHz problem.
Keep it experimental pending a downstream merge measurement.
See results/BANDS.md and python -m checks.band_report. Next test a
block LDL transpose factor on the reciprocal diagonal. The initial
experiment reads a saved 3 GHz sector leaf. The large impedance job
is still factoring its final block. Check results/loaded10.jsonl on
exit and generate checks.large_skin --collect on success.

## Packed reciprocal factors

Profiled an actual impedance diagonal with 3,154 rows and a
3,626-row dielectric layer diagonal. See results/LEAVES.md for all
timings, CPU, memory, failures and commands. Use 256-wide panels
with partial pivoting inside D. Retain the input until two known
solutions pass. The initial impedance factor needed 42.98 MB against
79.59 MB for ordinary LU. On the physical layer a 5.16e−6 residual
triggered the fallback. Mixing precision inside the pivot block and
sorting diagonals locally reduced the worst independent residual
to 2.33e−6 with 56.31 MB of factor storage. Keep the full-LU safety
path. Linux passed the 49 tests listed in the report. The 10 GHz
case is solving its last few batches on the older implementation.
Next re-time the new factors in isolation on four threads and
repeat the quadrature comparisons. Report all loaded 10 GHz fields.

## Complete 10 GHz impedance sweep

The 6dd2787 run completed all 360 looks, 181 independent directions
and four polarizations. See results/LARGE_SKIN.md and regenerate
with python -m checks.large_skin. The 474,408-current impedance
surface took 10,578.09 s on the shared four-core EPYC quota,
11,624.7 MiB peak RSS and 23.94 GB temporary space. All temporary
blocks were released. Residual 2.602e−6, maximum interior field
0.11541. No external truth. Factorization alone took 4,701.38 s,
range compression and early merging took over 2,800 s together,
and paging contributed to 307.20 GB of temporary reads. The raw
complex samples are preserved in results/large_skin.csv. This was
a surface model. A real 2 mm layer poses a different problem.

The processor is free for isolated benchmarks. Proceed with
reciprocal leaves, fine and damped kernels, timed four-thread
fin runs, Austin magnetic plates and a physical layer control.
Plan a second PEC mesh for the 10 GHz cut before committing to
its long run. New runtime improvements must address the expense
of compressing and joining adjacent high-rank sibling blocks.

## Isolated four-thread diagonal measurements

Update results/LEAVES.md with two complete 1.5 GHz loaded sweeps
and the four-thread leaf comparisons. The 100 inch impedance model
ran in 8.394 s with ordinary LU and 7.213 s with two packed leaves.
Worst VV or HH discrepancy from dense through the floor was 9.72e−5 dB
for packed and 0.001844 dB below. Total factor bytes fell from
104.53 MB to 85.78 MB. Four threads changed roundoff sufficiently
for natural order on the layer to pass the two-column check although
a different right-hand side reached 5.8e−6. Keep local mixed ordering
there. See python -m checks.leaf_report for every command and metric.
Continue with the isolated kernel runs, then the fin timings.

## Comparator revision check

The named comparison branch advanced to 58baf5e7c132a64f4479396f77fff135e373bfc4.
Fetched its tree only and compared full_wave.py and both native
libraries to 9f3ea0a0147df0587cea2e44eb8eae80a0510d09. All three
objects are identical. METHOD.md records the Git commands.
Windows 53032258921 passed both suites and the binary rebuild for
adbd234. Next run python -m checks.matched in isolation for both
solvers, then checks.matched_report --collect. It uses the stronger
1.5 GHz control from the edge experiment.

## Isolated processor widths

Repeat with no competing solver after the large job released its
files. The 3 GHz standard-order strips from checks.damped_report
gave median CPU ratios 1.135, 1.284 and 1.224 for eight lanes
against the paired routine in air, the coating and the absorber.
In checks.six_report all isolated eight-lane runs beat the paired
path. Four lanes still won on three smaller comparisons. See
results/SIX.md and results/DAMPED.md. The matched timings on
adbd234 are now running with four threads and no competing solver.

## Case selection and round-body audit

Use SUPPORT.md for the coverage, refusal reasons and exceptions by
shape and material. Run python -m checks.family_report to regenerate
results/FAMILY.md and check the two saved lists of discrepancies.
These are archived measurements, with run revisions in the report.
The six weak FULL_WAVE misses over 3 dB comprise two can and four
spindle samples. Disk took 36.19 s against 25.55 s externally, with
lower error. Hardware, memory and all thresholds are in the report.

Keep the isolated finned-body runs separate from the remaining
experiments. The rim cases will compare the noncyclic mesh with
independent meridian fields. Then measure column bands through the
next merge and join. Do not infer the total cost from the first block.

## Isolated comparison progress and independent checks in preparation

The standard, axial and refined runs in the new isolated series use
the production code at adbd234. No other solver is running while
checks.matched times the comparators. At 3 GHz the separate dense
solver took 265.92 s and 5,162 MiB, with 6 above-floor changes
over 3 dB against the finer control. Refined axial took 67.04 s
and 1,776 MiB with none. At 4 GHz the refined axial result took
116.26 s and 3,454 MiB. Its four weak misses reached 3.079 dB.
Use checks.matched_report --collect after the 4 GHz baseline closes
the log. Archive all channels including both FULL_WAVE cross terms.

While the external process runs, prepare the optional power check
and controls for spatial tensors. Polarization power should include
the Hermitian cross term. Compare the two-current observer to a
separate full bistatic grid. Interior coordinate maps of a sphere
give fully anisotropic materials with the original exterior field.
Test both extensions before relying on them. The initial commands
are python -m unittest checks.test_power checks.test_tensor_reference
and python -m checks.tensor_cases radial linear --methods 10 16 standard.
Subsequent work includes rim controls, a solver timing crossover,
the merged stack test, Austin magnetic plates and larger sweeps.

The review index is generated by python -m checks.catalog. Its
--check mode verified the file links and raw result file syntax.
Regenerate it when adding a report. It deliberately does not call
a successful syntax check a physics test.

## Complete isolated finned-body comparison

See results/MATCHED.md and python -m checks.matched_report. Saved
all complex channels before scoring from CSV, including the single
external cross channel. Time ratios require at least the external
accuracy on five magnitude statistics and normalized complex error.
The external run at 4 GHz measured 761.04 s and 10,476.9 MiB with
4 errors over 3 dB through the floor, 43 weaker. Axial with refined
rims used 116.26 s and 3,454.3 MiB, 0 and 4 misses. The external
times previously reported for other hardware were not reproduced.
Each timing includes the individual error calculation. Repeat
without the external dependency by rescoring from the archived CSV.

The first nine power and tensor-reference tests passed. Rims,
power comparisons and variable tensor controls are now running.
The independent angular checks can overlap because their purpose
is error measurement. Keep crossover timings isolated.

## Selection before the last three rim comparisons

Use thin_rims without retuning for ordinary PEC skins in standard
quality, except for the specialized ring mesher and explicit size
overrides. Carry the feature choice through a finer verification.
The four exploratory cases are fin, duct, washer and Austin IIB.
The maximum error through the floor decreased in each comparison,
and more importantly the 1.5 GHz example rocket lost its large
misses. Keep explicit false available to reproduce old meshes.
Freeze the choice before evaluating spool, skirt and channel.

For the variable media test also keep the production grids and
the two coordinate transformations fixed. Exercise new electrical
sizes 2.03, 1.71 and 0.98 in checks.tensor_cases after the ka=1.32
trials. Both experiments share the host, so use isolated crossover
runs later for decisions about speed.

## Power check

Added --power-check lossless or passive for the first illumination
with both polarizations. Include the extra work and storage in the
plan. Diagonal-only tests would miss a polarization with apparent
gain in checks.test_power. Reconstructed full matrices from another
public bistatic solve agree within 1.47e-15 of the scale in 21 cases.
Worst lossless violation 0.004871 came from the tensor volume grid.
See results/POWER.md for commands, machine, settings and every case.
Linux checks.test_power and checks.test_api passed, including the
CLI save and readback. Next evaluate the frozen meshes, then measure
the axial speed crossover.

## Known answers for variable tensors

See results/TENSORS.md, generated by checks.tensor_report. Both
Cartesian bulk tensors vary in direction and strength. Compare the
exterior field to a separate radial ODE and coordinate transform.
In the standard runs all 3,170 initial and 1,290 additional nonzero
samples through the floor were within 1 dB. The additional weak
samples reached 1.639 dB, or 0.737 dB on fine. Mapped air leaked up
to 2.83e-5 m on standard. Keep the volume path experimental. A coarse
run gave 6.913 dB and weak 14.94 dB. The volume warning and inverse
grid convergence matter. The tensor test module passed on Linux.

Now testing the automatic PEC rim selection and measuring dense vs
axial cost in separate processes, with no other solvers running.

## Independent rim validation and automatic selection

See results/RIMS.md and the rule above. Against independent GHOST
controls, the worst discrepancy through the floor improved on the
held-out spool and skirt. It increased from 0.454 to 0.510 dB on
the channel. On the initial fin the ring mesh missed two weak looks
by more than 3 dB. Keep the rotational mesh path separate. With
explicit false the old general mesh remains available.

Use the first grid's inward search radius again on verify, even
when the thickness falls between the two search limits. All 13
Linux tests in checks.test_proximity and checks.test_api passed.
Windows is running through the dedicated workflow. Keep the solver
comparisons isolated. Next choose among axial, dense and ordinary
hierarchical factors using the crossover data.

## Frozen dense / axial decision for the mirrored wedge

The refined rocket at 2 GHz favored dense at an effective size of
4,344 and at 2.5 GHz favored axial at 6,323. The asymmetric wedge
favored axial at 4,734 and 7,263. Try automatic axial from 6,000
upward when the long axis is at least four times the next span,
left fixed by every symmetry, with at least four available strips.
Use for in-memory auto precision on PEC with a combined field
and rank tolerance no looser than the default. Retain explicit
settings and the existing memory fallback. Judge this rule on the
two-plane wedge before any further adjustment. A high-rank shape
or a different processor could reverse the result.

## Dense / axial crossover

See results/CROSSOVER.md for all 16 isolated runs. The frozen rule
chose the faster method at 6 of 8 operating points. The largest
miss was the 4.4 GHz mirrored wedge, 34.17 s dense vs 20.61 s axial.
At 6.4 GHz the choice of axial saved 58.67 s on that body and reduced
peak from 6,958 to 1,683 MiB. Largest weak change 0.005895 dB.
Leave the threshold fixed for these controls. Median absolute
post-mesh forecast error 44.9% means there is more to do. Preserve
the original solver choices in checks.matched. Windows passed both
1c46232 and 1d4ff5c. Linux forecast and rim tests passed. Next run
the actual parent merges of the spatial bands control. A new local
test of reloading both kinds of factor trees also passed.

## Time estimate before the next geometry

For in-memory standard monostatic PEC at aspect ratio four or
larger with automatic precision, fit the log of the measured
post-mesh time divided by the existing model to the log of
effective size over 6,000. Use just matched rocket and offset
plus the crossover rocket records. Keep the mirrored wedge
out of fitting. Fix the scale range from 0.45 to 1 and preserve
the base model for explicit fine or on-disk cases. Check on a
new single-mirror tapered hull (keel) before drawing conclusions.
The calibration changes neither the requested tolerance nor the
memory calculation. The column-band chain experiment is running.

## Ongoing factor tests

The first full transition from a near quarter through the whole
upper block at 6 GHz reached 14.27 wall seconds for svd3 near,
against 18.15 for current. Keep the physical diagonals in the next
experiment. See checks.tree_data and checks.tree_replay. Test the
signed projection, every restored block product and the unprojected
residual on stored strips. Also preserve original timings from
checks.band_chain. Further work includes the keel estimate,
additional impedance controls and Austin plates. The external
impedance preflight exceeds the harness limit at 3 and 4 GHz.

## Through a parent join

All 12 trials completed. See results/CHAIN.md for the 4 and 6 GHz
block sizes, process peaks and checks by direct multiplication in
double. At 6 GHz the near and parent SVD variant took 11.67 s
against 18.15 s. Peak rose from 2,025 to 2,612 MiB. Solutions with
scaled identity diagonals changed by less than 8e−8 relative to
known vectors. The full sector replay is underway. Require better
timings on physical factor trees before considering adoption.
Windows ran both suites successfully at 277c07e.

## Physical sector replay

Saved the 18,756-current sector of the 4 GHz loaded rocket from
direct assembly. Restoring and applying it to 12 probes was exact
relative to the saved in-memory tree. See results/TREES.md for
the full and projected residuals, 128 reaction comparisons per
case, memory, profile and commands. The SVD join did more work
on stored arrays than suggested by CHAIN alone. The quarter
with SVD enabled never attempted SVD at the original size gate.
Two computations with that same arithmetic took 14.44 and 24.17
s. Do not select on a single timing. The profile favors work on
the child solves. Try LU panel widths, product tilings, packing
and larger direct leaves while retaining all residual checks. A
new keel test is running first.

## New time and crossover checks

The single-mirror tapered keel has no data in either the time or
solver selection fits. Five frequencies with both algorithms
gave a median absolute post-mesh time error of 15.0%, previously
27.2%. Worst 37.0%, previously 120.6%. The size rule chose the
faster method at all five points. At 4.45 GHz the axial run took
92.02 s and 1,777 MiB, dense 102.84 s and 6,125 MiB. The axial
post-mesh forecast was 62.89 s vs 90.23 s actual. See
results/ESTIMATES.md. The processor and numerical ranks matter.
Linux forecast and frozen operator tests passed. Windows passed
9b59faa including the new reload test. Next keep a signed complex
difference per sample and look for large phase changes even when
the magnitude and global checks pass.

## Coherent refinement diagnostics

A sign reversal of a return at 1.2% of the peak can pass both the
1 dB and 5% of peak checks. Add a local complex threshold and save
the full signed difference, including for extrapolated volume jobs.
See results/COHERENCE.md. At 4 GHz even the axial metal rim run has
four extra main and six extra weak flags. Keep those distinct from a
magnitude miss. Implemented the archive and CSV review path. Fixed the
review CLI's forwarded argument parser after its first test. All 15
focused tests passed, including RcsGrid.load, phase wrapping, volume
extrapolation, axis order and Ctrl+C during CSV output. Tried the
README sheet example with --verify and inspected its exported fields.
The next factor timing pass is underway.

## Direct leaves and panel trials

See the next 16 full checks in results/TREES.md. Expanding the
two child blocks in full reduced the largest off-diagonal rank
from 1,283 to 503 but took 27.46 s and 1,707 MiB before the
independent check. Increasing eligibility for banded SVD trials
raised the rank to 1,516. Smaller packed leaves saved about
43 MB. Keep the latter for repeated trials with medium and wide
LU panels. Windows passed 9704fa9 and 20c1bf3. The 13 Linux
frequency and cut tests passed with the new mesh plan. Next
evaluate reshuffled frequency grids with separate and compound
angle checks. A shorter common edge must not alter the physical
frequency of a fit, check or fallback sample.

## Independent checks in angle and frequency

See results/SPECTRUM.md. Added band_mesh for closed PEC. When
frequency interpolation is requested, default to a common
discretization at the highest eligible band frequency. Reject
a changed mesh even at equal current count. Allow angular
sampling inside a fitted band only with a stricter tail and
held-out check. Linux tests cover a deliberately failed angular
test and successful simultaneous angle and frequency interpolation.
All 15 passed. At 1,080 looks on the displaced asymmetric object,
the public joint path took 6.31 s and 88.5 MiB against 27.91 s
and 126.7 MiB direct. Worst weak magnitude change 5.86e−7 dB.
Only the common-mesh rows measure the reduction itself.

Separate sizing on the same coarse band changed 59 samples
through the floor by more than 3 dB. Worst 12.10 dB. At the
coarse sphere resolution both frequency bands fell back to
direct frequencies because of a geometry warning. The next
tests use 6,705 currents as a control on the largest asymmetric
discrepancies and 936 on the spheres, with the analytic sphere
series evaluated at every actual frequency. The additional
comparisons are in progress.

## What the spectral checks missed

See results/BAND_DETAIL.md for 22 measurements on the two selected
co-polar cuts, plus the 936-current series comparison in SPECTRUM.md.
The narrow band through the sphere pole passed and used 19 of 48
frequencies. The wide band failed the independent order or frequency
test and ran directly. Both were within 0.19 dB of the exact series.

On the displaced asymmetric body the two survey meshes with the
minimum overridden to 110 each missed the first sample by over 8 dB
and the second by over 13 dB. The 64 inside points and one-direction
power check gave no warnings. Local complex changes under refinement
caught all 49 and 53 co-polar misses on the two independently sized
coarse grids. Magnitudes missed two and one respectively. Standard
was within 0.73 dB and the 10,962-current control within 0.31 dB
throughout both cuts relative to the 6,705-current fine solution.
These are numerical checks, with no exact field for the hull.

Warn when a custom bulk target exceeds the survey edge at the same
sizing frequency. Carry that warning to interpolated results. Keep
the separate mandatory direct fallback for numerical alerts. The
24 Linux API, frequency, cuts and power tests passed. Windows passed
4f7cb36. The next four-thread test repeats eight full sector
factorizations in three orders. Also challenge invalid job inputs.

## Mesh labels and job types

The Python tuple path used to truncate floating point block labels,
which could assign a different boundary law to a face. Require one
integer index per triangle, finite real coordinates and axes, and
distinct string names before any solver or air shortcut. Validate
switches even when a particular path does not use them. Check CSV
syntax errors and a 1,001 MHz lower endpoint requested as 1.001 GHz.
Only accept a rounded out-of-range value if the endpoint matches
exactly in the public unit. The next smaller value is still refused.
All seven tests in checks.test_input and checks.test_materials passed,
including preservation of existing output on job rejection. Full
regression tests and the sector trials remain in progress.

## Repeat the physical sector in three orders

See results/TREES.md for the 24 new rows, medians and individual
errors. Reproducing "current" now explicitly sets the historical
1,536 threshold. The 768 LDL trial had 14.77 s median against
16.59 s and saved 42.95 MB of factors. Its worst weak change was
0.001365 dB and its largest full residual 1.11e−6. Panel widths
256 and 768, forcing early dense expansion through 2,500 and
grouping quarters all failed to improve this median. Test the
smaller threshold on other full solves before adopting it.
Windows passed 5aa60d3 and 90275f8. The Austin magnetic plates
are running. A layout pilot at 3 GHz has fewer basis supports
crossing the boundaries of nonuniform strips. Dynamic memory
and matrix rank could still increase.

## Near-air cancellation study

See results/CONTRAST.md for 11 direct matrix pilots and 37
independent runs before any implementation change. A rotated cuboid
at s=1e−5 was up to 61.25 dB off its first-order limit. The
transmission equation tested against an identical air-filled basis
reduced that to 0.074 dB. Directly solving for the difference
currents gave essentially the same result. Interpolating incident
edge fluxes instead of solving the air system did worse, especially
near an electric / magnetic cancellation. At ka=2.17 the corrected
small sphere mesh still missed by 3.844 dB. Standard improved
10.84 to 0.90 dB against the exact field. The polygonal ring case
improved 4.51 to 0.31 dB. For the much smaller s=1e−8 the corrected
standard mesh reduced 61.58 to 0.022 dB. The independent 32-cell
volume run missed by 0.039 dB. Preserve the raw prototype. Next use
the same exterior block twice for the transparent matrix on exactly
the same mesh. Require double precision, retain power checks on
the difference current, test both transmission solvers and refuse
incompatible algorithms. Check on separate held-out shapes and laws.

## Automatic transparent reference

Implemented air_reference on pure transmission surfaces with the
existing 0.1 weak-contrast threshold. Two opposite traces permit
doubling the air block. For several distinct materials, reassemble
the regional Green functions with every incidence preserved.
Explicitly reject incompatible compression and mixed precision.
Disable cyclic sampling here and check general interpolation only
after subtraction. Compare extinction of the difference currents
against a separately evaluated forward field for dense and cyclic
cases. Warn on a change of method across a dispersive sweep.

The new public solves in results/CONTRAST.md reproduce the six
prototype checks. Held-out joined and separated cubes agree with
their first variations to 0.032 dB. Two new spheres stay within
0.43 dB of the exact series. The 26 Linux transparent, region,
cyclic, power and frequency tests passed. The largest Austin
magnetic plate is in progress. An additional step will compare
lower packed thresholds including the whole set of sectors.

## Three high-contrast Austin plates

Windows quick and long suites passed for 9dce71c. See results/AUSTIN.md
for the new magnetic cases on the four-core EPYC, costs and commands.
Bare absorber IID agreed with the published computation to 0.240 dB
through the floor and 0.625 dB below it. The discrepancy from measurement
at 12° VV is large for both computations. IIE and IIF have measurements
only for this size and band. Worst differences of 3.079 and 4.655 dB
remain failures. Both runs warned on contrast and coarse resolution.
Next repeat the covered metal plate at a shorter target, check the
PRIME aircraft as holdouts and measure the full effect of the sector
threshold and partition rule. Keep the mesh and current order fixed
when comparing factor choices.

## Full sweeps with different factor trees

See results/CUTS.md for the 15 complete runs, costs, diagnostics,
all fields and comparison commands. On the physical layer the prior
survey control at 5e5000a lacked the eight paired edge midpoints.
The new mesh moved VV at 36° and 144° by 3.866 dB and two weaker HH
samples by 4.743 dB. Changing the diagonal threshold on that same
mesh moved all samples by at most 0.000152 dB. Isolate the cap and
check at a finer spacing before drawing any physical conclusion.

A lower threshold usually saves some factor storage but failed to
repeat the sector timing benefit on the 3 GHz loaded case and the
layer. Integration also varied between runs. Keep 1,536 while trying
the boundary-crossing rule again on the 3 GHz loaded case. The
largest change from repartitioning the loaded 3 GHz mesh was under
0.0026 dB even below the floor. Check results against independent
meridians and aircraft next. The test cases in the evidence index
appear as their reports are added.

## Independent thin-wall comparison

See results/COMPETE.md and the reload check against all archived
amplitudes. Twelve targets include the six PEC meridians in RIMS and
six new impedance runs. The default solver stayed within 0.813 dB
on all co-polar samples through the floor. Two weaker fin samples
exceeded 3 dB. Graded general triangles passed on that fin, with a
weak maximum of 2.476 dB. External ran faster in most small cases
where both met the threshold. It missed the band target on the bare
fin, two reactive disks and the inductive washer. The external solver
is used only through the pinned comparison interface and its library.

Investigate weak cross-polar leakage on polygon mirror planes. The
triangular rotational mesh preserves the cyclic group and can break
reflection symmetry. The largest standard cross-polar amplitude in
this group was 6.07e−5 m on the inductive washer. Check sharing BLAS
workers and resolving redundant CAD rings. The physical layer repeat
and aircraft runs remain separate from these trials.

## Full-grid release regression

Linux results are in results/release_linux.jsonl. Run
`python -m checks.release pec` and `python -m checks.release loaded`
in fresh processes with the three thread variables in METHOD.md set
to four. Both 360-look archives round-trip through RcsGrid.load.
The standard PEC run matched the archived fields. The packed
impedance run changed weak samples by at most 0.0044 dB against
the uncompressed survey mesh. These are portability and storage
checks. Neither measures physical accuracy. Include both in
checks.long for Windows.

The first PRIME trial compared the raw INP axes with the published
azimuths. The diagram on page one places the nose toward positive x,
but both mesh families have a narrow nose at minimum x. Retain this
failed control and rotate by π around z for a new comparison.

## Material spectra near poles

See results/POLES.md. Evaluate all 4,097 size parameters per law
independently. Then use the same subset, validation and order rules
as the PEC frequency solver. The ordinary band span saved no work
on the resin or the magnetic sphere. Limiting fractional span to
four times the loss scale omitted 1,035 and 1,491 evaluations.
Worst dB changes were 0.0018 and 0.0002 respectively. For glass,
lossless, dense and the nearly reactive pole, that limit retained
every requested frequency. This is a sampling trial on exact data.
It cannot rule out a missed resonance between tests. Next check
material-aware windows on actual 3-D solves, accounting for shared
mesh sizing, parameter changes, table knots and weak loss. Direct
frequency sweeps remain the default.

## Complete strip replays and processor sensitivity

Repeated the 3 GHz impedance layout in a different order. The front
cost with a 768 diagonal threshold took 41.04 and 41.62 s against
44.26 and 53.19 s for even cuts at 1,536. See results/CUTS.md for
CPU, memory, sweep error, weaker directions and the one trial with
overlapping diagnostic work. Retain the current defaults across
materials. The benefit was specific to one impedance body.

Windows build dbf1c0a passed its quick regressions and the archive
reader, then failed the new field checks. Disabling AVX-512 on
Linux changed both meshes at the first collapse. Using the Windows
NumPy and SciPy versions on the original Linux CPU changed neither.
Test stable indexing for equal edge priorities. Retain comparisons
against both the original mesh and the independent finer control.

## Trace the surface before changing production meshes

Use `python -m checks.mesh_trace` and repeat with `--stable`. This
records ordered topology and points rounded at 1e−10 m before and
after each mesh edit. Run both on Windows as well. The original
full-grid thresholds stay in place during the diagnosis.

## Impedance comparison with the independent implementation

See results/LOADED.md and both sets of comparisons in the CSV.
The comparator uses its own mesh and two currents as of 9f3ea0a.
Its 3 and 4 GHz preflights exceed the local memory guard. At 1.5 GHz
it ran in 188.52 s and used 4,438.6 MiB. The symmetric splitRim
solve took 31.58 s and 818.0 MiB. It met all six comparison criteria
against both finer controls. The largest changes from highRim were
0.817 dB through the floor and 2.946 dB below it. Using the previous
fine control changed those to 0.549 dB and 5.813 dB. Weak returns
remain uncertain. Agreement of dense and compressed algebra on the
same mesh could not detect that variation.

On Windows, the first collapse and final fit matched the AVX2 Linux
control. Using stable ties in the trial gave identical signatures on
both Linux dispatch paths and Windows. Use stable sorting for future
solves after the ongoing historical mesh controls finish. Keep these
earlier meshes reproducible for comparisons. Next finish the 3 GHz
rank study, interpolation constraints and the release regression.

## Rank threshold and block width

See results/RANKS.md. Finished all eight full 3 GHz impedance
comparisons against the dense 49,536-current fields. With maximum
leaf 2,048, 1e−5 took 38.15 s and 3e−5 took 36.53 s. Every tested
setting stayed within 0.00188 dB through the floor and 0.02555 dB
below it. Algebraic agreement on this case does not bound physical
error or justify easing the default. Use 2,048 for the next large
impedance test. The 10 GHz repeat can now test packed storage,
rank selection and the inverse application separately on smaller
grids before committing the large run.

The refined Austin IIE run has started. Mark that time as shared
with short, low-priority one-thread frequency regressions.

## Checked material frequency bands

The original 12 frequency tests, including the new cases, passed
locally. Two checks that solve the omitted frequencies explicitly now
run in the long suite. Repeat with
`python -m unittest checks.test_frequency checks.test_material_bands checks.long.MaterialSweeps`.
The new `python -m fullwave examples/band.json --plan` example reads
the sheet CSV, gives 1,504 currents and reuses its first mesh at the
other 64 frequencies. Preserve the public option names, defaults and
file format. Direct evaluation is still the default.

The loss, slope and knot limits follow the study in POLES.md.
Check all requested parameters before selecting the fit, including
out-of-range frequencies. Fall back to all direct solves for material
coincidences, weak contrast, lossless or high-index media, mixed
surface and bulk loading, nearly matched wall impedance, very low
loss or a strong reactance. Unsupported spatial laws still refuse
this option. The next measurements must separate interpolation
error from the mesh error using actual direct 3-D sweeps. The
Windows grid comparison still needs its stable-mesh change and
fresh dense controls after the historical trials.

## Stable geometric priority and direct controls

The CPU-dependent ties are fixed in production. At every recorded
step of both Linux dispatch paths, the stable mesh signatures agree.
The initial split, first collapse and final fit also match Windows
in results/release_trace.jsonl. The two stable meshes have 14,544
and 13,224 currents. Keep the historical ordering in
`python -m checks.legacy_measure` for individual past controls.

Stored direct, uncompressed, double-precision controls on the new
meshes. See results/release_direct.jsonl and release_controls.csv.
Repeat `python -m checks.release pec --control --save scratch/direct-pec.npy`
and likewise for loaded with each thread count set to one. The
historical PEC comparison moved by up to 0.348 dB through the
floor. The impedance comparison moved by 0.385 dB through it and
5.436 dB below it, with two weak changes over 3 dB. Keep these old
scores. Test the release against the new identical-mesh controls
with the original thresholds. These are numerical regressions.
Rerun actual Linux and Windows production jobs and compare both
meshes against the finer reference fields.

The current Austin IIE process constructed its system using the
earlier priority order. The layer miter study explicitly holds the
original priority order fixed. Subsequent sweeps use stable order
unless a historical control is identified.

## Magnetic absorber on the metal plate

The refined IIE case in [AUSTIN](results/AUSTIN.md) leaves two HH
misses against measurement, at 79.5 and 80 degrees. Increasing
the basis count from 56,760 to 97,140 changed the largest miss
from 3.079 to 3.059 dB. Keep the high-contrast warning. The lack
of a same-frequency published calculation and these two trial
meshes leave the cause unresolved. Do not adjust the material to
fit the data. Reproduce with the commands in the report. The new
`--historical` flag for this experiment preserves the old ordering.
Upcoming PRIME comparisons also use the Austin table reader.

Next finish the fresh Windows and Linux comparisons, the response
compression replays, and the finer PRIME resin trials. The complete
higher-band aircraft plans do fit the resource limit.

## Distant columns in subsidiary solves

See [RESPONSE](results/RESPONSE.md). The earlier profile on the
100 inch assembly rocket identified joins and recompression as
the largest costs within the factor. Replayed the largest loaded
4 GHz sector through the factor and the independent unprojected
check. The tall projection used 1,709 of 6,975 incident columns
in the successful descendant solves. Median factor plus substitution
fell from 15.718 to 13.916 s over three orders. The worst residual
was 1.169e−6. Restricting the operation to one side also helped.
These results are for one sector, before any full far-field test.

The release controls on Windows passed at c8fe290, Actions run
53053695487, job 164281880417, including both byte comparisons.
Sanitized the two recorded field metrics with checks.release_report.
Next add a bounded opt-in version of the tall projection and check
it at all angles. Also retest the original join with fewer temporary
arrays and complete the release report on Linux.

## Optional compression of distant child solves

Added `compress_joins` for the transpose-symmetric factor, off
by default. The implementation follows the tall trial. Skip an
attempt if its conservative additional allowance would displace
a factor to disk. Do not compress a path twice in one application.
Report projected inputs, reduced column counts, time and memory
skips. The local bound precedes any inverse amplification. Keep
the independent current check.

All five `python -m unittest checks.test_responses -v` tests passed
on Linux. Include both directions of incidence, final parent residual,
refused ranks, cancellation, paging and a deliberately small budget.
The first fine resin aircraft run shared the host with these brief
one-thread tests. Full field comparisons and further cost controls
follow before deciding whether to use this on the large impedance run.

## Independent PRIME aircraft at 2.58 GHz

[PRIME](results/PRIME.md) covers both input meshes of metal with
closed ducts, metal with open ducts and resin. Keep the six initial
grids with the wrong axis interpretation. The INP has its nose at
minimum x. The diagrams put it at positive x. Rotate 180 degrees
about z. The check with angles reindexed and cross-channel signs
reversed agrees to within 1e−11 of the peak. No adjustment for
any individual look. The same rule applies in all later bands.

Against the UT computation all six standard trials were within
3 dB through the floor. One weak sample differs by 3.365 dB. Both
fine resin trials stayed within 1 dB including the weak subset.
They still missed the laboratory data by up to 4.212 dB through
the floor. The UT calculation also missed at 35 degrees VV. On
the closed metal geometry the largest standard miss against the
laboratory data was 9.927 dB. Rerun the checks against both
independent sources with `--check` as described in the report.
Raw benchmark files remain outside Git. Include the UT license.

No aircraft field was used to tune the solver. Next compare the
other published bands on AA, complete the layer cap trials and
finish the platform checks.

## End-to-end Linux, Windows AMD and Windows Intel

[RELEASE](results/RELEASE.md) records six new Linux solves, two
Linux controls and the Windows runs. The second Windows CPU comes
from 0138b92, run 53054605022 and job 164284843204. All 269 quick
and nine long tests passed there, followed by both byte checks.
The first Windows CPU is from c8fe290 as above. The checked archive
runs compare every field to the same-mesh double control. Even the
largest weak change on these stable meshes was below 0.00054 dB.
The two Linux instruction dispatch paths now have the same scores.

Against the different highRim mesh, however, the stable coarse
impedance grid has two misses through the floor, the worst 3.3446 dB,
and 14 weak misses, the worst 11.018 dB. This test of the archive
cannot establish physical accuracy. Treat the coarse thin-skin case
as a warning and test the stable, rim-graded alternatives.

Include changes to the additional long tests and release helper in
the Windows workflow trigger. Check the evidence catalog on Windows
as well. The two Linux suites are running. The local layer controls
are both complete. Next collect the layer sensitivity table.

## Local miter splits versus implementation changes

[MESH_LAYER](results/MESH_LAYER.md) isolates the effect of changing
the paired basis. With no splits the newer solver and the original
56,772-current calculation agree within 0.001 dB, including weak
returns. Eight paired edge midpoints cause changes up to 3.866 dB
through the original floor and 4.743 dB below. With 80 added midpoints
those maxima fall to 1.524 and 2.145 dB. The geometry is piecewise
planar and unchanged in all three tests. The different responses near
nulls are evidence against treating independent residual projections
as a mesh error bound. The long miter itself still requires a warning.

Next add the standard quality calculation to this table and compare
each pair again. The new windows-2022 workflow includes the catalog
check. Linux platform work is complete and the regression suites are
running in order before the next timed solve.

## Coarse wall warning

Inspect inward rays on ungraded closed walls when the target
exceeds 0.16 of the sizing wavelength. The new warning applies
if a crease adjoins an opposing wall closer than one bulk target.
This covers the known bad survey case from RELEASE. Reproduce
results/thin_check.jsonl with one BLAS thread as follows.

~~~bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.measure rocket 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --plan
~~~

The same 13,224-current basis now warns, with 112 candidate crease
edges and a 4.12 mm sample against a 41.57 mm target. The targeted
test of both bare and opaque plates passed. The long archive
test checks the warning in addition to every returned field. The
269-test Linux run completed before adding the new unit case.
The subsequent archive tests used the new warning.

Next fix consistency of the per-run RAM limit. Two 10 GHz plans
overlapped the Linux long tests. One allowed extra resident blocks
using newer available memory, then compared that forecast to an
earlier smaller limit. Preserve that plan as a regression example.

## One resource ceiling per surface plan

See results/pilot10_stage.jsonl. During the long Linux tests one
preflight saw 13,412,960,000 available bytes and later calculated
the hierarchy against 13,743,895,347. The larger value was allowed
to flow into the retention estimate. The reverse happened in
the 474,408-current historical case. Both are plans, with no fields
or error claims. Recorded by these commands on 02e5a4b.

~~~bash
(export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
nice -n 15 python -m checks.legacy_measure rocket 10 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"scratch_dir":"scratch","scratch_gb":27.7,"leaf_size":2048,"pack_scratch":true,"rank_tolerance":0.00003,"compress_joins":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --plan || exit
nice -n 15 python -m checks.measure rocket 10 --options '{"quality":"standard","algorithm":"axial","threads":4,"scratch_dir":"scratch","scratch_gb":27.7,"leaf_size":1280,"pack_scratch":true,"spacing":0.194}' --plan || exit
) >scratch/pilot10_stage.jsonl 2>scratch/tens-stage.log && mv scratch/pilot10_stage.jsonl results/pilot10_stage.jsonl
~~~

Use the lesser of the initial and post-mesh values for every budget
in this grid. Plans now flag RAM and local disk shortages separately.
Send the current preflight warnings to the caller before a long
assembly begins. Three new unit tests passed on Linux. Also passed
the prior nine Linux long tests including the coarse-wall warning.
Repeat with `python -m unittest checks.test_preflight -v`.
`python -m checks.budget_replay 0` and `python -m checks.budget_replay 1`
will replay the recorded resource readings on the full problems in
the next dedicated planning slot.

Current numerical work is the standard resolved layer. The host
briefly ran the new small pressure tests at low priority during
its assembly. One Windows workflow at 445ba33 also verified all
archived control formats. Next accumulate mirror and cyclic costs.

## Preserve fixed geometry warnings in checked bands

Windows at 02e5a4b correctly detected an unintended interaction
between the new warning and `checks.test_frequency.Frequency.test_band_mesh`.
Every directly solved frequency has the same coarse-wall finding.
This describes the spatial discretization. It provides no test of
spectral smoothness on that fixed discretization.

Copy the warning and the entire nonempty wall record through the
band only when they agree at every direct sample and all direct
field and order tests pass. Any changed record or other numerical
warning forces direct solves. Both `test_band_mesh`, with its
comparison to the full grid, and `test_fallback` with a changed
wall and a separate current alert passed locally. The previous
Windows revision 22d7ef4 is also before this change. Check the
next CI run. The standard physical-layer trial shared this host
with brief, lower-priority unit tests during factorization.

## Globally remeshing the sharp coating

The additional standard entry in [MESH_LAYER](results/MESH_LAYER.md)
used 86,544 currents and changed 56 co-polar samples by over 3 dB
through the survey floor, with a maximum change of 10.679 dB.
The compressed residual was 1.392e−5 and the interior maximum
0.002046 of incident. Both metrics miss this failure. Marked the
coverage table explicitly. Never endorse this miter without
independent tip geometry. The default limit rejects it.

Next check the quadrature separately with the old survey geometry
held fixed. Preserve all the existing trials. Full join replays
are running in three orders before the cyclic tests.

## Repeating the join change with BLAS work buffers

[RESPONSE](results/RESPONSE.md) now includes a separate order-balanced
set. On the same sector, control, in-place updates, low-rank responses
and the combination took median 14.493, 14.728, 14.742 and 15.344 s.
The initial low-rank speedup disappeared in this different sequence.
All four variants kept the measured weak reaction differences under
0.002 dB. Do not promote the in-place experiment. Leave `compress_joins`
off by default and compare entire sweeps. Use `python -m checks.response_report results/response4.jsonl results/response_repeat.jsonl results/join_reuse.jsonl`
for the report and its exact reproduction commands.

Next the cyclic solve pool and geometry probes, then the delivered
response option on the isolated sector and on whole sweeps.

## Cyclic products in one BLAS pool

The mixed-library timings in [POOL](results/POOL.md) were 1.59 to 2.29
times the shared ones over the four shapes and two invocation orders.
Compared all four complex field columns. All 16 standard cases matched
the old stored values exactly. Use the same BLAS as the LU inside the
modal residual and interior projection. Retain cancellation and the
NumPy compatibility path for unsupported product interfaces. Keep the
mesh defaults. The 500 target on the capacitive disk missed GHOST by
6.313 dB below the floor. Recheck the archive with
`python -m checks.pool_report results/pool.jsonl`. The report includes
the commands for all 40 trials.

Windows [53056517513](https://github.com/14cole/20261028_GRIM/actions/runs/53056517513)
at 8c9384b passed quick, long, catalog and both binary rebuilds after
the band change. On Linux the next test compares oversampled CAD rings,
then checks actual mirror invariance of the triangular supports.
The ring study uses the shared products in both cases.

## Reduce oversampled straight meridians

Use the former trial automatically for rotational polygons. Keep the
untouched vertex assumption for explicit circular resampling. The
[straight trials](results/STRAIGHT.md) kept all above-floor differences
below 1 dB on these five examples. On the loaded disk the initial and
reduced meshes took 6.897 s and 5.881 s with 1020.1 and 525.0 MiB peak.
Four shapes ran faster, the skirt was slightly slower. Short checks of
the previous report ran at low priority during the first pair.
Four new tests passed on this host. Run `python -m unittest checks.test_straight`
and `python -m checks.ring_geometry_report results/straight.jsonl`. Windows at db8bcd6 tests the
previous product change.

Next measure spurious cross-polarization due to angular diagonals.
A stronger mirror invariant must retain every material patch.

## Check both angular mirrors

[STRAIGHT](results/STRAIGHT.md) includes 24 mirror comparisons.
The cross-channel leakage on the inductive washer fell from
6.067e−5 m to 1.857e−15 m. Center triangles also improved the worst
co-polar difference from GHOST on all eight targets. Retain this as
`mirror_rings=true` because it increases cost. The independent trial
cuts existing diagonals. Production creates the center and four faces
directly. Tests compare the face sets and verify a physical off-plane
bistatic cross-polar return. All four new tests passed on Linux.
Run `python -m unittest checks.test_ring_mirrors` and
`python -m checks.ring_geometry_report results/straight.jsonl results/dihedral.jsonl`.

Next compare the larger loaded target's full sweep with direct LU.
The frozen sector has also been rechecked. Short low-priority geometry
tests and report checks shared the host with the two 3 GHz trials.

## Direct mirror leakage check in the radar's frame

Use both look vectors and the actual V/H frames. Count a mirror-plane
null as suspect above −80 dB relative to the grid peak. Record the
absolute maximum, the worst zero-based direction and the number tested.
Skip non-scalar surface laws since rotational symmetry alone does not
ensure mirror symmetry. The solver leaves the reported field untouched.
Three tests passed with `python -m unittest checks.test_mirror_check`,
including rotated frames, a polar look and a bistatic pair outside the
same mirror.

Windows passed all steps at db8bcd6 and 11b5326, with the two numerical
suites passing at 566b71a. The Linux direct disk control at 4 GHz shared
the host with a short low-priority test of this new diagnostic.
Next compare factor storage and projected residuals on that cut.

## Reproducible standalone folder

`python bundle.py` writes `scratch/FULL_WAVE.zip` with an explicit
source and example list, both checked binaries, their optional build
sources and three guides. Keep the benchmark corpus and any local jobs
out of this working copy. Normalize text line endings and dates and
use stored ZIP entries for byte comparisons across systems.
The file list includes checksums and links to the full public history.

`python -m unittest checks.test_standalone -v` passed on Linux. It
extracts into a temporary directory, regenerates the archive there
and compares every byte. It executes the Python API, the CLI plan,
a complete two-frequency box job and cancellation over the result,
without the checkout on PYTHONPATH. This short low-priority test
shared the host with the current disk control. The existing Windows
workflow also runs on changes to the bundler or sample inputs.
All steps at 566b71a passed. Compare the new quick-run ZIP hash
with that printed on Linux for the same commit.

## Disk LU and seven impedance comparisons

The interrupted session completed the full 4 GHz direct and compressed
sweeps before this restart. Rechecked the seven records by regenerating
[INVERSE](results/INVERSE.md) from the saved complex amplitudes. Rebuild it
with `python -m checks.inverse_report results/inverse.jsonl`. The original
survey mesh is common to all methods at each frequency. At 4 GHz the
disk-backed dense solve took 561.92 s, basic compressed 77.39 s, reduced
84.64 s and packed 87.67 s. Their largest deviations from the dense
solution were below 0.001 dB through the floor and 0.004 dB below it.
Leave child compression off by default. It helped at 3 GHz and cost more
at 4 GHz. The thin-wall warning still applies. The test measures only
the change from solving and integrating on that mesh.

[Windows at 80a3efc](https://github.com/14cole/20261028_GRIM/actions/runs/53058497424)
passed 285 quick tests, nine long tests, catalog and native rebuilds.
The SHA-256 printed by `python -m unittest checks.test_standalone -v`
was `03f09517d0eb07ed0555ce5a59588d8c4ae0d2c98b6bc82f23deac084df55ef5`
on both Linux and Windows for this revision.

On resumption the frozen sector trials started in `scratch/jobs5a.sh`,
then conservative budget replay, higher PRIME frequencies and
material bands. `scratch/jobs5b.sh` is queued for the coating controls,
delivered edge order, external mesh variations, finer controls and
the direct mirror implementation. Do not rerun finished groups.
Keep incomplete records in scratch. Next check the stationary reactions
and choose a strategy for larger impedance systems.

## Stationary reactions and inexpensive inverse factors

[STATIONARY](results/STATIONARY.md) compares every original strip with
looser factors on the largest 4 GHz sector. `python -m checks.stationary_report`
regenerates the report. The 0.03 trial gave a weak error above 9 dB
before correction. Two refinement steps brought the measured maximum
relative current residual to 1.13e−6, with a total of 7.380 s and
0.00122 dB maximum weak reaction error. The stationary functional
often achieved a comparable reaction error even earlier. It cannot
substitute for checking the currents for interior fields or other
polarizations.

Next test one common inverse with corrections for every right side.
Retain the accurate strips, count their RAM and file lifetimes, and
check the residual over all assembled rows. Require the original
projection on directly integrated rows too. Use ordinary direct
factorization as the control on identical meshes.

## Recheck full preflight with changing RAM

Both fixed-reading replays on the 10 GHz problems now report the
same ceiling used for working storage. The [budget report](results/BUDGET.md)
shows the smaller observed amount was used in either order. Run
`python -m checks.budget_report` to regenerate it. At the time of this
replay the machine had less free disk than the requested cap. Cleared
temporary copies of generated strips and trial currents after verifying
the saved numerical records. Retained the physical sector and its
reference solution. The higher-frequency aircraft controls are running.

## Experimental corrected inverse

The experimental driver `checks.defect_trial` leaves the accurate
operator intact, using private reads for elimination and checking
every column in the unshortened strips. Both symmetric and general
matrices passed direct comparisons in memory, on disk and on packed
disk. Also checked cancellation, a failed correction and a binding
memory ceiling with `python -m unittest checks.test_defect -v`.
The four Linux tests shared a short interval with the 7 GHz IVB case
at low priority. A corrected sector takes additional memory. The
sweep trial still uses the original preflight estimate. Its operational
memory guard charges the retained arrays and residual loads.

Next measure the physical Maxwell sector at four tolerances, then
the seven 3/4 GHz sweeps, including the 3.5 GB stress case. This stage
is first in `scratch/jobs5b.sh`, after the aircraft and material bands.
Keep it experimental until the measurements and preflight support
a release decision.

## High-frequency PRIME holdouts

All nine band runs finished. [PRIME](results/PRIME.md) includes both
the solver-to-reference and reference-to-lab comparisons. Check with
`python -m checks.prime_report results/prime_plan.jsonl results/prime_standard.jsonl results/prime_oriented.jsonl results/prime_fineplan.jsonl results/prime_fine.jsonl results/prime_sweepplan.jsonl results/prime_bands.jsonl --check`.
The first score omitted the equivalent s1 measurements supplied for
the larger physical PEC models. Added a separate rescore from the
frozen fields. All sources passed the archive check. The original
timed records are unchanged.

Every higher band case missed 3 dB against computation somewhere
through the floor. Six ran without an alert. Keep these as holdouts.
Next audit the existing verification rule against the missed individual
samples and independently triangulated CAD. The default algorithm
is unchanged. [Windows 3767f49](https://github.com/14cole/20261028_GRIM/actions/runs/53068082544)
passed the experimental inverse tests and full Windows workflow.
Material band sweeps are running. A separate bevel trial has passed
geometry checks on the rocket and an exact prism.

## Explicitly capped uniform layers

Added `bevel_ratio` for a physically flat cap at a sharp convex ridge.
It is opt-in, repeats the construction after remeshing and warns in
the plan. The default still refuses an ambiguous miter. A closed-form
trapezoidal prism verifies normal offsets, volume, winding, translation,
reflection and the two ways a ridge can end. All twelve Linux tests in
`python -m unittest checks.test_bevel checks.test_stacks checks.test_miter -v`
passed. Brief one-thread checks overlapped the end of the last
aircraft test and the first material band sweeps.

[The rocket plan](results/bevel_plan.jsonl) meshed 57,852 currents
at 1.5 GHz with a maximum motion of 2.9307 depths on the solver mesh.
Use `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.measure rocket 1.5 --plan --options '{"quality":"survey","algorithm":"symmetric","bevel_ratio":3,"threads":1}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","layers":[{"material":"outer","thickness_m":0.002}]}},"materials":{"outer":{"eps":[2.72,-0.08],"mu":[1.15,-0.02]}}}'`.
The [bicone plans](results/bevel_coneplan.jsonl) use
`python -m checks.bevel_wave flat automatic --threads 1 --plan`
and the same for both shapes (flat, point) and both mesh choices
(automatic, drawn). No field accuracy is inferred from these plans.

`scratch/jobs5b.sh` now includes independent GHOST controls on
the two coated bicones after the defect runs. It also includes
two complete rocket sweeps after the first current-order runs.
Keep the miter and flat-cap shapes distinct when scoring the fields.
Next quantify their differences and compare both against GHOST.

## Material sweeps including table knots

[Material bands](results/MATERIAL_SWEEPS.md) gives every direct and
interpolated comparison and the independent sphere errors. Repeat the
scoring with `python -m checks.material_sweep_report results/material_sweep.jsonl`.
The tabulated wall and bulk cases each solved 38 of 97 frequencies,
including the change of slope. Both retained the coarse-mesh warning.
The shell reduced 56 to 19, down to 10.788 s from 35.222 s on the
shared four-core host, with the same 0.21141 dB worst difference
from the series. Strongly reactive and lossless examples evaluated
all 32. The hard wall had only 0.17055 dB of error in magnitude
but 0.1659 relative complex error. Inspect phasors independently.

The index and archive checks passed. The long queue has moved from
`scratch/jobs5a.sh` to `scratch/jobs5b.sh`, with four matching
unshortened controls added to `scratch/jobs5pilot.sh` before it
started. Next score the defect replays and the full sweeps. Run
the CLI band example through the GRIM reader in a separate trial.

## Group projected waves before substitution

The full loaded run in [LARGE_SKIN](results/LARGE_SKIN.md) read
307.20 GB from a 23.94 GB work file. With iterative refinement,
additional reads of the full strips for every group of 12 angles
could dominate. The experiment `checks.sector_trial` projects each
narrow physical panel first, retaining Pᵀb for the reciprocal
monostatic reaction. Several adjacent projected panels can then
use one substitution. Count all lifts and the largest solution
workspace when choosing a group. Refuse unequal incident and
receive vectors. This path is experimental.

All three Linux tests passed with `python -m unittest
checks.test_sector_batch -v`. Covered direct currents with nonuniform
orbit weights and multiple lifts, parity zeros, dependent directions,
RAM pressure, cancellation, the temporary file and an end-to-end
impedance box with interior fields. Short tests at low priority
overlapped the 4 GHz sweeps.

The frozen tree replays completed. The full sweeps, then cones,
paired layer meshes, delivered-order comparisons, beveled rocket,
external mesh variations, fine controls and ring checks are running
in `scratch/jobs5b.sh`. The eight variants in `scratch/jobs6a.sh`
follow them, with a cap of 12 physical directions per wave panel,
testing groups and deferring merges. Next finish the complete
defect report before considering a public option.

## Tetrahedral interior with exact free-space radiation

Added an independent three-dimensional edge-element experiment to
complement the radial finite-element comparison. For edge unknowns e
and boundary fluxes J, use the oriented trace M = P e and test the
exterior equations with both traces. Eliminate all interior edges in
blocks. Check the full residual after recovering them. Test both a
total field and a scattered field, with trace and volume reactions for
each. They share one exterior and one condensed factorization.

Linux passed `OPENBLAS_NUM_THREADS=1 python -m unittest
checks.test_edge_fem -v`, including signed line integrals, reciprocal
mixed reactions, tetrahedron permutations and Bessel convergence.
Brief low-priority runs shared the CPU with the end of the 4 GHz
defect work. Full comparisons with the mapped-sphere series and the
production volume solver are queued in `scratch/jobs6a.sh`. Include a
volume-preserving radius perturbation separately from the inscribed
triangles. Next collect the defect sweeps and check all archived
fields against dense LU.

## Inverse width versus total sweep cost

The [defect comparison](results/DEFECT.md) archives every complex
sweep and independently rechecks the full 4 GHz sector. On the
four-core EPYC host with the 100 + 15j Ω wall, the 4 GHz in-memory
sweep fell from 84.47 s and 2,302.9 MiB to 71.34 s and 2,315.6 MiB.
Against same-mesh dense LU the largest difference in the latter run
was 0.000432 dB through the floor and 0.002001 dB below it.
With packed storage the loose inverse took longer. A low-priority
single-thread test shared the host for part of that comparison.
Keep the original default and check disk reads per group next.

`python -m checks.defect_report` and `python -m checks.catalog --check`
passed. The two bicone reference pairs and independent field comparisons
started after the last stress test. Continue with the bevel comparison
and the layered rocket sensitivity study.

## Flat and pointed bicone controls

[Separate meridians](results/BEVEL.md) for the same 2 mm layer show
a 13.698 dB change through the floor between the two terminations.
With the flat cap, the standard run reached 0.79207 dB and the
higher-sided fine run 0.44078 dB against GHOST. For the sharp miter
the standard error reached 2.3971 dB through the floor and 16.687 dB
below. Cross leakage survived refinement. The independent GHOST
resolutions also moved two weak looks by over 3 dB.

Recomputed with `python -m checks.bevel_report --cones-only` and
checked the results index. Added a higher-resolution independent
pair for each shape, further explicit meshes and a mirror option in
`scratch/jobs6a.sh`. The first of the three stronger controls on
the rocket coating is running. Next compare those fixed-surface
tests with a change in global resolution. Include the beveled rocket
sweeps in the report once complete.

## Nonmatching open surface experiment

`checks.discontinuous` splits a disk into two independently meshed
halves. Its discontinuous trial space uses one integrated outward
flux on each side of each seam interval. Lift the central numerical
flux into a constant divergence correction on its adjacent triangle.
Apply this correction to both the trial and the test in the scalar
potential. Use a real jump penalty weighted by the harmonic mean
edge length. Compare the same two halves with the lift removed,
with an insulating slit and with exact subdivision on a common seam.

All three `python -m unittest checks.test_discontinuous -v` cases
passed on Linux. The coarse single-thread smoke test compared against
the GHOST disk and overlapped the first stronger quadrature run.
The full metal and loaded comparison will use fresh processes at
four sizes, with GHOST 24 and 48-panel controls. `scratch/jobs6a.sh`
also contains the CLI sweep, projected groups, higher bicone checks,
tetrahedral study, Cartesian checks and the aircraft verification
audit. Continue tracking the layered rocket tests.

## Reuse nearby factors and interpolate the operator

The dense comparison in `checks.operator_trials` keeps a fixed mesh
and forms f Z on selected frequencies. Recompute physical rows of
the operator and apply them to every solved column. Rebuild on a failed
row or current check. A separate option attempts stationary refinement
using an LU from a nearby frequency, checking every row of the new
matrix. It falls back to fresh LU. No change to the production policy.

`OPENBLAS_NUM_THREADS=1 python -m unittest checks.test_operator_band -v`
passed four Linux tests including forced rejection, cancellation,
memory and symmetry. Checked common-mesh plans for five bands and
ran a short six-method box sweep. Include all five bands in the timed
comparison in `scratch/jobs6a.sh`. The first two fixed-grid layer
controls are complete. The next global resolution is running with
128,736 currents. A few lower-priority one-thread tests shared this
four-core host. The [Windows FEM run](https://github.com/14cole/20261028_GRIM/actions/runs/53071520921)
passed every step.

## Separate integration error from the changing layer

The [new controls](results/MESH_LAYER.md) use the same four-core
EPYC host. With 56,844 currents, changing integration moved HH at
255° by 0.12487 dB (268.92 s, 1,387.9 MiB). Double precision, tighter
compression and direct incident columns moved the largest through-floor
look by 0.000373 dB (150.45 s, 2,579.4 MiB). With a different 128,736
current mesh (347.92 s, 2,177.0 MiB) two samples still changed by over
3 dB against the previous standard mesh. At 46° HH the change was
−6.2725 dB. The long miter model is unresolved.

Repeat with `python -m checks.layer_mesh_report results/miter_caps.jsonl
results/layer_standard.jsonl results/layer_higher.jsonl`. The rescore
and index check passed. The stable-order PEC runs are under way.
[Windows 084f40f](https://github.com/14cole/20261028_GRIM/actions/runs/53072260297)
passed including nonmatching element tests. Next expose the corrected
inverse as an explicitly selected option with full operator checks.

## Opt-in correction against the retained operator

Added `factor_tolerance` for explicit hierarchical algorithms. The
solver checks every row of the original strip representation per
solved column, plus the independent projection. Plans account for
the retained operator workspace and extra vectors. Keep the ordinary
time forecast with a note about extra products. Refuse double precision,
out-of-range thresholds or combination with join compression. The
[measurements](results/DEFECT.md) favor this as an option, especially
in RAM. There is no change to the default inverse.

All 13 checks in `python -m unittest checks.test_correction
checks.test_defect checks.test_sector_batch checks.test_factor_store -v`
passed, as did `checks.test_standalone` and the archive checks.
Short one-thread tests shared the CPU with the first default runs.
[Windows 813f1d3](https://github.com/14cole/20261028_GRIM/actions/runs/53072822224)
passed the new frequency tests. Next continue analyzing the default
and alternate PEC sweeps. Keep the projected grouping trial private
until the disk measurements are available.

## Retest the delivered PEC mesh policy

[CURRENT](results/CURRENT.md) scores a fresh set of stable-order
measurements against the original frozen controls. On the four-core
EPYC, default at 3 GHz took 56.66 s and 1,713.3 MiB, 99.38% within
1 dB through the floor and worst 1.2834 dB. Two weaker samples
changed by more than 3 dB. At 4 GHz, 113.65 s and 3,245.5 MiB,
100% within 1 dB through the floor and worst 0.7673 dB. Four
weaker samples exceeded 3 dB and the peak interior field raised
an alert. This comparison leaves shared physical bias untested.

`python -m checks.current_report results/current_runs.jsonl`
restored the archived scores. The index check passed, as did
[Windows e17a880](https://github.com/14cole/20261028_GRIM/actions/runs/53073438145)
including both byte comparisons. Next check the beveled assembly.
Then extend the comparison with independent resolution choices
for the external solver and a second, finer FULL_WAVE control.

## Register the independent checks before the new measurements

Prepare the shipped CLI sweep, the aircraft audit and the resource
trials in `checks.band_example`, `checks.prime_audit` and
`checks.large_cases`. Preserve the aircraft bands as holdouts. Use
unchanged public verification settings. Compare the runtime flag
on each co-polar sample against the published numerical error at
that same angle, with laboratory data scored separately. Keep the
complete complex results from both meshes. The CLI experiment runs
the job entry point, checks every archived field in `RcsGrid.load`
and separates interpolation from spatial sampling.

`OPENBLAS_NUM_THREADS=1 python -m unittest checks.test_audit -v`
passed both coverage checks. The report index passed. The latter
checks and brief archive reads ran at low priority during the
beveled layer tests. The first bevel run finished. Await the
second run to compare the two edge profiles at both resolutions.

## Different coating terminations on the 100 inch assembly

[BEVEL](results/BEVEL.md) now includes the flat 2 mm fin cap on
the four-core EPYC. Survey took 118.449 s and 1,693.2 MiB and
differed from the survey pointed model by up to 8.2579 dB through
the floor. Standard took 247.879 s and 2,752.1 MiB with 6.3651 dB
against pointed standard. Changing only the resolution on the flat
model moved no through-floor look by more than 3 dB and moved two
weak looks by up to 3.2034 dB. The pointed model had 56 through-floor
changes over 3 dB. The two physical models cannot be interchanged.

`python -m checks.bevel_report` and `python -m checks.catalog --check`
passed. Add the finer GHOST meridians with `--larger` after that
series finishes. Check a third flat assembly mesh. The external
resolution sweep is running. Meanwhile isolate the sharp nose and
check the interior cancellation on fixed physical probes.

## Fixed probe experiment

An isolated cone point is detected as a high angular defect on the
full CAD skin. The cut through that point can put it on a marked
edge in the symmetry sector, where the isolated-tip rule excludes
it. `checks.tip_trial` identifies these points before the cut and
tests three growth laws against controls. Keep the unmodified
point set for each remesh. CHIEF uses additional, distinct points.
Vary magnetic weighting separately. Preserve the old default.

Both `python -m unittest checks.test_tip_trial -v` cases passed.
A single-thread, low-priority 2.4 GHz cone plan saw the expected
point. Brief plan, tests and score-generation commands shared the
host with the first external resolution tests. The queue after
the external sweep includes a tighter PEC control and two round
controls, then the CLI band, sector groups, tip controls, large
plans, finer external run, frequency prototypes, seam trials, extra
GHOST meridians, FEM, aircraft, fixed-probe assembly and a third
flat-cap mesh. Check `scratch/jobs5b.sh` and `scratch/jobs6a.sh`
before starting other large runs.

## Predetermine sweep scoring

`checks.operator_report` compares each acceleration to fresh double
precision on the same mesh, then checks both metallic and impedance
spheres against their series. Require 0.1 dB outside zeros including
weak looks and 1e−4 relative complex error before comparing the
fastest qualifying runs. The six small box records passed the
collect and rescore paths in a temporary directory. The grouped
panel report `checks.sector_report` also uses a separate dense
control and full residuals when correction is active. Its archived
dense control has 360 rows with four channels.

[Windows 30f74a4](https://github.com/14cole/20261028_GRIM/actions/runs/53074575602)
passed. Keep the timed scaled comparison isolated from additional
solves. Next prepare the nonmatching seam and edge FEM tables.

## Compare every external resolution, including the 3 dB limit alone

Extend [CURRENT](results/CURRENT.md) with a row for every external
setting where the FULL_WAVE run has equal or lower error on all
six measures. Keep no-match cases. Separate meeting every 3 dB
limit from also reaching the requested proportion within 1 dB.
`python -m checks.current_report results/current_runs.jsonl` and
the link check passed. Also tested both updated scripts against
the first completed resolution points in a temporary directory.
Do not commit the incomplete external records. The seam rescore
recovered all the local single-thread controls. Next finish the
3-D FEM comparison and profile the remaining large-run costs.

## Equations and independent postprocessing for DG and FEM

Added the nonmatching divergence lift and the tetrahedral
curl-curl coupling to METHOD. The former changes both test and
trial divergence. The latter uses opposite half jumps, a sparse
interior condensation and two independent source and radiation
choices. `checks.dg_report` regenerated the small disk pilot
in a temporary directory. `checks.fem_report` reloaded a prior
tensor holdout and recovered its errors. The full comparisons
are in the next serial queue. The link check passed.

[Windows 6bb0877](https://github.com/14cole/20261028_GRIM/actions/runs/53075053932)
passed. Continue the external resolution trials. Next examine
the previous large impedance cost profile for avoidable work in
the factor or the corrected products.

## Profile disk reads under full residual correction

The loaded 10 GHz breakdown in [LARGE_SKIN](results/LARGE_SKIN.md)
and the multi-product residual checks in [DEFECT](results/DEFECT.md)
motivate a separate substitution experiment. `checks.warm` retains
decoded matrix strips within the substitution guard, prioritizes
triangle reconstruction and packed decoding and releases the
corresponding file extents. The stack variant uses one GEMM per
side of an eligible right-factor stack. It changes no matrix rank.
Keep these experiments out of the public solver pending measurements.

`python -m unittest checks.test_warm -v` passed both groups.
`python -m checks.warm_trial stack --sector scratch/tinytree.npz --width 14`
and a small grouped rocket sweep exercised the replay and end-to-end
paths. The pilots ran with one lower-priority thread during the
external refinement sweep. The serial queue now includes opposite
orders of the retention variants, two panel sizes, partial caps and
both plain and packed scratch. Compare with the reload of every
original operator row and with the dense fields in INVERSE.
Next build the independent score and check the large-run plan.

## Audit retention costs and field changes

`python -m checks.warm_report --collect` will retain all four
channels from the disk experiments. The replay compares current
norms and complex reactions with the original frozen sector and
checks memory and I/O accounting. Full sweeps require the dense
INVERSE fields and matched SECTORS settings. Keep separate
factorization, restoration, action, substitution and wall times.
The replay audit passed the tiny archived inputs. The report
index and local links passed `python -m checks.catalog --check`.
Next investigate why disk compaction consumes so much time in
the largest two-current assembly.

## Avoid duplicate triangle work across worker and slab boundaries

The assembly time in [LARGE_SKIN](results/LARGE_SKIN.md) includes
repeated integration when different workers or slabs need different
edges of the same triangle. `checks.tiling_trial` counts native
triangle pairs independently from the current matrix entry count.
Test clustering the test rows, parallel source columns with exactly
one writer per element, splitting large panels on whole source
leaves, and both changes to panel order together. Time the native
integration and orbit sum separately. Compare every projected entry
and the independent sketch with the unmodified assembly.

`OPENBLAS_NUM_THREADS=1 python -m unittest checks.test_tiling -v`
passed the three groups. The small loaded trial
`python -m checks.tiling_trial --ghz .25 --leaf 192 --cap 65000 --threads 2`
reproduced all projected entries. Both short jobs used low priority
while the external resolution sweep continued. The next queue now
includes six physical panel comparisons, with row controls before
and after. No change to the distributed solver. Next add complete
sweep scoring and check the other large costs.

## Compress a split physical rectangle in right coordinates

`checks.condense_trial` keeps the direct columns N and both
interpolated factors L and R. The ordinary path expands L R then
compresses [N, L R]. Test QR of the right factor and a short
Cholesky metric from R R*. The latter minimizes expansion work.
If C C* = R R* + δ I, then C⁻¹R is a contraction in exact
arithmetic. Compress [N, L C] and extend its distant coefficients
by solving on the right and applying R. Compare both single and
double lifting with all columns in complex double, including
the possibility of a failed rank limit. Do not use a small
internal residual as the acceptance test.

All three groups in `python -m unittest checks.test_condense -v`
passed including deliberately ill-scaled dependent rows. On the
live queue `scratch/jobs6a.sh` now has `tile_samples` and
`condensed` after the CLI band check. The external comparison
has completed the first seven rows of its mixed plan and run
table. Next prepare the physical recompression score and review
the disk and RAM guards with corrected substitutions.

## Fix the matrix comparison criteria

`python -m checks.panel_report` checks the geometry and triangle
counts per process and divides median row time by the trial wall
time. Include the slow first call in that pair, and show both.
Right-coordinate acceptance also requires direct reconstruction
at half the requested rank tolerance. The small worker comparison
reloaded and scored. The index check passed. Wait for both full
measurements before adding conclusions to METHOD.
The next review is whether automatic mesh limits can defeat
two-grid verification even when all linear residuals are small.

## Detect stalled surface refinement before trusting matching fields

The old post-solve current-count alert covers a literal mesh
repeat. It cannot catch a rise in current count from a change of
grading alone when the requested bulk target has reached its
minimum. `checks.test_review.Coherence.test_spacing_floor` exercised
that case with the fine rules. Add the ordered triangle and label
digest, panel count, area and the RMS longest side weighted by
physical area to verification. Check these in the second plan.
Warn about failed resolution growth without changing the requested
meshes, equations or field thresholds. The script
`python -m unittest checks.test_review.Coherence.test_panel_scale
checks.test_review.Coherence.test_spacing_floor
checks.test_review.Coherence.test_surface
checks.test_review.Coherence.test_no_refinement -v` passed on Linux.
These single-thread checks, prior small plans and the mesh-repeat
pilot used low priority during the external scale sweep. The
catalog check passed.

[Windows a182c92](https://github.com/14cole/20261028_GRIM/actions/runs/53077399688)
passed the quick and long suites, the archive check and the two
byte comparisons. Next check how RAM and disk use change for the
relaxed inverse on the largest panel sizes. The external comparison
and two finer controls still have priority on this host.

## Pin the changed comparator

The specified comparator branch reached
`e84b8b4638921963881225dba30fc8de76e9ad83`. The Python solver
changed after the previous object comparison. Both native files
were unchanged. The revised default has different edge sizing
and a lower magnetic share. Retain the first revision as a
historical comparison and add a second run with the same test
harness, limits and controls. No comparator implementation is
copied into the solver. `python -m checks.baseline rocket 4 --plan
--revised --limit 13.25` and the corresponding 3 and 1.5 GHz plans
all fit. These were brief low-priority mesh estimates during the
earlier resolution sweep. Both plan and solve now have a second
pin selectable with `--revised`. The serial queue includes the
three new defaults in `revised` and six further settings in
`revised_scale`. Next prepare scores against both controls.

[Windows 7ae1bcb](https://github.com/14cole/20261028_GRIM/actions/runs/53077767002)
passed including the new right-coordinate experiments.

## One setting must pass on both controls

Add `checks.revised_report`. Keep the updated baseline isolated
by source pin and filename. A time ratio at a common criterion
requires one setting to pass on the original control and the
new one. Also count individual angles at which the revised
external default is closer, and report the largest disadvantage
for the FULL_WAVE default. Reuse the field collector and rescore
functions. Seven completed historical scale sweeps round-tripped
through this audit in a temporary directory. Tested the new
tables with the historical fields and a repeated control for
structure only. No temporary scores have been retained.
The original run at 3 GHz and scale 0.78 cleared 3 dB through
the floor but missed 19 weaker values by more than 3 dB. Check
against the other grid before drawing conclusions.

[Windows 2982372](https://github.com/14cole/20261028_GRIM/actions/runs/53078348627)
passed both test sets, archive validation and the byte checks.
Next finish the historical scaling reports after the 4 GHz run
and plan the large-run storage policy.

## Measure the work-file conversion before changing the kernel

[Scalar conversion records](results/codec_scalar.jsonl) at
`c71b2c7`. Run `python -m checks.codec scalar --floats N --reps R`
with N/R equal to 132023/31, 1048576/21 and 16777227/5, one BLAS
thread, Linux, priority 19 while the comparator was running. Each
process checks all decoded values against a NumPy implementation.
The native conversion itself uses one core. Both conversion costs
depend on cache size and load. Keep the CPU times with the wall
times. The checksums cover both the packed bytes and decoded arrays.
Next try vector arithmetic for complete groups, preserving the
baseline x64 fallback and the 24-bit layout.

## Vector conversion of scratch groups

[CODEC](results/CODEC.md) measures scalar to AVX2 ratios of
3.114–4.004 for packing and 2.312–2.583 for decoding, using
median process CPU time. No difference in any stored byte or
decoded value. Keep the optional processor path. System checks
use the existing feature dispatcher. The Nehalem and Sandy
Bridge profiles took the scalar path. Haswell and native took
the AVX2 path. `python -m checks.codec_report`, both catalog
commands, `python native/build.py` and nine tests in
`python -m unittest checks.test_pack checks.test_pack_solver -v`
passed. The low-priority conversion checks, brief compiler jobs
and packing tests overlapped the external 4 GHz size trial.
The 24-bit format is still opt-in. The upcoming grouped and
corrected runs will measure it in the full solver.

Next process the completed scale trials and budget the largest
cases with the current preflight.

## Edge sensitivity of the pinned baseline

[External scaling](results/EQUAL.md) and [the present code](results/CURRENT.md)
use the original controls for now. All nine extra scale sweeps
were archived with cross polarization and checked on reload.
On the common four-thread Linux EPYC 9V74, scaling the 4 GHz
comparator to 1.3 took 356.53 s at 6,025.9 MiB. The worst error
through the floor climbed from 4.1043 to 8.3587 dB. There were 78
weak misses over 3 dB. Only 1.5 GHz supplied any original
comparator setting clearing 3 dB at every sample. No external
setting yet met the joint 99% and 3 dB requirement on this body.
Use the tables to distinguish matches at a looser threshold.

Ran `python -m checks.equal_report --collect results/equal.jsonl`,
`python -m checks.current_report results/current_runs.jsonl --external results/equal.jsonl`
and both catalog commands. Next rescore against the second fine
control before giving time and memory ratios more weight.

## Read complete physical rows from temporary files

[Windows 65e7f22](https://github.com/14cole/20261028_GRIM/actions/runs/53079275254)
passed both suites, catalog validation and the independent byte rebuild.
Allow a bounded prefix in `Stored.read` and `Packed.read`. Count only the
transferred bytes, rounding up to a complete packed group on disk.
The first test caught a one-group buffer with both contiguity flags
set. Treat that shape as one stored row. Now all 19 tests in
`python -m unittest checks.test_pack checks.test_disk checks.test_pack_solver -q`
pass on Linux. These include reads crossing work file holes and chunk
boundaries. No solver path requests a partial read yet. Next benchmark
the traffic of the corrected inverse on the frozen 4 GHz sector.

## Avoid a second full read for a shortened factor

Use the new reader for cuts that are already contiguous. Charge
the overlap of a full transfer and shortened buffer on every other
path. A decision about retained width is valid only at the inverse
tolerance where it was made. The solver still writes the original
layout and computes widths on demand.

Add `checks.prefix_trial` to measure five storage choices and
`checks.prefix_report` to check the reactions. Linux passed
`python -m unittest checks.test_defect checks.test_correction checks.test_prefix -q`.
The report also ran on five small smoke trials. Check the effect on
full 4 GHz sector traffic and the independent residual after
`checks.band_example`. The 4 GHz fine mesh comparison continues.

## Separate plans, solve cost and changes across the largest meshes

Add `checks.desktop_report` for `checks.large_cases`. Compare the
completed cuts against the archived 10 GHz controls, and pair them
again with every larger current count at fixed frequency and material.
Keep the raw complex fields, per-look differences, volume of transfers
and scratch high-water mark. A plan has no angular error. A refusal
retains its actual reason and measured cost. Tested field collection
and reloading with the existing impedance samples and a plan in a
temporary directory. The production runs will use separate records.

During the work file review, found a priority problem. Optional cached
illumination can fill space needed later by completed subfactors.
Test forced displacement with the file full before the next large run.

## Prioritize the actual factors over the illumination cache

[Windows f67f044](https://github.com/14cole/20261028_GRIM/actions/runs/53079945607)
passed. Reproduced a refusal with `checks.test_pressure`. Two
completed arrays had to move to a full file even though the
entire file held replaceable incident panels. Now drop the last
cached panels as needed, only if the requested block can fit.
Keep the original illuminated columns alive if in use. Recompute
on a subsequent miss and report eviction counts and the peak
bytes in the cache. Clean up even if interrupted between releases.

Ran `python -m unittest checks.test_pressure checks.test_disk checks.test_reciprocal_leaf -q`
then the targeted tests again with cancellation. File capacity,
bitwise regenerated fields, and ineligible oversized factors
were checked. Next review the remaining 4 GHz fine comparison,
then the circular contour sweeps and scratch experiments.

## Score both fine controls, including when a sample changes sides of the floor

[Current controls](results/CURRENT.md) include the 27,180, 94,488 and
147,348 current sweeps. Rescored with
`python -m checks.current_report --collect results/current_runs.jsonl results/current_tight.jsonl --external results/equal.jsonl`
and repeated from the CSV with the catalog check. Count zero failures
over 3 dB on the defaults if either control reaches the floor. Largest
changes at weaker samples are 1.3083, 5.7462 and 3.4091 dB. At 3 GHz
the controls differ by more than 6 dB on two weak samples. Look
at the 49° HH phasor in the archived grids when testing other
refinements. All comparisons use VV and HH on the symmetry plane.

At 4 GHz, the four-thread Linux EPYC 9V74 fine sweep ran 479.73 s
at 2,650 MiB with two weak misses over 3 dB against the first
control. The default ran 113.65 s at 3,245.5 MiB, reaching 100%
within 1 dB on both main bands, with four weak misses against
the original control. The measured external default was 6.70
times slower, relative to an accuracy threshold it missed itself.
Next include the revised comparator and recompute the threshold
search on both controls. Do not equate either control with truth.

## Recheck mirror symmetry with the public option

[Public mirror runs](results/STRAIGHT.md) compare production
`mirror_rings=true` with GHOST for eight cases. Worst angular
difference through the floor 0.5133 dB over 2,264 samples. Worst
of 56 weaker samples 2.1173 dB. No manual zeroing of the nulls.
The 4-thread EPYC 9V74 capacitive disk took 17.328 s and
1,273.4 MiB, reached 0.4977 dB through the floor and supplied the
largest weak discrepancy. Retain the warnings. These cases do
not justify suppressing alerts for difficult reactances.

Run `python -m checks.ring_geometry_report results/straight.jsonl results/dihedral.jsonl results/ring_public.jsonl --collect`.
Verified report regeneration from stored fields. Next review the
end-to-end sweep including CLI and GRIM loading.

## Run the shipped plate job through GRIM

[CLI example](results/EXAMPLE.md) passes the standalone grid
and GRIM `RcsGrid.load` checks on every complex entry and the
linear RCS, including axis order. Linux EPYC 9V74, four threads,
65 frequencies and 360 looks. Direct 26.113 s and 93.1 MiB.
Checked interpolation 7.928 s and 87.3 MiB, worst change through
the floor 4.8133e−9 dB. Comparing with nine fine frequencies gave
0.81784 dB. The weak class contained only polarization nulls.
The job's example settings are for a survey.

Ran `python -m checks.band_example_report --collect` and the catalog
checks. [Windows 50583b5](https://github.com/14cole/20261028_GRIM/actions/runs/53080162202)
passed. Next check scratch costs and the 10 GHz estimates, especially
those which exceed the host budget during a plan.

## Bound the matrix file size for the previous ranks

[Storage reconstruction](results/FOOTPRINT.md) from `python -m checks.footprint_report`
attributes 35.2125 GB before merging and 23.9355 GB after merging
to the original 10 GHz impedance matrix, before packing. At those
ranks, today's triangular and packed storage would require at most
26.5224 GB without early merges. That leaves 1.1776 GB at a 27.7 GB
cap and falls short by 1.5701 GB with the old wave cache. Only
4.76% extra off-diagonal storage would eliminate that margin. Allow
for rank changes and demand for factor storage before choosing
to defer merges. Check the calculation against the forthcoming
4 GHz whole-sweep measurement.

The desktop report now accepts plans exceeding available memory
only when the preflight also warns. A real run must still fit.
Tested both limits in a temporary report and reran the catalog.
Next use the reversed-order transfer trials to choose a layout.

## Measure file traffic and wall time together

[Prefix trials](results/PREFIX.md) ran in both orders with an
independent reload of the sector. Kept the contiguous reads, with
no claim of a measurable speedup. Skipped the proposed write order
and precomputed width combination. It saved over half the traffic
during factorization at inverse tolerance 0.03 but gave a wall time
ratio of 0.915, with ratios below one also at 0.002 and without
packing. Retain both controls. `python -m checks.prefix_report`
recomputed the per-column scores. The catalog checks pass.

[Windows b537dd9](https://github.com/14cole/20261028_GRIM/actions/runs/53080601221)
passed. Next measure the panel ordering trials and investigate
a fixed-geometry current enrichment as a separate check on the
effect of the element space.

## An independent change in current space at fixed shape

Add `checks.enrichment` and `checks.enrich_cases`. Exact embedding
by barycentric flux, independent face and edge functions, local
approximations and a full Schur correction. The tests passed on
closed and open surfaces and a three-way junction. Smoke checks
ran on `pec 1.7 2 red` and `ball 1.3091 130 star` with one thread.
The small disk still missed the 3 dB criterion even after the
full correction. Include this mesh in the scheduled comparison.
The two local formulas, coupled first correction and full reaction
are research probes only. Next audit the alerts against controls
and measure the full set after the open disk references are ready.

## Keep the warning test independent of the scoring reference

Add `checks.enrich_report`. Classify error through the floor using
only the independent control. Generate a separate phasor warning
using only the two current spaces. Count both missed warnings
and new errors after correction. Keep the original parent result
to measure the effect of quadrature. The report and reload worked
on the two smoke runs in an isolated directory. It will link to
the complete disk controls when available.

The large rectangle tests are finishing. Before changing the
solver, test whether shortening the separated right coordinates
retains its advantage on complete systems, including later joins.

## Two ways of reducing work on a physical strip

[Panel experiments](results/PANELS.md). The 36 changes to
partitioning preserved direct matrices and projected residuals
to roundoff. Wall time varied between repeats. The 72 compression
tests on 12 projected blocks all passed the full reconstruction
check. On the large 10 GHz impedance block at tolerance 3e−5,
reducing the far part to a right Gram factor shortened 20.820 s
to 5.612 s while changing the rank by five. Errors 9.181e−6 and
9.142e−6, four EPYC 9V74 threads, 5,057.8 MiB including the
direct result. See `python -m checks.panel_report` and the linked
repeats. The catalog checks passed. Next test a guarded compression
of partially separated strips on the full operator and measure
its effect on later factors.

## Guard short coordinates before a full trial

Put the double-precision Gram method in `fullwave.coordinates`.
Charge for the right factor, regularized Gram, shortened projection
and lifting work. Estimate the extra error from casting and solving
the triangular system. Check the lifted columns with a fresh
signed projection. Retain the near data, and contribute directly
integrated validation rows to the normal residual sketch exactly
once, even on fallback. The public solver does not select this
path yet. Use `checks.coordinate_trial` for a complete comparison.

`python -m unittest checks.test_coordinates -q` passed on Linux.
Checked a rank-deficient R, two strip orders, three tolerances,
insufficient rank, memory denial, an injected bad projection and
cancellation. The revised 1.5 GHz baseline finished. It is visibly
closer than the first revision on both controls. Keep scoring it at
the same thresholds while the higher frequencies run.

## Keep both impedance comparison revisions

Resume at `b5929d9` after the usage break. The timed queue continued
and is on the revised external 3 GHz run. `checks.loaded_baseline
--revised` selects the same second pin used for bare metal, keeps
its own field file and uses that revision's meshing and size
estimate. Extend `checks.loaded_report` to attribute each ratio
to the actual pin and check the shape of every archived channel.
Rescoring with and without `--collect` reproduced the original
numbers in [LOADED](results/LOADED.md). The catalog passed. Run
the second impedance plan and its comparison after the queued
bare-metal checks. Next prepare the full strip comparison.

## Standalone module inventory

[Windows run 53082388278](https://github.com/14cole/20261028_GRIM/actions/runs/53082388278)
passed the long tests and failed one quick check. The explicit
packaging list was missing `coordinates.py`. Include it. Keep the
allowlist so unrelated local files cannot enter a release.
`python -m unittest checks.test_standalone -q` now passes on Linux,
including rebuilding the archive after extraction. This brief
low-priority check shared the host with the revised 3 GHz timing.
Check Windows again after this push.

## Audit a shortened search through to the far field

Add `checks.coordinate_report`. Keep peak memory, scratch occupancy,
phase timings, ranks, accepted and rejected searches, leakage and
maximum complex error. Recompute the field scores from CSV after
collection. Compare the 4 GHz jobs with an existing disk LU and
the 6 GHz jobs with the corresponding unaltered compressed run.
Smoke-tested the round trip in a temporary directory with basic 4
from [INVERSE](results/INVERSE.md). The catalog passed. The
revised bare 3 GHz run finished. Wait for the 4 GHz sweep before
committing that group. Next inspect the substitution and disk
profiles to choose what to test on the largest sweeps.

## Shared dispatch across the signed orbital maps

[Windows at 04d0041](https://github.com/14cole/20261028_GRIM/actions/runs/53082927637)
passed the 335 quick checks, nine long tests, catalog and Zig
reproduction. The standalone SHA-256 matched the isolated Linux
test. For [the projection trial](results/ORBITS.md) dispatch all
signed maps once per slab, write the final single-precision arrays
directly and keep the double-precision sketch from the witnesses.
One worker on EPYC 9V74, 3 GHz. PEC 0.0823 to 0.0467 CPU seconds
at 203.1 MiB. Loaded 0.2172 to 0.1126 CPU seconds at 494.3 MiB.
Every matrix entry and PEC sketch matched exactly. These are
projection times excluding the common rectangular integral.
These short, low-priority checks shared the host with the dense
4 GHz comparison. `python -m checks.orbit_report
results/orbit_mini.jsonl` and catalog passed. Keep experimental
until the four-worker profiles. Next measure the work above the
quadrature, including selecting native row and column maps.

## Selection before the panel kernel

[SELECTION](results/SELECTION.md) times every source and test
map for one rectangle, simulating the worker selections in order.
On the EPYC 9V74 with one worker, the 4 GHz loaded case went from
57.786 ms to 19.595 ms CPU at 111.7 MiB using column access and
the last source selection. All entries and active faces agree.
At 3 GHz PEC, caching alone lost time. No change to the public
solver yet. Scripts `checks.pick` and `checks.pick_report`. These
brief low-priority timings overlapped the long revised 4 GHz
external run. Validate on larger selections before adopting.
Catalog passed. Next profile the map arithmetic inside the
native integrator.

## Specialize the native integrator in an isolated trial

`python -m checks.pair_kernel` builds a comparison library in
scratch from our own sources at `d2628ab`. Keep the old branch
point so later changes can be checked. [SCATTER](results/SCATTER.md)
shows the initial 1.5 GHz EPYC 9V74, one-worker comparison. The fixed
current type and single denominator reduced median CPU seconds for
PEC from 0.2357 to 0.1698 at 97.2 MiB. Relative change 1.45e−16.
Signed single destinations took 0.4769 vs 0.5958 CPU seconds at
122.2 MiB on the impedance case with no matrix change. The
approximate reciprocal square root was slower in the PEC trial.
Keep testing at both widths and multiple worker counts. This
low-priority developer work overlapped the revised 4 GHz timing.
Catalog passed. Next inspect verification and whether the changes
to signed entry evaluation should go into the public build.

## Identify the specific look in the verification output

Add `check_worst` with the original azimuth, elevation, channel,
signed dB, phase and absolute field difference. Separate the
−40 and −80 dB classes and the additional coherent flags. The
magnitudes and warning decisions are unchanged. Print the largest
main change and weak changes over 3 dB before a strict refusal,
including the deeper returns that can be dominated by roundoff.
Print one notice after an unchecked surface run. Volume examples
use the direct grids before extrapolation. `python -m unittest
checks.test_review -q` passed all eight Linux checks, including
unsorted axes, mathematical zeros, phase reversal and volume
extrapolation. Check the same paths on Windows. Next finish the
revised comparison once the 4 GHz run completes.

## Updated comparison solver at its own default sizing

[REVISED](results/REVISED.md). EPYC 9V74, four workers. The new
external results took 61.50, 392.99 and 1028.03 s at 1771.1,
6429.1 and 12644.3 MiB for 1.5, 3 and 4 GHz. Largest in-band
errors across two controls 1.1213, 2.1706 and 1.4852 dB. Weak
maxima 0.9180, 7.3763 and 8.2892 dB. On both controls we meet the
common goal through the floor at all three frequencies. At 1.5
GHz the new external results have smaller maximum errors. At
3 and 4 GHz we match or improve all six metrics. Check the
individual looks too. Each program does better on some. The
different edge targets for this pin are still queued.

The script collected and reloaded all saved external fields.
`checks.current checked` now retains each .grim in scratch for
`checks.checked_report`. Test that report on both grids of each
run once available. The CSV and scoring path has been checked
using the existing grids in a temporary folder. Catalog passed.
The four-worker runs on grouped wave panels are now in progress.
Next analyze their residuals and the storage cost of deferring
merges.

## Grouping projected sectors on disk

[SECTORS](results/SECTORS.md), [FOOTPRINT](results/FOOTPRINT.md).
EPYC 9V74, four workers. On the same 75,024-current impedance
problem, full factors with cap 72 took 106.56 s, 1062.7 MiB,
0.0007377 dB main and 0.002678 weak against dense LU. Ungrouped
took 104.77 s, 866.0 MiB, 0.0007439 and 0.002679. No clear win.
With a 0.03 inverse the ungrouped run took 138.86 s, 716.4 MiB,
0.0005344 and 0.005215 dB. Cap 181 with delayed merges took
91.56 s, 1071.1 MiB, 0.0004414 and 0.002029. Disk reads fell
from 36.955 to 6.130 GB. With 0.002 and cap 72 it took 84.22 s,
937.7 MiB, 0.0004809 and 0.001854. Short low-priority checks
overlapped the tests with deferred merges. The 0.7549 GB bound
for that 4 GHz packed matrix covered the measured 0.7548 GB.

Expose `projection_looks` and `defer_merges` as opt-ins. Recheck
the workspace after factorization, preserve the unscaled receive
map and bound grouped panels by available RAM. Linux `python -m
unittest checks.test_sector_batch checks.test_correction -v`
passed eight tests, including public groups, with and without
symmetry. The catalog check passed. Windows passed the preceding
worst-look report at 8670820. Next compare cached source strips
for repeated current corrections and check independent 3-D fields
with Bempp-cl.

## Measure displacement from both surfaces and their seams

First check four [deliberately light meshes](results/GEOMETRY.md).
The old new-centroid-to-input check missed a seam shift of 0.12893
radians and a vertex change of 0.10973 radians on the bump. Both
were over the existing 0.08 criterion. On the four 2 GHz plans
the longer check itself cost 0.0149–0.0510 s. Total planning times
1.26–2.16 s, RSS 76.5–79.4 MiB on EPYC 9V74, one shared low-priority
worker. These are geometric errors. The full field sensitivity test
and comparison to the rocket controls are queued.

Now test input vertices, edge midpoints and centers against the
remesh as well as the reverse direction. Project only to the same
prepared boundary. Check the rims and junctions as curves too.
Refuse a missing interface. Report the two points in original axes
with lengths in meters. Preserve directions across cache hits. Do
not adjust held-out solver settings. Linux passed all thirteen
tests from `python -m unittest checks.test_displacement
checks.test_preflight checks.test_alignment checks.test_standalone
-q`. Catalog passed. Windows passed commit e5149fc including
the new batch tests and native reproduction. Next measure more
geometries and whether the decoded cache helps on an entire sweep.

## Profile individual pre-factor compression searches

Capture exact projected strips and short post-interpolation strips
at the actual range search call. Track elapsed and CPU time, skipped
searches, failed rank limits, input and output sizes, lifted size and
relative bound. The replay takes the slowest panels by CPU with an
aspect ratio diversity limit. Time full fallback after a failed
alternative. Score every stored product against the input panel
in double precision. The trials use row interpolation, a full Gram
matrix, signed training sketches with two widths, blocked range
search on a sketch and an extra pass for a missed tail.

`python -m unittest checks.test_strip_basis -v` passed three
Linux tests. The residual check rejected an omitted column and
the extended basis recovered it. Smoke-tested profiling and
fourteen replays on a small loaded ball. The production 4 GHz
PEC and impedance examples are queued for `checks.strip_report`.
Windows checks from dcc8f43 are pending. Next finish measuring
when an extra operator cache helps.

## Reuse decoded blocks during defect correction

Reproduce with `python -m checks.warm_report --collect` after
the commands in [WARM](results/WARM.md). Twenty-two replays
and eight new sweeps compare the same operator and tolerances.
For the 4 GHz all-direction deferred case, reads fell from 6.13
to 3.49 GB and solve time from 15.91 to 11.03 s at an additional
503.6 MiB peak. The output maxima were unchanged. Stacking
the strips helped one sweep by 1.18 s and hurt two. Keep the
simpler optional `correction_cache_gb`. Account for its upper
bound in plans and fit actual memory after factoring and reserving
the current wave group. Small caps skip large arrays.

Linux passed twelve tests with `python -m unittest checks.test_warm
checks.test_sector_batch checks.test_correction -q`. Catalog
validation passed. Windows dcc8f43 passed in run 53087636658.
Next compare an external boundary integral discretization on
aligned meshes and each remeshed run. Tip controls are running.

## Hold the interior field probes fixed during nose refinement

[Tip checks](results/TIPS.md) and `python -m checks.tip_report
--collect results/tip_controls.jsonl` retain all complex fields.
The cone and ogive use full 3-D panels on a sector and one
independent GHOST control at each of two resolutions.
The worst ogive difference through the floor was 3.2145 dB
before restoring tip grading and 0.7668 after. Extending the
grading with a 0.16 h floor and growth of 0.055 brought both
the cone and ogive below 1 dB in all tested co-polar looks,
including the weak samples. Increasing the magnetic share to
0.5 instead missed by 7.0648 dB on the ogive. Separate CHIEF
points did not fix the weak cone samples. The same interior
points remained in the excluded volume after each change.
Timings disclose the simultaneous low-priority external check.

Catalog passed. Next implement the extended tip option, keep
the historical comparison reproducible, test other frequencies,
then compare the queued rocket variants at unchanged probe points.

## Add a second boundary element implementation to the comparison

Use the optional MIT-licensed Bempp-cl 0.4.2 package directly.
No code, generated kernels or dependencies are bundled. Assemble
traces, operators, singular integration and direct bistatic radiation
with its API. Cross-check direct radiation against a transpose
reaction. Compare each polarization, with first-order functions on
identical meshes, then with separate public remeshing. The five
fixtures include a skewed PEC brick, a folded PEC sheet, a loaded
fold, an impedance brick and a lossy magnetic dielectric.

After the INSTALL line in `checks/bem_report.py`, the Linux smoke
commands were `PYTHONPATH=scratch/bemlib NUMBA_NUM_THREADS=1
python -m checks.bem_trial --levels 1 --regular 4 --label probe`,
`python -m checks.bem_compare --threads 1 --levels 1 --public`
and `python -m checks.bem_report --smoke` with one BLAS worker.
The maximum discrepancy across both cuts was 0.084501 dB
through the floor and 0.7572 dB below, both in the bulk case.
These are comparable discretizations on very coarse aligned panels.
The two larger grids, quadrature checks and public API runs remain
in the measurement queue. Next test pre-cut feature sizing.

## Protect isolated angular deficits across symmetry cuts

Added `tip_refine=true`. Apply the extended size field from
TIPS on the uncut skin and limit fit motion near each point.
The aim is to retain a physical tip at a mirror while keeping
the tighter of any gap and rim bounds. The option overrides
automatic ring detection and refuses conflicting settings.
Leave it opt-in pending separate shapes and frequencies.
Linux passed twelve tests with `python -m unittest checks.test_tips
checks.test_preflight checks.test_displacement -q`, including
a translated tip on the axis of symmetry and a cache hit.
Windows 9163793 passed in 53087935437. Catalog passed.
The largest plans are about to finish. Next record their bounds
and compare automatic, triangle and graded tip meshes.

## Current desktop budgets and refusals

Thirteen plans in [DESKTOP](results/DESKTOP.md) cover the
100 inch assembly with PEC, impedance and a 2 mm physical
layer. Use `python -m checks.desktop_report --collect
results/large_plans.jsonl`. Only planning time and memory
were measured here. At 10 GHz, the 730,320-current standard
impedance mesh predicted 26.978 GB of RAM and 72.241 GB
of uncompressed scratch. Its 14.840 GB minimum exceeded
even the 13.744 GB solver limit here. The layer reached a
surface sizing refusal at 10 GHz after beveling. Smaller
physical layer runs are possible at 3 and 4 GHz. The planned
10 GHz survey mesh with corrected factors fits the RAM
estimate. The scratch forecast exceeds the cap and needs
the packed storage measured separately. Catalog passed.
Next finish the extra 4 GHz equal-accuracy baseline,
queue more tip references and profile the large sweeps
before repeating them.

## Hold out additional pointed and recessed meridians

The fixed follow-up to the tip option is `checks.point_cases`
and `checks.point_report`. Use the two calibration profiles
unchanged, two frequency changes, a twin point, a cavity,
a flared nose, a truncation and two surface impedances.
Each case uses two GHOST resolutions followed by the public
defaults and two matched triangle settings. The profiles and
the grading law are frozen before running this series. A
Linux geometry smoke check ran `index`, `orient` and `cone_tips`
on every generated mesh and `Options.settings` on each mode.
The twin gave two tips, the truncation none and all others one.
The full comparison is queued. The 4 GHz external scale 0.95
test is running in a separate process.

## Reuse nonlocal test rows of a two-current skin

For identical electric and magnetic maps and equal electric and
magnetic kernel factors, a magnetic test row is the electric
test with the source types exchanged and one sign flipped.
Keep every row sharing a triangle with any requested source.
Supply any missing partners for sources cut by a strip boundary.
Alter only the signed gather maps. Preserve the same two-current
operator, independent verification rows and local impedance terms.

`python -m unittest checks.test_twins -v` passed three tests,
including a nonuniform wall, random missing twins and rejection
of unequal metrics and changed maps. A tiny native smoke on the
skew brick also reproduced every stored entry, including the
diagonal. The queued `checks.twin_trial` measures each variant
at full panel size, with `checks.twin_report` checking all sectors.
Windows runs 53088299605 and 53088815749 passed for ec229a4
and a523431. Catalog passed. Next check the cost of sharing
compression across parity sectors and the 4 GHz baseline cut.

## Check a second use of the signed electric and magnetic rotation

On paired sector cuts, identify the signed permutation by
testing every coefficient of each sparse lift. Try one range
for opposite sectors or transform a repeated sector into two
opposite-parity rectangles. Compute the parity defect using all
entries. Exclude large local terms from the compression and
embed them back with exact coordinate columns. Verify every
entry of both stored matrices against the directly assembled
inputs in double precision. An unsuccessful trial includes the
cost of the ordinary fallback.

`python -m unittest checks.test_sector_parity -v` passed three
Linux tests. A tiny complete projected strip in `checks.parity_trial`
also took the expected dense fallbacks. The real strip cases
are queued with `checks.parity_report`. Both parity trials remain
separate from the shipped code until tested end to end. The
large dense comparison still runs without an out-of-memory
event. Next repeat both external scores when it completes.

## Finish the last 4 GHz resolution test at the first comparison revision

Rerun the planned 0.95 scale with the larger allowance.
[Equal thresholds](results/EQUAL.md) and [current results](results/CURRENT.md)
include all fields. With 39,834 currents and 360 looks the
first external solver took 1,037.20 s at 12,954.5 MiB peak.
It missed 3 dB through the floor on both controls. The original
control had five such looks and 40 weaker ones above 3 dB.
The tighter control gave a worst through-floor error of 3.3504 dB.
The 4 GHz public default still meets the 1 dB percentage and
the 3 dB through-floor maxima against both of those controls.
The controls do not provide a physical accuracy guarantee.
The two report commands ending in `results/equal_more.jsonl`
and catalog checks passed. The operator interpolation runs
are active. Next report local geometry targeting and explicit
refusal if it cannot meet the requested displacement.

## Optional sampled geometry target and local retries

Set `geometry_tolerance` to a free-space phase in radians.
Measure sites in both directions, keep both ends of large
displacements, limit new edges near the misses and recheck
the complete site sets. Each attempt starts from the prepared
input. Keep tighter gap, tip and seam protections. A failed
limit stops the job with the best measured error. Omit for
the previous warning-only behavior. The tolerance disables
automatic ring detection and refuses explicit cyclic settings.

Linux passed fifteen tests with `python -m unittest
checks.test_geometry_limit checks.test_tips checks.test_displacement
checks.test_preflight -q`. A first two-frequency test did not
enter the shared band because the interpolation stencil needs
a longer grid. The test now checks a qualifying common band.
The geometry test includes a shallow cap, a failed mesh builder,
sampling limits and cancellation. Catalog passed. Next compare
the resulting fields against dense factors on the input triangles.
Operator and frequency replays are running.

## Separate geometric fit from current resolution on the controlled sheets

Add `checks.geometry_cut` to solve on all input faces of the
four displaced sheets, without automatic meshing or symmetry
and with a double factor. For each of three coarser mesh profiles
compare the delivered local sizing with a trial that pins vertices
as well. `checks.geometry_report` will also rescore the unmodified
remeshes against this control and check every recorded discrepancy.
The reference path worked on a smaller two-material grid with
all polarizations. It has discretization error of its own.
Catalog passed. Operator trials are comparing matrix and field
reuse over the same frequency grid. Next assemble a short review
command that can verify the key published comparisons offline.

## Compare operator, factor and field reuse on the same mesh

Generated and reread [OPERATOR.md](results/OPERATOR.md) from thirty
fresh processes with `python -m checks.operator_report --collect`.
Checked field interpolation won over neighboring factors on all
three narrow box and film examples. Joint interpolation improved
the displaced box with extra storage. The wide sphere needed the
whole frequency grid. Its worst above-floor series error was
0.139 dB, the wall sphere’s was 0.393 dB, both much larger than
the interpolation errors. Keep operator and nearby-factor reuse
experimental. Catalog passed. Windows passed for the signed
assembly, parity and geometry targeting commits. The DG runs
are complete. Next audit those seams and compare a newer
revision of the independent dense solver.

## Nonmatching mesh seam study against GHOST

Collected [DG.md](results/DG.md) and both CSVs using
`python -m checks.dg_report --collect`. Exact seam subdivision
and penalized central fluxes reached both thresholds on the metal
and resistive disk. A central method at 486 unknowns passed on
the sheet but had substantially larger cross-channel leakage than
the 1,308-unknown conforming run. The jump penalty alone missed
the 1 dB target throughout. Keep the geometrical overlay.
The finer layered fin controls are running. Next check the
comparison changes and the retained-field audit.

## Pin a third comparison solver without overwriting the original runs

The external branch advanced to `852b41e3eb7cfc5d68d114abf6c00bdba8b81469`.
Compare six mesh and matrix layouts with `checks.comparator_mesh`.
All change despite the same binary libraries and the same magnetic
share. See [preflight rows](results/comparator_mesh.jsonl) and
commands in METHOD. Replayed the second and first comparison
reports with no differences. Added separate sharp and loaded
repeats to the queue and kept the original measurements. The first
two layered fin controls are complete. Next make the field and
error audit independent of the development scratch files.

## Verify the principal field tables from a clean checkout

Stored the original complex fixture, external and automatic fields
for all nineteen family cases. Added `python -m checks.audit` and
the [acceptance table](results/ACCEPTANCE.md). No solver imports
or calls to the scoring routines used for the original reports.
The first pass matched 93,424 complex samples in 120 original
comparisons. Another 29 check sensitivity to the controls.
Of the 27,303 family samples through −40 dB, 27,292 were within
1 dB, all within 3 dB. Six weaker returns were over 3 dB.
Matched settings on the finned body must equal or beat all six
scores on both controls. This is independent arithmetic on
stored fields and does not establish their physical accuracy.

Linux passed with the installed NumPy and the later build in
scratch/versions. Catalog passed. Include the offline check in
Windows CI. Next finish the larger laminate controls and use
the measured assembly and factor costs to target the longest jobs.

## Finer control for the pointed and flat coating terminations

Generated [BEVEL.md](results/BEVEL.md) with `python -m
checks.bevel_report --larger --collect`. Stored fields rescore.
At 1.7 GHz, the two independent pointed GHOST controls differ at
most 0.27108 dB below the floor. The 144-sided drawn fine point
still differs by 14.655 dB at worst there and by 1.6008 dB
above. The flat version differs by 0.090723 dB and 0.19621 dB.
Do not use the bevel to remove a physical point. The models have
very different returns. Catalog passed. Next study meridian grading
and near quadrature there. The finite element trials have started.

## Isolate a meridian meshing change at the edge of a buried conductor

Added `checks.wedge` and `checks.wedge_report` to compare an
explicit profile before and after projecting nearby material
corners onto straight meridian strips. Hold the physical point
fixed. Use both polygon sizes and test near quadrature and local
grading separately. The plain, projected and flanked 72-sided
point plans generated 30,024, 31,752 and 33,480 unknowns with
`python -m checks.wedge point METHOD --threads 1 --plan`.
No production change. Linux passed `python -m unittest checks.test_wedge`.
The finite element checks reached the first 14,856-unknown system.
Inspect the sparse condensation cost next. Queue the wedge solves
after the projection and pair kernel trials.

## Condense the finite-element matrix by groups of tetrahedra

On the first fine sphere in `checks.fem_cases constant none`,
sparse condensation was the largest single stage. Add
`checks.fronts` as an alternative inside the FEM-BI experiment.
Partition tetrahedra by centroid. Eliminate an edge only when
its entire support is available. Use pivoted local dense factors,
form the Schur corrections with BLAS and keep the private
couplings for solution recovery. Check the full residual and all
four sets of fields against the original solver. No change to the
surface and volume solver in the portable distribution.

Linux passed `python -m unittest checks.test_fronts -v` for two
partition rules and a single full front, including nonsymmetric
input rejection. A level-one end-to-end run reproduced the original
fields and the archived-pair check worked. Added four level-three
ordering and leaf choices on the constant material and the default
on all other fine cases to the queue. Use `python -m
checks.front_report --collect` after `checks.fem_report`. Catalog
passed. Next inspect the large sweep profiles and preflight estimates.

## Stack the CPU alternatives in one solve

Windows passed the quick and long checks, catalog, amplitude audit
and Zig comparison at `2e6c501`. Add `checks.combined` and its
report to time combined sparse selection, orbital reduction,
signed reuse, specialized quadrature and shorter coordinates
through a full sweep. The only runtime edit extracts the existing
map selection as a method with unchanged behavior. A small skew
impedance brick matched the original field exactly after applying
the alternate projection on 48 rectangles, 32 of them using signed
reuse. The short one-worker smoke shared the host with the air FEM
run. All three archived sweep controls reload. Next examine
asymptotic costs of the largest wall calculation and prepare a
robust order for the long runs. The FEM sweep is still active.

## Account for a full requested grid while factors are live

The initial guard previously checked grid size separately. Include
the retained sweep in both the system budget and the reported peak.
Honor the initial reading throughout the surface sweep. Warn on a
volume RAM shortage during a plan. Sum time over all planned
frequencies and refinements and use separate peak RAM and scratch.
`--plan` keeps its JSON output and prints the total to standard error.
Added `plan_summary` to the Python API.

Linux passed eleven tests with `python -m unittest checks.test_preflight
checks.test_api.API.test_cli checks.test_forecast -q` and the CLI plan
for `examples/box.json`. The first volume shortage test failed its
thin-direction spatial check before reaching the memory guard. Used a
cube to test the intended failure. The older changing-budget report
still scores. Next finish the FEM comparison and assess robustness of
the larger scratch jobs before starting them.

## Continue a stopped direct sweep at the next unfinished frequency

Added optional `--resume DIR` and `solve(..., resume_dir=...)`.
Store a full, atomic single-frequency GRIM file only after numerical
checks. Verify the complete input grid, geometry, options, material
files, implementation, axes, output digest and diagnostics before
reuse. Preserve warnings, verified complex and dB changes, and
extrapolation metadata. Keep the user's previous combined output
until the job finishes. Trust only a private directory. No reuse
with callable materials or checked frequency interpolation.
The plan never reads or creates checkpoints.

Linux passed `python -m unittest checks.test_checkpoint -q`. The
interrupted verified CLI run retained the old file and completed
with exactly the uninterrupted complex arrays. Other tests covered
corruption, changed material tables, geometry, frequency order, grid
contents, air and bistatic volume verification. Bundle and catalog
passed. Next inspect the completed tetrahedral runs together with
the Cartesian comparisons. Include the restart smoke in the final
Windows check.

## Compare full finite elements with Cartesian volume currents

Generated [FEM.md](results/FEM.md) using `python -m checks.fem_report
--collect` and replayed it. The Cartesian solver reached the common
band and weak targets faster on the four non-air comparisons. The
tetrahedral experiment needed less memory on some two-level fits
and had good complex accuracy after extrapolation. On the smooth
high-contrast case, admitting weaker channels increased its fastest
qualifying time from 7.953 to 127.742 s. Full cost, memory and
leakage are in the report. Keep the experiment as a second
discretization. Separator timings will follow. Windows passed at
`16e07db` and `94b72c6`. The twelve PRIME aircraft verification
plans are running. Next audit their maximum memory demand and
attack cancellation and restart with larger cases.

## Guard job identity and shared sweep memory

Added failing controls to `checks.test_checkpoint` and
`checks.test_trace_law`. A progress callback editing the source
arrays and material dictionaries changed a checkpointed job. A
complex scalar in place of spatial breakpoints hit the same digest
as a valid pair. A failed cyclic reduction of an anisotropic disk
lost all 33,920 bytes of its sweep reserve. Snapshot checkpointed
inputs, distinguish types while fingerprinting, and pass the reserve
through the retry. The 15 tests in those two modules now pass.
The aircraft verification plans show a default RAM refusal at the
largest size. Keep the default audit and test paging separately.
Next exercise sparse restarts through the GRIM reader.

## Interrupt a verified multifrequency run and restore sparse checkpoints

`python -m unittest checks.long.Long.test_cli_restart` passed on
Linux with the 17-frequency test. The previous CLI comparison grid,
complex and dB changes were reproduced exactly after a stop and
after removing six separate checkpoint files. A valid checkpoint
at the wrong frequency refused without touching the output.
The test uses the GRIM reader and runs on Windows through the long
suite. The larger 33-frequency benchmark in `checks.restart` also
uses shared mesh sizing. The 17-frequency cut is too short for
that policy. Windows run 53094255983 passed at `a9e0d3a`. Next
prepare a separate paged aircraft verification trial.

## Budget a separate reciprocal aircraft test

Do not alter any mesh or material to fit the default verification
plan at 10.25 GHz. Record all twelve default plans from the loop
in `checks.prime_audit_report`. `python -m checks.prime_audit
IVB 3 --mesh AA --paged --plan` keeps 39,606 and 69,282 unknowns,
with 4.12 GB predicted peak and 5.90 GB scratch at the latter
resolution instead of a 14.19 GB RAM estimate. See
`results/prime_pageplan.jsonl`. Added a separate trial to the
queue. Deduplicate the optional fallback in the aggregate. The
default verification runs are still in progress. Next prepare
performance improvements for the largest reciprocal problem.

## Paired current range checks through complete factors

Extended the trial to complete sweeps, including the cases where
sharing fails. Reorder only the smooth rows by energy for one trial
so a shortened inverse retains the local exceptions. No change to
public settings. `OPENBLAS_NUM_THREADS=1 python -m checks.paired_sweep`
uses 9,408 currents on the small impedance test. Eleven attempts
of twelve passed. Peak-relative complex change from ordering only
to ordered sharing was 4.16e-7. This is an algebra check. The four
`checks.test_sector_parity` tests pass. Windows passed at `bd457d7`.
Next test whether the approximate inverse can use a more efficient
range than a prefix of the randomized projections. Full paired
sweep timings are queued with the combined trials.

## A smaller approximate inverse

Prepared `checks.thinner` and `checks.thinner_report`. Compare
sorting projection rows and choosing principal directions from the
right factor, with full, trimmed or sampled training. Both new
`checks.test_thinner` controls pass. These check coefficient norms
on an orthonormal example and correction against an independently
assembled matrix with packed storage. The timing test will replay
the entire 4 GHz sector with the original stored operator. Windows
run 53095220158 passed the new interruption test at `301efd7`.
Next inspect preflight guard coverage and the material inputs of the
regional and volume solvers while the default aircraft solves finish.

## Remove equivalent tensor cuts before choosing cell normals

An array comparison could fail when two volume media used NumPy
inputs. A redundant region with an explicit unit permeability
could also change the normal selected by a boundary cell. Compare
normalized tensors, gradients and defaults exactly at the law
level. Preserve distinct file and callable identities. Reject
complex, boolean and text coordinates before conversion. The 28
tests in `checks.test_volume`, `checks.test_trace_law`,
`checks.test_input` and `checks.test_checkpoint` passed, including
bitwise-identical complex fields with and without a subdivision.
The eight volume tests also passed after simplifying array checks.
Next check table coverage in advance of multi-frequency runs.

## Validate direct table coverage before factoring

The two new tests in `checks.test_materials` failed before the
change. A direct sweep could start assembly before discovering a
missing last frequency, and it re-read the same wall CSV on every
step. Stage each distinct table path for the sweep and keep the
original inputs unchanged. Restore file references on a recursive
shielding solve. The table, material band, restart, volume and
frequency modules passed 30 tests. The wall run agrees with
separate one-frequency inputs. Next check the consequences of
material equivalence on a volume sweep and the memory guard for
large sampled grids. The 7 GHz resin aircraft is assembling.

## Budget the real size of sampled constitutive data

Added `fullwave/grid_data.py` to the runtime and portable bundle.
Reserve decoded volumes and axis vectors, share an interpolator per
path and property, and check between bounded reads. An over-budget
compressed file was refused before decoding. An initial scalar
comparison used a different coordinate alignment from the spatial
surface law. Holding alignment fixed isolates the grid and matches
both frequencies. Six `checks.test_grid_data` tests passed and 17
grid, material and preflight checks passed with the second NumPy
and SciPy installation. The bundle builds with the new module.
The default aircraft audit has two jobs left. Next examine remaining
field discrepancies and queue the large sweep comparisons.

## Check aircraft warnings one direction at a time

`python -m checks.prime_audit_report --collect --check` verified
11 pairs of meshes, 361 azimuths each, all four complex fields in
`results/verified_aircraft.csv`. Against the UT calculation, 25
of the 51 AA fine-grid misses through the floor were quiet.
The largest quiet weak error was 31.106 dB. IVB at 10.25 GHz ran
the coarse solve but refused fine assembly at 14.19 GB versus
13.30 GB available. Preserve this refusal in PRIME_AUDIT even
after the planned disk-backed trial. The final four Windows checks
through `b5514d8` all passed. Next test warning alternatives on
independent round body controls and isolate input shape uncertainty.
The finned-body tip sweep has started.

## Define warning calibration before scoring

`checks.reliability` prepares 13 round bodies with GHOST controls.
Compare two starting grids, the pointwise check, two Richardson
scales, a same-channel angular maximum and two combinations.
`checks.reliability_report.select` will minimize quiet errors above
3 dB, then flags on returns within 1 dB, then quiet errors above
1 dB. Use both bands. No aircraft or finned rocket for selection.
`python -m unittest checks.test_uncertainty` passed range-maximum
checks against brute force, including repeated meridians, irregular
angles and azimuth wrap. The first coarse fin smoke test rescored
successfully. The full calibration follows the resume experiment.
Next inspect differences between the supplied aircraft surfaces.

## Separate input shape and current count on PRIME

Expanded the Austin download manifest by six checked archives
at the original revision. `python -m checks.austin_download --aircraft --offline`
verified every file. Added `checks.airframe` and `checks.airframe_report`.
The experiment repeats AA, then fits exactly the same final mesh
to CC using the same displacement limits, then regenerates entirely
from CC. A 7 GHz smoke plan (`python -m checks.airframe IVB refit --plan`)
kept 21,294 currents. `python -m checks.airframe IVC CC --plan` used
16,158 currents and still warned about sampled displacement.
Both plans ran alongside the finned body tip comparisons. Results
on the two ducts and resin aircraft follow the paged verification
test. Next check behavior before large assembly and review per-sector
costs for loaded surfaces.

## Preflight both grids before either assembly

The IVB refusal exposed an avoidable full coarse run. Surface and
volume pairs now plan both grids before materializing any tested
matrix, FFT convolution or coupled currents. Reserve the held
operator arrays during the coarse solve and reduce the hierarchy
allowance accordingly. If both meshed discretizations would not fit
alongside the large arrays, release and remake the second one.
`checks.test_pair_budget` rejects the second grid for surface,
volume and hybrid problems with the expensive functions patched to
fail if called. The release/rebuild paths matched both direct fields on
the metal and coupled examples. Linux batches of 27 and 33 regression
tests passed, then 21 preflight, pair and checkpoint tests and the
portable build. The original refusal is queued for a direct replay
with `python -m checks.before_assembly`. Next analyze the post-fit
tip trials and the cost of the high-band material factor.

## Test shared correction columns

Added `checks.residual_basis` for the same packed, 18,756-current
sector as the inverse tests. The one-worker `observe` smoke run
needed 121 and 113 singular directions for the two corrections
out of 128 columns. All columns remained active individually.
`checks.residual_report.evaluate` rescored the reactions and
`python -m unittest checks.test_residual_basis` passed unequal-norm
and column-selection tests. Queue both tolerances and reversed
orders, with the existing correction as a control. Nine of twelve
rocket tip tests have finished. Next review the sharp-tip choice
and compare more approaches to the material solve.

## Couple prism fields in a physical coating to exterior currents

The independent prototype in `checks.prisms` restores all eliminated
edges, checks actual wedge volumes, verifies the full residual and
uses a sparse interior and dense exterior. All four tests in
`checks.test_prisms` passed. A one-worker smoke calculation
(`python -m checks.prism_cases can 1 prism --fit --threads 1`) had
a worst 0.3765 dB deviation from GHOST over 146 co-polar samples.
The offset was a consequence of geometry as well as fields. Direct
two-angle probes of the dip case motivated a sweep on inscribed
and volume-preserving meshes. Queue matched polyhedra, multiple
layers and thickness subdivisions with independent controls. This
is not yet a large-mesh solver. The Windows run for `6f5adcd`
passed both suites, the resource checks and the two reproducible
builds. Next archive the finned rocket tip sensitivity.

## Keep the tip grade optional

Archived all twelve 3 and 4 GHz rocket trials in TIPS. The longer
zone reduced the worst 3 GHz weak discrepancy from 5.746 to 5.122 dB
against the tighter control. Neither was sufficient. At 4 GHz
increasing the magnetic share to 0.12 reduced the interior maximum
but introduced twelve weak discrepancies over 3 dB. Do not tune on
the cancellation probes alone. `python -m checks.tip_report results/tip_controls.jsonl results/tip_rocket.jsonl`
rescored the retained amplitudes and the catalog passed. Next run
the scaled external comparison and add the finer physical termination
to the layer report.

## Keep the private prism coefficients in the block matrix

A second prism experiment uses a sparse Maxwell load. The full
wave operator sees just the exterior traces. Use transverse
midpoints for the axial sorting and verify the permuted material
matrix before each symmetry reduction. `checks.test_prism_sparse`
passed all three cases, including every reflected lift and
agreement with sparse elimination for a two-layer sphere. A
single-worker run of `python -m checks.prism_sweeps can survey 1 --options '{"minimum":150,"threads":1}'`
scored a worst 0.2127 dB against GHOST. The corresponding rocket
survey plan at 1.5 GHz had 44,214 coefficients on the sharp
miter geometry. Next compare assembled and compressed sweeps
on these same physical interfaces, including air-wavelength
tangential sizing as a stress test. The revised dense reference
is factoring the smallest spacing requested at 1.5 GHz.

## Require an independent field comparison before publication

A new optional `--require-agreement` check and its Python equivalent
stream a distinct FULL_WAVE control twice. Check transmitter and
conventions and align the axes before accepting the comparison.
Keep both the all-sample limit and the percentage through the floor
per frequency. A failure names the worst locations, preserves the
previous file and leaves no temporary file. It checks the saved
magnitudes. Phase and physical independence still need review.
`python -m unittest checks.test_agreement checks.test_grid_data checks.test_review checks.test_standalone`
passed all 20 tests, including reordered big-endian Fortran data,
compressed input, cancellation, and a packaged solve. Windows
run 53100655374 passed at e017532. Next check the revised
baseline scale trials against both archived finned-body controls.
The coarse 3 GHz timing shared its quota with the above low
priority test run. Flag that timing in the report.

## Regularize a physical coating at a sharp ridge

Extend the first Maxwell prism interval to the flat caps that
emerge from a line at the metal. Separate the nodal gradient and
give each affected edge a tangential lift with vanishing initial
slope. Check that the volume Jacobian has only a simple zero
at the conducting edge. `python -m unittest checks.test_collapsed checks.test_prisms checks.test_prism_sparse`
passed all 11 cases. `python -m checks.cap_report` rescores
the first trial against GHOST. One worker at reduced priority on
the four-core AMD EPYC 9V74 host used 85.8 MiB and 4.00 s on the
small bicone. Ten through-floor samples missed by over 3 dB,
worst 3.5750 dB, weak maximum 1.6294 dB. The 1.5 GHz rocket plan
accepted 46,006 coefficients and refused a 0.24 air-wavelength
trial when the bevel footprint changed too much. Next vary layer
resolution and lift order, compare to the surface formulations on
the capped body and preflight higher frequencies. The 33,045-current
baseline run is still in progress.

## Reserve a final set of oblique all-channel tests

Fixed the cases and acceptance procedure in `checks.blind` and
`checks.blind_report` before seeing any solver fields on them.
Four tilted and translated bodies have independent meridian
comparators. Three asymmetric clusters have full multipole controls
for both transmitter modes. Use the standard verification pair
unchanged on each. Keep these cases out of algorithm selection.
The lower and higher control resolutions and the 3-D fields will
all be retained. `python -m unittest checks.test_multipoles` passed
eight tests. The new ones include a translated fixed-source
comparison with the homogeneous sphere series and a direct
rotation check of the polarization transform. Next complete
the two-control baseline study and register the evaluation
of local flags on the earlier aircraft cases.

## Separate warning evaluation from selection

Registered `checks.uncertainty_report` to rescore the previously
studied aircraft, checked rocket and final held-out shapes.
The named rule must match the selection made using only the
round-body calibration. Evaluate only that rule and the original
pointwise test. No holdout data has been scored here yet.
`python -m unittest checks.test_uncertainty` passed four tests
including the differing angular neighborhoods for a fixed source
and monostatic illumination. Next report the two controls for
the dense size study when the 4 GHz job completes.

## Reduce the work to dispatch a small integration slab

A second sparse-map experiment fills row starts only for the
triangles visited by the native test loop. Keep a full workspace
for addressing. The original source ordering, triangle order and
duplicate selections are retained. The partial test maps are
private to this loop and cannot be passed to a generic CSR routine.
`python -m unittest checks.test_row_windows` passed both tests,
including exact native matrix comparison under one and four
workers. Next time these options in randomized orders on the large
meshes, including setup, memory and worker startup. The second
baseline is processing 31,953 currents at 4 GHz.

## Repeat the revised dense solver at six other mesh spacings

`python -m checks.revised_report --collect results/revised.jsonl results/revised_scale.jsonl`
and `python -m checks.audit --write` give both comparisons and
the offline checks. The latter rescored 97,744 direct VV and HH
pairs. All six comparative criteria must match on both controls
individually. On Linux AMD EPYC 9V74, four cores, the ×1.22 external
case at 4 GHz used 651.32 s and 8747.1 MiB. Through-floor maxima
were 2.5517/2.3073 dB and weak maxima 9.4617/8.9456 dB. Default
FULL_WAVE used 113.65 s and 3245.5 MiB with 0.7673/0.8440 dB and
3.4091/2.8290 dB respectively. At 3 GHz the 33,045-current ×0.87
external run improved some individual statistics and no tested
configuration matched all of them. At 1.5 GHz none matched the
revised external default on all criteria. Neither numerical control
is ground truth. Next run the fine bevel at 1e−5 compression.
The first job specified a scratch precision incompatible with
5e−6 and was refused at option validation.

## Check geometric and algebraic dihedral reduction independently

`python -m unittest checks.test_lobes` passed three tests. See
`python -m checks.lobe_report` and results/LOBES.md for the
threefold conductor with a 36 mm target. The relative rotation
defect on a fully assembled matrix went from 6.7387e−6 to
9.8109e−16 after restoring the group on the welded vertices.
The paired solve on AMD EPYC 9V74 Linux, one lower priority worker
during another run, took 0.336 s and 72.3 MiB with a maximum
complex difference of 6.94e−17 m from dense. The same discrete
control cannot bound physical error. Next add an explicit option
with refusal on broken symmetry and run the finer tests.
The restart sweep has finished computing its six records. Its
queue resumes after the new fine beveled coating job.

## Offer checked dihedral reduction on noncircular surface problems

Promoted the sector detector, welded vertex projection and signed
reflection operator to fullwave/dihedral.py. The `dihedral` option
is explicit. In addition to label, flux and load tests it checks
independently assembled physical rows and both sides of each
reflected mode pair before sharing factors. It preserves a residual
test in every original active mode. The air companion gets a separate
symmetry record. The plan allows storage for all factors.

`python -m unittest checks.test_lobes checks.test_cyclic checks.test_transparent checks.test_ring_mirrors`
passed 20 tests including dense same-mesh comparisons in all channels.
`python bundle.py` and a solve of `checks.lobes.geometry(3)` from
a fresh extraction worked. Earlier Windows runs 53103110613,
53102550665 and 53102087613 passed. Next record the large restart
check and extend the comparisons. The fine bevel is still assembling.
Short tests ran with one lower-priority process.

## Stop and restore a direct two-grid sweep

`python -m checks.restart >results/restart.jsonl` then
`python -m checks.restart_report` recorded six CLI outcomes.
Linux AMD EPYC 9V74, four cores. The direct run used 55.765 s
and 120.6 MiB. The restart after five completed frequencies used
49.753 s and 120.9 MiB. A full cache hit took 0.142 s and
98.5 MiB. All 142,560 complex samples and both change arrays
matched the uninterrupted result exactly after GRIM loading.
The two meshes differed by up to 0.4312 dB through the floor
and by 0.06047 dB for weaker nonzero samples. Cancellation
at fine-grid preflight took 0.00110 s. A misplaced file was
rejected and the old output survived. See results/RESTART.md
for the error definitions. Next examine hot loops while the
fine coating reference is assembling.

## Count repeated integration work across workers

`python -m unittest checks.test_workers` passed two tests with
duplicated indices, varying valence, empty maps and both current
types. `python -m checks.worker_report results/worker_pilot.jsonl`
gives all timings and errors. Linux AMD EPYC 9V74, one lower
priority worker evaluating four groups in series. For 64 test
currents on the loaded 4 GHz leaf, column groups reduced the visit
ratio from 1.567 to 1.108. Median time went from 0.02618 to
0.01972 s at 129.4 MiB. Peak entry change was 4.21e−16 relative.
A face assignment eliminates duplicates, but the smallest private
storage in this example was 1.048 MB and CPU time barely changed.
The scattered controls behaved differently. Next check fully
parallel calls before considering production changes.

## Separate phase error across a layer from surface resolution

`python -m checks.plane_report` tabulates 108 periodic cell
experiments with full oblique transfer controls. The corrected
Bloch map includes the minus sign on the return vertical edge
of the second triangle. The largest disagreement at normal
incidence with a separate linear interval transfer was 1.593e−13.
The quarter-wave case with one interval had 1.063 absolute
complex error at most despite only 0.03083 dB worst magnitude
change. An air spacer at grazing incidence exposed large lateral
error. See results/PLANE.md for all timings, memory and errors.
`python -m unittest checks.test_plane_prism` passed four tests.
Next use the thickness calculation as a local screen for a
sparse physical shell, keeping checks of the outer skin separate.

## Make sparse prisms an explicit alternative for complete uniform stacks

The standard surface formulation remains the default. Use
`prism_intervals` for a closed PEC core with the same stack of scalar
automatic layers everywhere. The solve checks geometry and sparse
setup storage before allocating the load, reports a planar phase
screen and doubles intervals during verification. Failure on
unmatched, beveled or partial layers points to the surface method.
Updated singular and plural forms of the refinement messages.

`python -m unittest checks.test_prism_api checks.test_prism_sparse checks.test_plane_prism checks.test_prisms checks.test_collapsed checks.long.Long.test_prism_command`
passed 21 tests. `python bundle.py` includes the module and example.
The CLI output reloaded as raw complex amplitudes in RcsGrid.
`python -m checks.prism_public_report` scored all channels for
four exact controls. On the dip case, Linux AMD EPYC 9V74, one
lower-priority worker during the fine coating job, surface
transmission took 3.204 s and 83.2 MiB, worst 0.5922 dB. With
one prism interval the times and errors were 0.988 s, 75.9 MiB
and 0.7188 dB. Two intervals gave 1.844 s, 85.9 MiB and 0.7288 dB.
See results/PRISM_API.md for phase-sensitive differences and cross
leakage. Next assess non-spherical and large shells. The fine bevel
has reached strip 48.

## Lossy sign-changing regions and the local interface wave

Windows run 53106703323 passed the prism build. Added a direct
surface option for nonpositive real scalar coefficients with loss.
Screen TE and TM roots, raise sampling, always alert and refuse
extreme modes or unsupported couplings. Disable response interpolation.
Fixed the separate CSV preload check on direct sweeps. Both CSV routes
now have tests. Eight tests passed in checks.test_negative and
checks.test_material_bands. Rebuild results/NEGATIVE.md with
`python -m checks.negative_report`. Linux EPYC 9V74, four-core quota,
one lower-priority thread alongside coating and validation jobs.
The electric layer reached 0.8327 dB worst in 40.197 s and 349.2 MiB.
The nearly matched solid at fine resolution still missed by 1.531 dB,
30.7% in complex amplitude, in 70.667 s and 822.7 MiB. See the full
CSV including the exploratory 3.688 dB failure. Next score the large
beveled coating, the early memory refusal and warning calibration.

## Third resolution for the beveled finned coating

`python -m checks.bevel_report --larger --fine --collect` archived
all four channels. Rescoring without --collect agreed. Linux AMD
EPYC 9V74, four threads, shared with lower-priority checks. At
1.5 GHz the 201,540 current solve took 1946.813 s and 2945.3 MiB.
Compared with standard, worst main and weak differences were
0.71239 and 2.9414 dB. Survey versus fine still has two weak
differences over 3 dB with worst 6.1448 dB. See results/BEVEL.md
for changed physical terminations and independent bicone checks.
Next verify savings from the two-pass memory check.

## Reject a pair that will not fit before factoring either mesh

Rescored the earlier refusal beside `python -m checks.before_assembly`
with the reported 13.30 GB ceiling, then `python -m checks.prime_audit_report`.
Linux AMD EPYC 9V74, four threads, shared host. IVB AA at 10.25 GHz
stopped for the same 14.19 GB estimate after 9.372 s and 123.2 MiB
instead of 303.318 s and 5529.0 MiB. Zero calls to the solve routine.
No returned field to score. The packed scratch comparison is queued.
Next select a warning rule using only the round-body calibration data.

## Lock the angular rule before testing it on the aircraft

Ran all 26 two-grid calibrations and `python -m checks.reliability_report`.
The specified selection rule chose **angular**. Keep the point checks
and use the largest change within one radian of nominal phase along
either cut as an additional perturbation. On the coarse profile all
six quiet weak misses over 3 dB now have local flags, with no additional
flags on samples within 1 dB. The standard profile had no quiet
errors over 3 dB by either rule, but 28 quiet weak errors above 1 dB.
On the standard cone the worst weak discrepancy was 7.7306 dB with
a local warning, 0.9637 dB worst through the floor. Linux EPYC 9V74
four threads on a shared four-core quota, 11.733 s and 310.9 MiB.
See results/CALIBRATION.md for the full trials. Next test **only**
the selected angular supplement versus point flags on the saved
aircraft comparisons. Leave fields unchanged.

## Replay only that rule on aircraft

`python -m checks.uncertainty_report angular` checks the calibration
and every old warning mask. At this stage eleven completed pairs,
excluding the refused IVB AA at 10.25 GHz. The additional angular
test catches only one of five quiet AA errors over 3 dB below the
floor. The 31.1059 dB HH difference at 36.5° from the 7 GHz IVB AA
case is still quiet locally. All 25 quiet AA errors over 3 dB through
the floor remain quiet. AB gets four more weak flags, including one
within 1 dB. No new matrix work. See results/WARNINGS.md. The
supplement can help weak looks with evenly sampled neighbors.
Do not let it suppress any warning or certify a result. Next make
these extra flags available during verification and in the CSV.

## Include the calibrated extra warnings in verified surface results

The original angle array determines the window in `check_angular`,
including for fixed-transmitter cuts. Keep phase and magnitude tests
and the output field. Report the additional count separately. Review
writes point_flag, angular_extra and local_change_m on supported
grids. Budget the sorting and window arrays before solving. The
point and angular flags agreed on all saved calibration and aircraft
rows using `python -m checks.reliability_report` and
`python -m checks.uncertainty_report angular`. No scores changed.
`python -m unittest checks.test_uncertainty checks.test_review checks.test_audit checks.test_preflight`
passed 23 tests including CSV reconstruction, irregular angles, seam,
fixed source and volume regression cases. Catalog and bundle pass.
Windows 53107746612 passed quick, long, archive and reproducible build
for aa81045. Next finish spectral inverse and shared residual trials,
then repeat the warning comparisons with the packed resin result and
the reserved controls.

## Test a portable installation without the development checkout

`python -m fullwave.selftest` checks the loaded library's SHA-256,
two translated spheres, all channels and both complex archive round
trips. The exact scattering series is evaluated from spherical Bessel
functions with an independently computed translation phase. No GRIM
or reference files needed. `python -m unittest checks.test_standalone`
passed on the extracted and byte-for-byte repacked distribution.
Linux metal and lossy dielectric/magnetic co-polar worst errors
0.06816 and 0.03313 dB, with relative complex errors below 0.018.
These are installation checks on 12 directions per sphere. They do
not qualify other shapes. Next compare the compressed inverse trials.

## Compare six lower-rank choices for the approximate inverse

`python -m checks.thinner_report` checks saved reactions against the
same 18,756-current, 128-column 4 GHz impedance sector. All full
defect checks passed. Linux EPYC 9V74, four workers. At 0.03, sorting
row energies took 8.752 s median with 1189.8 MiB peak and 0.0013281
dB worst weak change. The leading rotated basis took 9.695 s with
1185.0 MiB and 0.001685 dB. Prefix took 8.393 to 20.439 s with 1187.4
MiB and 0.0011436 dB. Width savings overstate factor savings. See
results/THINNER.md and retain prefix pending tighter alternation.
Next score shared correction columns and plan paired repeats.

## Specify a paired inverse timing test before choosing a faster path

`checks.inverse_repeat` uses the prefix, decreasing energy and leading
rotation in each of their six possible orders. Rebuild from independent
copies of the saved 4 GHz sector. Tested the copy path on the archived
sector with 18,756 rows, 128 columns and a 1e-5 operator tolerance.
`checks.inverse_repeat_report` requires paired median elapsed and CPU
savings of at least 10% and both times lower in at least five of the
six trios before considering integration. The measurement includes
operator correction. Check the full residual and every reaction again
outside timing. Next run this after the shared residual measurements.

## Profile CAD loading before adding cooperative stops

Windows run 53108511853 passed the angular-warning change. The
installation check is in the next Windows run. `python -m checks.input_trial prepare`
wrote the same 131,072 triangles in each supported STL and FACET
encoding. Run each format with tag before and --trial 1 through 3.
All decoded geometry, labels and names exactly matched the generated
arrays. See results/input_before.jsonl. Peak RSS on ASCII STL was
176.6 MiB for the first pass, compared with 85.2 MiB on binary.
The stop callback currently cannot interrupt a long read. Next bound
reader temporaries and check cancellation in the import loops. Keep
the four encodings and their expected hash independent of the reader.

## Make mesh loading interruptible and use packed coordinates

Read STL in slabs or accumulate its text as doubles. Accumulate
FACET results in a contiguous array. Check stops in both importers
and the Exodus variable, block and connectivity loops. Preserve
InterruptedError through the netCDF decoder. Reject coordinates
and labels whose output alone would exhaust the allowance. Input
lookup tables and library calls remain additional costs. Avoid a
scale copy on file loads. User arrays stay private. The 23 file,
preflight and review tests passed before adding targeted coverage.
`python -m unittest checks.test_files checks.test_standalone` passed
10 tests, including interruption, invalid counts and exact budget
boundaries. For `checks.input_trial` with tag poll, ASCII STL fell
to 74.0 MiB from 176.6 MiB with identical arrays. Next check packed
point records and per-coordinate reductions, then compare all times.
The residual experiments have finished, paired inverse repeats started.

## Keep every residual column in the production solver

`python -m checks.residual_report` scored 20 variants and repeats of
the loaded 4 GHz sector. Linux EPYC 9V74, four workers, shared with
low-priority checks. At 0.03 inverse tolerance the first standard
pass took 11.409 s, 1186.8 MiB and gave 0.001144 dB worst weak
reaction difference. The residual eigenbasis took 11.557 s and
1270.9 MiB with 0.000875 dB worst weak difference. Both required
three full operator products. Skipping individual small columns kept
all 256. The minimum-residual variant required four products. See
results/RESIDUAL_BASIS.md for both passes and tighter trials. Next
finish the input measurements and paired inverse comparisons.

## Reuse FACET point bytes and reduce per coordinate

Profiling the indexed reader showed repeated array.extend conversion
of vertex triples. The binary path spent most time reducing over
short three-element vectors. Store each point as a packed triple,
copy bytes for each connection and run the extent reductions on
one component at a time. All 36 geometry digests matched the source
in `python -m checks.input_report`. Linux EPYC 9V74, one low-priority
worker on a shared four-core quota, median seconds and peak MiB.
Binary STL 0.0454 s at 74.1 MiB, text STL 0.9953 s at 74.0 MiB,
indexed FACET 0.6170 s at 83.0 MiB and multipart FACET 0.4774 s
at 86.0 MiB. No field computation. See results/INPUT.md.
`python -m unittest checks.test_files checks.test_preflight checks.test_review checks.test_standalone`
passed 27 tests. Windows run 53108938197 includes the portable smoke
test and passed. Paired inverse batches are underway. Next check
the effect of paired order and begin the sector dispatch review.

## Retain prefix after all paired orders

`python -m checks.inverse_repeat_report` rescored all 18 repeat
records. Neither candidate passed the stated gate. Order and leading
each won on both timers in only two of six trios. Median paired wall
time rose 1.43% and 16.29% respectively. See results/REPEATED.md
for 4 GHz error, work and memory by trio. Retain the prefix in the
10 GHz plan. The main queue reached the noncircular wedge runs.
An unrelated counterexample on a thin spatial profile gave zero
on both grids without an alert. Next fix that failure before the
final holdout suite.

## Finer repeated noncircular solids and sheet

`python -m checks.lobe_report --all` verified 21 more solves. Linux
EPYC 9V74 with four threads and a shared four-core quota. For the
2,400-current loaded eightfold problem dense used 8.056 s and
274.6 MiB. Cyclic used 1.036 s, 122.0 MiB, 3.03e−11 dB worst weak
difference from dense. Paired used 0.984 s, 117.9 MiB, 4.37e−11 dB
worst weak difference. These are same-mesh comparisons. Sharing the
LU factors did not always save wall time. See results/LOBES.md. The
physical row benchmarks and a separate volume alias trial follow.

## A material band that vanishes on both requested volume grids

`python -m checks.subcell_report`. On a 100 mm cube at 0.6 GHz
a 5 mm layer centered in z missed all 6³ and 10³ centers. The
solver returned zero with no warning for three profiles. The
Cartesian arithmetic mean missed eight samples by over 3 dB
on the combined dielectric and magnetic case, worst 10.9808 dB,
1.099 s at 72.3 MiB. A known-fill local laminate reached 0.6370 dB
worst, 1.017 s at 71.8 MiB. The two pure jumps each reached 0.2 dB
with the laminate. Linux EPYC 9V74, one lower-priority worker on
the shared four-core quota. The independent explicit slab ignores
two 10 nm transitions. See results/SUBCELL.md for all comparisons.
Next treat sampled one-dimensional profiles with a normal and
tangential effective tensor, check NPZ and callable inputs, and
expose erased contrast even when two grids agree.

## Measure all-sector projection at the largest physical widths

`python -m checks.orbit_report results/orbit_mini.jsonl results/orbit_sweeps.jsonl`
covers small and large rectangles. On the Linux EPYC 9V74 with four
threads and a shared quota, the 10 GHz loaded panel with 949 by
117,800 entries needed 2.2536 s median for ordinary projection and
0.6509 s for one dispatch, 4156.2 MiB process peak including saved
input panels. No matrix entry differences. CPU work improved 2.173×.
This excludes physical quadrature. Keep the general path until
end-to-end measurements. Volume pilot results are now in b4f9ec2.

## Time selecting the signed basis functions for a rectangle

`python -m checks.pick_report results/pick_mini.jsonl results/pick_detail.jsonl`.
Linux EPYC 9V74 in a shared four-core quota, one logical worker
emulating four selections. At 10 GHz with impedance and 117,800
source columns, median work in the selection loop fell from
1049.471 ms to 89.627 ms by using compressed sparse columns and
keeping the last selection. Setup 13.871 ms for the latter,
319.6 MiB peak, zero changes to faces or basis maps. At 7,368
columns the simpler column version wins on total CPU. Test
whether a fixed test map saves more, then measure complete solves.
The thin-layer volume change is still in development.

## Restrict the native row offsets to active faces

`python -m checks.window_report` scores 144 measurements in
results/WINDOWS_MAPS.md. Linux EPYC 9V74, shared four-core
quota. Four workers, loaded 10 GHz and 117,800 columns, three
passes per trial. Median time 3147.363 ms to 284.106 ms,
peak 369.8 MiB, identical maps. Single worker fixed indexing
was faster still at 42.250 ms. The kernel consumes only a
part of a CSR map. Validate that contract separately, then
check the effect on complete sweeps. Windows runs 53109654542
and 53109880997 passed for 4b33ddf and 76c3735.

## Integrate tabulated volume profiles across the grid

Full tensor linear splines use an exact quasistatic laminate
integral at slope changes. Trilinear NPZ tables detect stratified
material, otherwise integrate a box mean. Validate every knot.
Report center changes, large changes and zero callable contrast.
`python -m checks.subcell_report --public` compares against a
separately meshed sharp slab. Linux EPYC 9V74, one low-priority
worker on shared four-core quota. For both contrasts on the
6 and 10 grid pair, worst 0.6369 dB, all 32 within 1 dB.
Axis 3.332 s at 72.2 MiB, NPZ 3.271 s at 72.4 MiB. The function
still missed the entire layer, 0.129 s at 71.4 MiB, three alerts.
32 tests passed with `python -m unittest checks.test_subcell checks.test_volume checks.test_hybrid checks.test_grid_data checks.test_sheet_cells`.
Next probe the interior of callable cells and challenge the
reliability of the local response with shifted features.

## Move the band relative to the sampling planes

Use `checks/move_slab.py` with c00134f, `call`, each `mm`
value from results/moved_center.jsonl and `--verify`. The
translated complex reference follows the monostatic phase law.
On a shared Linux EPYC 9V74, one low-priority worker, at
4.75 mm the earlier callable used 1.9969 s including scoring,
72.3 MiB, worst 7.19912 dB. Four offsets gave no return and
six overfilled a sampled cell. All 320 co-polar samples were
off by over 3 dB, with alerts in every case. Compare to
adaptive probes and the tabulated input next.

## Probe callable volume profiles before averaging

`python -m checks.move_slab_report` verifies the translated
control against stored complex fields and tabulated profiles.
All 320 previously failing co-polar samples are within 1 dB,
worst 0.63693 dB. At 2.5 mm the field error still reaches
6.089% of the control peak, 1.6264 s and 72.6 MiB. At zero
shift 2.4412 s and 72.8 MiB. Linux EPYC 9V74, one low-priority
worker on a shared four-core quota. The estimates remain local.
A general callable can vary between probes. 17 tests passed
with `python -m unittest checks.test_subcell checks.test_volume`.
Next score the paired matrix kernels. Keep the public assembly
unchanged until complete timings.

## Compare four- and eight-lane scatter rewrites

`python -m checks.pair_report results/pair_mini.jsonl results/pair_detail.jsonl`.
Linux EPYC 9V74, shared four-core quota. On a loaded 10 GHz panel
with four native workers and four lanes, original 1.1722 s at
850.0 MiB, joint reciprocal and signed destination 0.7737 s at
850.0 MiB. Maximum absolute difference 9.55e-18. Eight lanes
gave 1.1327 s to 1.2406 s with 849.7 MiB peak and 2.47e-17
maximum difference. No universal vector width or win. Measure
joint on the complete metal geometry and signed alone on the
impedance case before choosing a public path.

## Make review reports easier to find

Move the three new bulk law comparisons beside the other material
experiments in the evidence index. Regenerated `python -m checks.tables`
and `python -m checks.catalog`. Cleaned trailing blank lines found by
the branch-wide whitespace check. No changes to numerical results.

## Reuse physical tests across the two current spaces

`python -m checks.twin_report results/twin_sweeps.jsonl`.
On a complete impedance skin away from shared triangle terms,
matrix rows follow a signed interchange of the source currents.
The 10 GHz rectangle at leaf 27 drops from 949 to 475 integrated
rows with 117,800 columns. Linux EPYC 9V74, shared four-core
quota, four workers. Current took 19.549 then 11.672 s, paired
took 6.697 then 5.793 s. No stored differences, process peak
2256.6 MiB including comparator arrays. Check parity after the
projection and then the complete factors before enabling this.

## Compare separate and shared sector compression

`python -m checks.parity_report results/parity_sweeps.jsonl`.
Linux EPYC 9V74, shared four-core quota with four workers.
At 10 GHz in sector 2, test leaf 31 facing six adjacent leaves,
wall 6.8059 to 1.9247 s, 1107.0 to 1105.1 MiB, relative error
9.217e-6 to 7.771e-6. The lifted width also increased from 1101
to 1169. On a distant panel from leaf 27 the same transform took
1.4801 vs 1.4655 s, 1754.1 MiB and 1.105e-5 vs 1.175e-5 relative
error. Require the whole-sweep trial, including inverse corrections.
A separate build with direct orbit projection, paired rows and sparse
row windows passed 49 local tests. The timed comparison still uses
the unmodified production code. Windows runs 53111431587 and
53111864276 passed the volume changes.

## Lock the comparison for retiming the delivered profiles

Repeat the public default, lean and coarse PEC runs at 1.5, 3 and
4 GHz on the same host after optimization. Use `python -m checks.current`
with distinct labels delivery, deliveryRim and deliveryCoarse, and
the matching explicit options from CURRENT. Keep the original
controls. Match each external default only if all six criteria pass
on both controls. Rehearsed `python -m checks.delivery_report --collect`
in temporary storage with earlier fields. Checked 12,960 signed
sample comparisons, no new simulation results. Follow with
`python -m checks.audit --write` after the real measurements. The
current `checks.audit` verified 161 comparisons and `checks.catalog
--check` passed including the new parity and current reuse reports.

## Test both SciPy GMRES interfaces

On Linux x64, Python 3.12, NumPy 1.26.4 and SciPy 1.11.4,
the standalone selftest passed but `checks.test_volume.Volume.test_spatial`
and `checks.test_subcell.Subcell.test_disappearing_slab` failed on
the newer keyword rtol. Inspect the public signature and pass tol
where needed. Keep absolute tolerance zero and check the actual
residual separately. All 34 tests across volume, grid, subcell,
hybrid and sheet cells plus the ten blocked and tiling tests passed
with the older wheels. The 17 volume and subcell tests also passed
on NumPy 2.3.5 and SciPy 1.17.0. See README for commands. Added a
compatibility step at the end of the existing Windows workflow.

## Shuffled anonymous contacts and hidden cavities after a union

Added `checks.ordering` with four deterministic order and orientation
seeds. Run each of shuffled, blocked and labeled with no extra flags,
then `python -m checks.ordering blocked shell --fields --seeds 816 817`.
With e60f714 all 28 valid shuffled cases were refused. All 56 blocked
or labeled cases joined, but all eight hollow assemblies retained a
shielded interior, giving 11.11% excess area and 3.70% excess volume.
All 60 invalid cases were refused. At 0.83 GHz the rotated shell gave
0.3007 dB worst against an independent rectangular exterior. Linux
EPYC 9V74, one low-priority worker on shared four-core quota, solve
1.6482 s, control 0.3661 s, process peak 76.2 MiB. The control has
its own discretization error. Next recover coincident internal patches
only when the remaining surface and both sides of each patch check out.

## Recover anonymous metal bonds and remove concealed cavity skins

`python -m checks.ordering_report` from stored fields, all geometries
and field commands in results/ORDERING.md. Check identical triangles
and same-rim planar covers by closure, intersections and winding
on both sides. Retest for wholly concealed metal after a Boolean union.
All 84 valid cases had the correct exterior and all 60 invalid
cases were refused. Linux EPYC 9V74 with one low-priority worker
on a shared four-core quota. The rotated blocked cavity at seed 817
moved 0.1827 dB versus the separate box, 2.3084 s at 76.6 MiB,
control 0.6985 s. The discovery sweep used different rotations
for shuffled and blocked odd seeds. The new paired driver holds
the transforms fixed. A weak shell sample at seed 819 moved
5.5536 dB on shuffling. 17 Linux bond, topology and region tests
passed. Next put the exact same joined exterior in canonical
order before remeshing and check the effect of equal PEC tags.

## Sort the joined PEC exterior and merge artificial material seams

`python -m checks.ordering_report --canonical`. Keep original
block numbers through the Boolean operation. At the solver level
ignore a seam only on a bare PEC union. Seventeen bond, topology
and joint symmetry tests passed. On the shared Linux EPYC machine
the revised fixed-angle shell comparison at seed 819 still moved
3.7604 dB below the floor. The assembly was aligned before finding
the exterior. Next choose its working frame from the exposed
surface and check every channel on the same rotations.

## Use exterior axes for a bare PEC union

`python -m checks.ordering_report --canonical --external`. Thirty
fixed-rotation comparisons now agree bitwise across blocked,
shuffled and labeled versions. The blocked shell at seed 819 still
differs from one solid box by 0.43216 dB in band and up to
5.1675 dB below the floor, two weak misses. Linux AMD EPYC 9V74,
one low-priority thread on a shared four-core quota, 3.5412 s
and 77.5 MiB for the assembly, 0.4357 s for the comparison box.
34 Linux tests passed across bonds, topology, checkpoint, frequency
and alignment suites. Leave air-to-air and material simplifications
alone. Next test refinement and compare these weak looks with an
independent external calculation.

## Cross-check the weak joined-shell channels

`python -m checks.exterior_report` includes all 13 runs on the
Linux EPYC 9V74 with a low-priority worker under the shared four-core
quota. Compare the assembly to the finest external box (pin
`852b41e`, 6,840 unknowns, 72.3226 s and 472.0 MiB, within
0.010537 dB of the internal tight box). Survey still missed a
weak return by 3.1075 dB at 345° azimuth, 38° elevation without an
alert, 3.5986 s and 81.1 MiB. Standard moved at most 0.043509
in band or 0.071688 dB below the floor over all 144 shared
samples, 5.5984 s and 111.4 MiB. Fine and tight did not improve
the worst weak return. Preserve the miss in the public support
table. Next finish the whole-solve CPU comparison and test the
cached selections, sector projection and electric/magnetic pairing
in the same process against the original path.

## Partly matching edges in shuffled solids

`OPENBLAS_NUM_THREADS=1 nice -n 19 python -m checks.nonmatching`
at `faae627`. Compute volume by summing occupied Cartesian cells,
area by boundary jumps and winding in every cell. Store the raw
228-case test in `results/nonmatching_raw.jsonl`. Valid cases
with named blocks or in input runs all passed. Shuffled
anonymous triangles lost 44 valid assemblies out of 56.
All 60 invalid inputs were refused. Across accepted cases
max relative area or volume error or absolute occupancy error
was 2.583e−12 or less. Linux EPYC 9V74, shared four-core quota,
one worker, 11.3391 s total and 64.15 MiB. Next attempt to
recover each solid from the unambiguous edge adjacency alone
and recheck each closed component and the resultant union.

## Separate ordinary edge groups and repeat contact recovery on the remainder

`python -m checks.nonmatching_report`. Recover 40 of the previous 44
refusals by grouping conductors across ordinary two-face edges then
rechecking every shell. Resolve the other four with a further ordinary
union after removing paired interfaces. All 168 valid inputs had the
correct volume, area and occupancy and all 60 invalid inputs were
refused. Worst winding error 2.5822e−12. Linux EPYC 9V74, one
low-priority worker sharing a four-core quota, 14.5724 s summed
and 63.98 MiB. Named material contacts keep the original stricter
grouping. The bond, topology, contact, joint symmetry and region
suites passed 30 tests on Linux. Next check whether shuffling
changes the fields despite the geometric agreement.

## Test the fields of partly matched anonymous solids

`python -m checks.contact_fields_report`. Initial recovered meshes
can differ by 20 triangles. Across the 48 solves, the largest
difference between fields after the automatic remesh was
8.05659e−16 m, 1.18998e−12 dB in band and 6.16591e−12 dB below.
Seconds from the 16 displayed groups sum to 67.6484. Peak 95.97 MiB
on the Linux EPYC 9V74 with one low priority worker sharing a
four-core quota. Keep the geometry ordering. Next examine a thin
slot in a single bare conductor. Permutation invariance cannot
demonstrate a reliable field in it.

## Whole solves with stacked CPU changes

`python -m checks.combined_report --collect`, all 21 runs retained.
Linux EPYC 9V74 on four shared cores. The 4 GHz impedance survey
took 120.81 s with 1574.2 MiB in plain mode and 95.26 s with
1580.4 MiB using combined joint dispatch. Worst differences
from a same-mesh double control were 0.0004414 and 0.0004936 dB
in band, 0.002029 and 0.002366 dB below. On 3 GHz standard PEC
plain was 70.32 s and 1712 MiB with identical fields, combined
divide 115.92 s and 1810.5 MiB, 0.0002425 dB in band and
0.001097 dB below. Factor time varied substantially even under
identical input. Keep the original far kernel, no sector parity
compression by default. Next install the exact map, projection
and paired-row shortcuts for large panels with fallback, measure
the same blocks both ways. Comparator branch still at `852b41e`.

## Ship exact signed projection and sparse map reuse

Promote the single-precision panel path. Integrate all witnesses in
double, require compatible operators and a net saving before deriving
a magnetic row. Keep the smaller fallback and original far moments.
`python native/build.py --install` followed by `python native/build.py`
and byte comparison with the staged test build passed. A new smoke
check compares 60 complex64 entries and 32 complex128 witnesses
exactly against SciPy. `python -m checks.portable_report` records
the Linux EPYC 9V74 emulation checks, one worker and shared
four-core quota. Nehalem took 13.95 s excluding imports, peak
162.3 MiB and field change 2.065e−16 of peak. Staged Linux tests
passed 49 cases, then 20 each under older and newer wheels. After
installation 13 package, projection and checkpoint tests passed.
`f5abe78` passed Windows run 53115972988. Next run
`checks.paired_cpu` in the four-core queue. Continue the blind
groove study separately. GHOST resolution matters near resonance.

## Establish the narrow annular groove comparator

`python -m checks.groove_report` from 36 GHOST calls. Use a
blind groove 60 mm deep with adjustable width. At 1.2 GHz for
2 mm the largest change of P=18 from P=288 was 12.2286 dB.
P=216 to 288 changed 0.0162197 dB and 0.00033237 of peak
in complex amplitude. The finest groove versus plain calculation
moved 8.37818 dB. Linux EPYC 9V74, one low-priority worker on
a shared four-core quota, 51.545 s and 1333 MiB at P=288 for
the groove. Next score the original solver and compare local
meridian changes against different angular and magnetic settings.

## Identify a silent slot error before setting a grading rule

`python -m checks.groove_report --initial`. 42 full surface runs
with the original settings. At 2 mm, 1.2 GHz use P=288, the
worst default direction 18° VV missed by 3.19667 dB with no alert.
Default 9,408 unknowns, 3.9079 s, 197.5 MiB. Fine circular took
19.8159 s, 401.0 MiB with 26,496 unknowns, worst 1.37876 dB.
Linux EPYC 9V74 one low-priority worker sharing four cores.
Keep the three additional profiles in `checks.slot_hold` for
validation alone. After the single-slot trials, select the local
spacing before testing those cases.

## Compare local meridian grading and an air patch screen

`python -m checks.groove_report --initial --trials` includes 27
one-factor or combined trials. Linux EPYC 9V74, shared four-core
quota and one low-priority worker. A near tolerance of 1e−4
did not address the spatial error (3.19316 dB, 26.3048 s,
630.3 MiB high-water mark). Start at a quarter of the slot
width, grow by 1.8 and cap the wall spacing near twice the
width. At 1.2 GHz and 2 mm this gave 1.10351 dB maximum
and 99.18% within 1 dB with 13,824 currents, 18.5829 s
wall, 4.6427 s CPU and 268.1 MiB. Going to one width took
6.2027 s CPU and 339.7 MiB, worst 1.03208 dB. Fine circular
with lip and wall grading reached 0.515041 dB at 27.4991 s
and 630.3 MiB. `python -m checks.slot_survey_report` includes
26 geometric tests. The centroid scan found the flat notch at
2.7 μm, maximum area discrepancy below 4.9e−13, 4.703 s
planning time, 82.5 MiB. No false air gap in a single plate or
fin. Next automate profile detection and test without changing
the selected rule on the additional shapes.

## Compare finite elements and transmission at joint accuracy

`python -m checks.prism_report`. 48 physical-shell comparisons at
four threads on a shared Linux EPYC 9V74 quota. All co-pols
within 1 dB and all four absolute errors within 2% of peak on
the thin case. The fastest qualifying prism trial took 6.626 s
and 118.4 MiB, worst 0.12481 dB and 1.8267%. Transmission took
39.307 s and 168.9 MiB, worst 0.02708 dB and 1.3758%.
The stronger shell favored surfaces at the same thresholds.
Keep the actual corner/phase sensitivity, avoid declaring a
universal winner. Next check the frequency sweeps and the
paired 3-D rocket grids. Windows run 53116896437 passed both
suites and rebuild including signed projection at `e287b9c`.

## Freeze narrow PEC groove treatment before validation

Use outward centroid probes for connected, opposing exterior
patches, including flat regions with no vertex inside the gap.
For a regular PEC meridian test whether air fills the channel.
Keep every original corner. Grade both sides of each lip and
subdivide both walls in standard and fine quality. See METHOD
for the size, sensitivity and warning rules. Bound ring counts
before allocating long subdivision arrays. Include the helper
in the standalone archive. Pin the ungraded trials at `08a1ffd`.
Linux `python -m unittest checks.test_slots checks.test_proximity
checks.test_cyclic checks.test_modal_regions checks.test_standalone`
covers the slot, fin rejection, cancellation and distribution.
Next compare the selected version on the original profiles and
the unseen radial, twin and stepped cases. Do not select rules
using the reserved scores. Then evaluate the sparse prism pairs.

## Sparse prism controls and the source of a skew-element error

`python -m checks.prism_sweep_report` reads 18 shell runs, six
finned sweeps including two residual refusals and nine plans.
With the 2 mm miter at 1.5 GHz the two one-interval grids
agreed to 1.4647 dB in band. Against closer transmission,
the standard prism run differed by 11.7314 dB in band and
13.1775 dB below it. Linux EPYC 9V74 shared four-core quota,
four threads, 251.92 s and 1067.1 MiB including a repeated
solve. Preserve the refusal on the largest default grid.

`python -m checks.shear_report` and `results/SHEAR.md` isolate
the transverse interpolation error. In 200 cases a separate
normal-incidence formula reproduced the discrete periodic
cell to 8.07e−13. The wall reflection is independent of shear
in the continuum. At slope 10 the 4 GHz normal error reached
0.85613. Next test a curl-free nodal enrichment and compare
against the cost and accuracy of simply dividing the elements.
Linux catalog checks passed. Windows run 53118668962 passed
both suites and byte reproduction on `2dc346e`.

## Blind checks of the frozen groove rule

`python -m checks.slot_report`. Against the highest GHOST
resolutions, the worst in the reserved set moved from 4.77289
to 1.32799 dB using standard grading and to 0.457113 dB on the
fine circular grids. All seven cases passed 3 dB in band.
Standard put 99.6487% of 854 co-polar samples within 1 dB.
No weak co-polar samples here. Between the last two settings
the reference changed by at most 0.031228 dB. The largest
standard error was on the step at 1.16 GHz, 21° VV. Linux EPYC
9V74, one low-priority worker, shared quota, 8.114 s and 422.1 MiB
cumulative RSS. Read the independent convergence, shifts and
messages in `results/SLOTS.md`. Continue with the slanted prism
and the four-channel controls on the original fixture directions.

## Three alternatives to ordinary transverse prism functions

`python -m checks.gradient_report`. Across 450 additional periodic
cell trials on a Linux EPYC 9V74 with one BLAS thread, the linear
normal addition and curl-free enrichment each passed all 50 normal
cases at one interval. Only 16 and 18 respectively passed the joint
oblique criteria. Four quadratic and eight ordinary intervals passed
the same 30 of 50 at identical unknown counts. Keep all three
experimental. See `results/GRADIENT.md` for the per-case controls
and timings. `python -m unittest checks.test_plane_prism
checks.test_gradient checks.test_prisms checks.test_prism_sparse`
passed 14 tests including nested spaces and independent full lifts.
Next score the sharp point, check air between the two surfaces,
and guard against shear in user-specified prism meshes.

## Screen tilted generators in the public prism path

Use both end normals of each matched triangle and sample the range
of slope magnitudes in the normal-incidence transfer from SHEAR.
A change from the untilted element above 0.01 adds an alert, even
when the nominal thickness test passes. Ordinary pressure and
memory checks still apply. This adds a local sensitivity test.
The study of higher-order elements did not justify changing the
released shape functions. Linux `python -m unittest checks.test_prism_api
checks.test_gradient checks.test_prism_sparse checks.test_prisms
checks.test_stacks` passed 21 tests. Compare the sharp points
and the air-filled diagnostic next.

## Check the actual sharp rim with both material and air

`python -m checks.gradient_body_report`. In 25 bicone tests
none of the three additions brought the long miter within 3 dB.
On the fine single interval the gradient choice brought the worst
in-band error from 24.359 to 16.410 dB. Another 24 tests
included matched meshes with air introduced at assembly.
This exposed a 6.7533 dB miss with no alert on a slope of 0.4,
despite an equation residual of 1.441e−14. The corresponding
air transmission solve missed by 3.6433 dB. A slope of 1 gave
0.0694 dB with the same ordinary prism formulation. Keep these
prototypes outside the package. Next test the intermediate
profile with real material, then evaluate the acute-edge warning.

## Vary the placement of rings opposite the metal ridge

`python -m checks.wedge_report --collect`. In 17 transmission
tests, projection cut the 144-side maximum from 4.519 dB to
0.20054 dB. Costs were 30.309 s and 809.6 MiB or 35.157 s
and 876.3 MiB on the Linux EPYC 9V74 shared four-core quota,
four workers. At 72 sides the maximum went up from 0.67968 to
2.5617 dB and the worst weak error exceeded 18 dB. Tighter near
integration did little there. Keep the rule for experiments
only. Check acute material edges in explicit as well as offset
geometries. Continue conical caps, real-material control cases
and full polarization rescores.

## Direct controls on the supplied noncoplanar angles

The supplied script calls the GRIM round-body module. At the base
commit that requests 12 panels per wavelength despite the script
comment mentioning 20. Requesting 12 directly repeated the supplied
co-polar fields within 2e−8 of peak. Preserve the original comparison.
`python -m checks.family_angle_report` adds 39 GHOST runs at 12,
20 and 40. Each resolves every distinct angle and applies both basis
changes for VV, HH, VH and HV. See `results/FAMILY_ANGLE.md` for all
commands. Count exact symmetry zeros separately. Next double
the reference resolution again and compare all channels on four
3-D mesh choices. Continue the intermediate miter study and cap
calculations.

## Ridge closure trials

`python -m checks.cap_report --all` rechecks the amplitudes and
rebuilds CAPS. Two intervals and a cubic tangential lift worked
well on a 72-sided bicone. The finned target lost its modeled
bevel on both of the coarsest meshes and missed the residual
limit on three finer trials. Retain every refusal. Preflight only
at 3 and 10 GHz. Next retry double precision with tighter rank
tolerance and no angular reconstruction. Review interior edge
warnings separately from algebraic residuals.

## Alert for real material wedges

Windows quick and long completed at `5826a79`, Actions run
53120572487. The earlier miter alert covers only large generated
offsets. For drawn and generated material boundaries, calculate
the smaller opening on either side of each edge of each actual
volume. A unit offset extends more than two units below 60°.
Fix this warning before looking at additional slopes. Existing
long miter warnings take precedence. `python -m unittest
checks.test_acute` passes on Linux. The pilot `edge_layer.jsonl`
has the old alerts. On its slope 0.4, prism1 standard missed
2.6626 dB and fine missed 2.8136 dB against GHOST 64 without
warning. Next use `checks.acute_replay` on preflight only and
`checks.edge_layer` on three reserved slopes. Continue integration
checks and the cap retries.

## Replay transmission and prism plans

All 40 local integration checks passed, including material
junctions, stacks, modal operators and sheets embedded in
materials. `python -m checks.edge_layer_report` rechecked all
17 corresponding preflights with unchanged dimensions. The
new warning covers the 144-side bicone error and several
accurate solves. The three other profiles are running. The
catalog check passed. Next compare estimated chord departures
to known smooth surfaces and the finer aircraft inputs. A pilot
cylinder test used the wrong axis for the analytic distance.
Use the y axis of `bodies.turned` and rerun.

## Estimate possible input curvature without changing the part

Windows run 53122311102 passed quick, long, the older wheels
and byte-exact Zig checks at `fe54735`. `python -m unittest
checks.test_chord` passes after correcting the analytic cylinder
axis. `python -m checks.chord_report` records both transverse
Hermite rules on 22 analytic cases. Midpoint RMS error for
the level 3 sphere decreased from 289.94 to 6.5552 μm, but
the predicted magnitude was too small on 1,380 edges. Keep
both rules in checks only. Next test the two estimates on
different aircraft inputs using the finer CC mesh, then
use each as a target for the same AA current mesh. Do not
change the connected faces. Continue the extra reference
resolution and FEM separator comparisons.

## Cost of tetrahedral elimination

`python -m checks.front_report --collect` verified all four
polarizations for two solutions and two field representations,
including coordinate transforms of air. On the same matrices
the largest field change stayed below 3e−15 m. The 11 new
runs reduced memory and wall time compared with the sparse
panel method. See FRONTS for each cost, physical error and the
separate timings of the shared host. The method still needs a
conforming fitted volume mesh. Continue the aircraft audit and
test spatial tensor sampling in matched prism layers. Those give
a fitted thin volume without a general tetrahedron generator.

## All-channel scores at higher reference resolution

`python -m checks.family_angle_report --high --public` compares
52 public solves with 52 meridian runs at the supplied angles.
Fine kept the 27,563 in-band samples within 0.89772 dB of P80,
yet 15 of 5,145 nonzero weak samples missed by more than 3 dB.
`python -m checks.family_change` shows two locally quiet misses
on the 2 GHz spindle at 82° azimuth and 30° elevation. The
smooth ring second-order experiment stayed within 2.5749 dB
on all nonzero samples. Test that choice without fitting on
additional geometries before recommending it. Review the
aircraft and prepare spatial prism integration.

## Separate source shape from current resolution

`python -m checks.chord_report --air` compares all 20 geometric
runs with the CC tessellations. The largest midpoint error
increased on the open-duct AA mesh. Three of four plans passed at 7 GHz.
Moving crease points on the open-duct model caused an
intersection and was refused. Keep these as experiments.
`checks.chord_fields_report` is for the subsequent full field
comparison once the plain aircraft runs are complete. The
second-order smooth-circle rule is also being checked on
reserved annular slots.

## Carry the second-order rule to rectangular slots

`python -m checks.round_change` used both circular grids and
the unmodified complex order-two formula. It reduced the
maximum on the 14 earlier groove cuts from 0.5189 to 0.41713
dB and on the seven other cuts from 0.45711 to 0.23059 dB.
Each group had no weak returns. Next check exposed profiles,
including tips, and preserve both direct answers when
providing a user option. Check the new anisotropic element
on exactly solvable physical layers in parallel.

## Integrate tensor properties at fitted prism sites

The edge element now evaluates both world-coordinate tensors at
the physical points. Retain the original scalar code. The direct
equations allow the same passivity and reality checks without
the FFT contrast restriction. `python -m unittest
checks.test_prism_laws checks.test_prisms checks.test_subcell`
checks the original path and analytic integrals, gradients and
rotation. The added change of coordinates test also passes.
`checks.transformed_layer` compares anisotropic shells with the
exact transformed PEC radius. Collect the fixed-mesh controls,
then connect fitted layers to the user input and validate again.

## Expose directional and graded complete layers on a conductor

The same JSON and Python laws now work with `prism_intervals`
on a fitted stack. Sample in world coordinates, rebuild at every
frequency and check the full sparse load before using symmetries.
The transformed short case used eight sectors, the twisted one
correctly fell back to the complete basis. See `tensor_coating.jsonl`,
repeated by `python -m checks.transformed_layer short survey 1`
and `python -m checks.transformed_layer spin survey 1` at one
worker. The latter missed 1.0709 dB at worst. The public path
always warns on tensor stacks.

Windows run 53124561369 at `eddd17b` failed just the package
module-list comparison. Added `prism_laws.py` and
`examples/gradient_layer.json` to the explicit manifest and
exercised the new example from an extracted bundle.
`python -m unittest checks.test_standalone` and 38 checks from
`checks.test_prism_inputs checks.test_prism_api checks.test_prism_laws
checks.test_prism_sparse checks.test_prisms checks.test_stacks
checks.test_grid_data checks.test_negative` passed on Linux.
Next recheck Windows, finish the mapped-shell series and carry
the circular field formula through the public verification path.

## Validate the material-edge warning on three more slopes

`python -m checks.edge_layer_report --hold` includes the nine
additional public solves and six GHOST controls. Both runs that
exceeded 1 dB had a wedge alert. Four accurate runs had that
alert too. The three quiet runs were within 1 dB. No weak
samples or misses over 3 dB in this new group. The sharper
prior rim remains the cautionary example. Next check the
double-precision ridge closure attempts and continue the
separate circular option.

## Compare fitted tensor layers with exact scattering

`python -m checks.transformed_layer_report --public` scores
the controlled interfaces, including rotation with depth
and a nonuniform magnetic response. The strongly stretched
1.5 GHz shell improved from 10.068 to 1.3844 dB in band
on the second subdivision with a single depth interval.
Doubling the depth count alone did little. The finer grid
still had up to 2.8865 dB on weak nonzero fields across
the cases. Catalog and link checks passed. Next finish
the end-to-end surface mesher runs and ring verification.

## Separate projection rounding from input generation on Windows

At `c20fc67` run 53125254237 passed 497 quick and 11 long
checks, the catalog, the audit and the library rebuild. The
older-wheel run failed in `test_separate_storage_matches_full`.
The synthetic product in `Synthetic.submatrix` goes through BLAS.
Comparing the complete panel and successive row slabs before
projection can already show differences on Linux with the older
wheels and `OPENBLAS_CORETYPE=Haswell`. Freeze the input panel
for both paths, including the smaller slabs. Keep bitwise
equality for stored entries and the original tight tolerance for
the higher precision sketches. Next check the Windows rerun.

## Make the circular estimate reversible and optional

`ring_extrapolate=true` with `smooth_rings=true` runs the
two public resolutions, preserves the direct comparisons and
checks the proposed complex correction. Limit the option to
monostatic PEC rings at direct frequencies with a positive
magnetic share. Reject unchanged resolution and large changes.
`python -m unittest checks.test_ring_change checks.test_input
checks.test_review checks.test_pair_budget` passed all 25
checks on Linux, including file round trips and recovering
both independent fields. The projection tests also passed on
both sets of Linux wheels after freezing the test matrix.
Next run `checks.ring_cut` on the weak examples and more
general sharp profiles and compare against GHOST.

## Retest collapsed prisms after the residual refusals

`python -m checks.cap_report --double` adds the four retry runs
with double precision, tighter compression and direct angular
sampling. All solved. The fine bicone had a maximum 0.7015 dB
in band against GHOST. The deepest rocket case differed from
the fine surface result by 2.6813 dB and the survey result by
4.4148 dB in band. Both the bicone and deep rocket still raised
a residual warning. Leave the collapsed basis experimental and
use the explicit physical surface for beveled user geometry.
Next check the end-to-end tensor controls and round estimates.

## Fitted tensor layers through the Python API

`python -m checks.transformed_layer_report --public --extra`
compares all six spatial laws on standard meshes with a
single interval. All in-band errors were below 1.18 dB.
One weak sample on the long stretch still missed 3 dB at
standard quality. Next compare two intervals with further
surface refinement, and check whether angular changes and
motion from the drawn geometry help identify unstable looks.

## Measure local geometric sensitivity before enabling an advisory

`python -m checks.lobe_motion_report` replays several geometric
motion and angular window rules. On PRIME AA to date, the existing
angular test missed 25 in band and 4 weak errors above 3 dB. A
full-period local amplitude difference times the observed two-way
phase displacement on either grid, combined with the existing rules,
missed none, at 1,317 warnings on accurate main returns. Keep it
separate to make this cost explicit. Freeze the choice for the paged,
assembly and reserved oblique tests. Index and links verified.
Windows runs 53126319312 and 53126416635 passed, including the
older-wheel projection test. The second ran 501 quick and 11 long
checks, the rebuild, archived score checks and 57 compatibility tests.
Next wire the advisory into surface solves and review both grids.

## Expose geometry sensitivity per direction

Surface runs now report `geometry_sensitivity` for each directly
solved grid. `python -m fullwave.review output.grim --motion --csv
sensitivity.csv` recovers the final and optional first amplitudes,
geometric indicators and masks from the archive. Strict mode
refuses an alerted case. The existing measured mesh changes
remain available without this test. Run `python -m unittest
checks.test_frequency checks.test_preflight checks.test_pair_budget
checks.test_ring_change checks.test_motion checks.test_review
checks.test_checkpoint checks.test_power`. All 50 passed on
Linux, as did the separate standalone and agreement checks.
`python -m checks.lobe_motion_report` compared all masks to
the independent offline implementation. Restarted the tensor
depth batch after an import during a source edit. Next check
the queued public controls, the Windows workflow and the larger
resin aircraft with the fixed rule.

## Separate depth error from surface error on the mapped shells

`python -m checks.transformed_layer_report --public --extra
--depth-check` covers three further mesh comparisons and plans
for all six profiles. For the long stretch, increasing the
standard depth count to two raised the weak maximum from
3.0436 to 3.0510 dB. Fine with one interval reached 2.8682 dB.
The in-band maximum did not decrease. Do not rely on a depth
test alone. Next continue the nested symmetric factor trial,
finish the public circular cases and score the paged aircraft.

## Return to the weak can and spindle samples through the public API

`python -m checks.ring_cut_report --pilot` checks both direct grids
and the returned fields. All nonzero comparisons on the 2 GHz can
and spindle were within 3 dB after correction, including weak samples.
The eight additional cases are waiting for independent controls.
Repeating the first four runs will also check for changes after the
separate motion diagnostic. Windows 53127818877 passed 505 quick,
11 long and 57 older-wheel tests plus reproducibility and archives.
Next score the completed paged aircraft and the nested sector trials.

## Paged verification and the next aircraft test

`python -m checks.prime_audit_report --paged --collect --check`,
`python -m checks.uncertainty_report angular --paged` and
`python -m checks.lobe_motion_report --paged` check the field
records of the 10.25 GHz resin aircraft. The reciprocal disk run
completed in 2,965.04 s at 2,577.8 MiB on the Linux EPYC with
four workers and other jobs. The fine grid missed ten looks in
band and two below by over 3 dB versus the published calculation.
The new rule still misses 6.5° VV by 4.4203 dB and warns on
18 accurate main returns. It catches both weak errors. Next
separate CAD and solver mesh changes and check the nested
preconditioner against the complete retained matrix.

## Repeated fields after the new sensitivity check

Recovered the surviving physical sweeps after workspace refresh.
`python -m checks.ring_cut_report --pilot --repeat` checks all three
complex fields on the first four public runs against fresh solves.
All values agreed exactly. The can, spindle and cone gained one
alert each. The ogive has none on either run. Times, CPU model,
peak process memory and controls are in `results/RING_CUT.md`.
Next check the six nested trials, then tighten their rank limits.

## Nested inverse on a physical loaded sector

`python -m unittest checks.test_nested_inverse`, `python -m
checks.nested_report --extra` and `python -m checks.catalog --check`.
The twelve Linux trials are in `results/NESTED.md`. The tighter
Gram method at 0.002 used 234.853 MB of factors on the 4 GHz sector
and met both independent checks. It took 31.111 s wall, 28.821 s CPU
at 1,288.6 MiB peak with one EPYC worker and concurrent work. Maximum
weak contribution change 0.001615 dB. Prefix truncation needed only
21.680 CPU s and 1,192.0 MiB. Keep the nested inverse experimental.
Next compare user-ordered overlapping materials against explicit
interfaces, including air cuts and variable materials.

## Give overlapping closed blocks an explicit material order

Added `options.solid_order`, from lowest to highest priority, for
individually closed solids only. The general default still refuses
conflicting occupants. Canonicalize before cutting, use one winding
test per connected uncut patch, recheck apparent shared faces at a
smaller offset, validate vertex fans, closed interfaces and volumes.
`python -m checks.ordered_solids example` writes the standalone
example. `python -m unittest checks.test_solids checks.test_standalone
checks.test_contacts checks.test_regions` passed on Linux. Repeated the
new solid and nested inverse tests with the older dependency set.
Next remove shielded cavities before assigning currents and finish
the separate lattice and layered sphere controls.

## Sealed pockets in an ordered model

`python -m unittest checks.test_solids -v` passes. Preserve known
directions even where air is a bounded region. Retain the physical
volume ledger, exclude entire components behind closed outward PEC
shells, then orient exposed PEC uniformly. The shell with an insert
crossing a sealed cavity gives the same complex fields as the bare
exterior. An open bore still exposes the isolated dielectric inside
it. Next investigate the rejected directional post. The sampled
column rule reached the volume tolerance at different transverse
orders for neighboring materials. Replace that sampling with direct
integration and retain the original comparison.

## Integrate the volume of every cut cell

The ordered directional post failed because one neighboring volume
needed more transverse rays than the other. The 4 by 4 and 16 by 16
rules can miss entire partial cells. Replaced adaptive sampling by
signed vertical flux on clipped planar polygons. Compare the sum with
each material's enclosed volume and check the PEC exterior. Keep the
sampled method in `checks/cell_samples.py`. Reproduced both libraries
with Zig using `python native/build.py --install` followed by
`python native/build.py`. Linux 67c4a0213a1af4fc735d7ce412d206220c5f79569e702b932d1c079e8a326f22
and Windows 1ccde4e0cfd612334c4854e272284b31f49f5b3a50ce71de5d155eb307919b6e.
`python -m checks.clip_report` gives all 24 fresh process trials.
No analytic comparison exceeded 7.11e−15 absolute cell error. The
sphere tessellation took a median 0.04263 s at 67.7 MiB on one
EPYC worker under load, with a 6.1544e−15 relative volume discrepancy.
All 49 tests in checks.test_cells, test_volume, test_grid_data,
test_subcell, test_hybrid, test_sheet_cells and test_solids passed.
Windows passed at 2fe335d (53130174259). Next run the new kernel
on older virtual processors and against exact exterior fields.

## New cell kernel on processors without AVX2

Reran `checks.portable_cpu` with the bb5cee9 library and added an
inclined tetrahedron with analytic cell fractions. `python -m
checks.portable_report` regenerated `results/PORTABLE.md`. Native
and emulated Nehalem, Sandy Bridge and Haswell all had maximum
fraction error 8.327e−16. The largest relative change in scattered
field was 3.14e−16. The matrix and field tests passed. Next check
the end-to-end tensor sweep and profile volume iteration.

## Recheck full tensors with the clipped geometry

`python -m checks.flux_report --recompute` rescored all 28 cases
and regenerated the virtual radial controls independently of the
stored complex fields. `results/FLUX_FIELDS.md` includes every weak
return and zero group. The highest standard discrepancy through the
cutoff is 0.55593 dB. One weak group reaches 1.4714 dB at ka = 1.71,
dropping to 0.76852 dB on fine. Mapped air still has measurable
leakage. GitHub Windows at bb5cee9, run 53131209875, passed 522 quick,
11 long, 57 older-dependency tests, archives and both binary checks.
Next verify the pruned FFT and finish the aircraft geometry replay.

## Isolate input and fitted shapes on the Austin aircraft

`python -m checks.airframe_report --check` validated all twelve
field sweeps and the eight geometry controls. Compare the 7 GHz
resin body at fixed connectivity. Changing only the projection
surface reduced the worst in-band error from 4.0836 to 1.7731 dB.
The weak HH return at 36.5° still missed by 24.81054 dB and
remeshing the fine source separately left 15.3344 dB. The closed
metal shape got worse, from 5.6706 to 16.1205 dB worst through
the cutoff. `results/AIRFRAME.md` and `results/air_exceptions.csv`
give the complete record. Next separate tangent and crease changes,
and finish testing the pruned transform on full volume solves.

## Skip zero FFT rows and fuse the Green tensor products

`python -m checks.fft_report --release` compares the historical
volume operator, repeated products and full solves. Across the
paired grids, the x-first product used 0.5099 times the original
CPU at the median. The second trial with blocked variants confirmed
the choice. The six packaged solves changed at most 3.075e−15 of
peak from the original implementation. Contention dominated some
wall times and complete solves did not consistently improve.
See `results/FFT.md` for the error at each grid and every command.

The focused spectrum and volume suite passed 37 tests. Both Zig
binaries reproduced byte for byte, the bundle built, and offline
checks passed. `python -m checks.portable_report` now includes
the magnetic and electric Fourier product under QEMU. The largest
relative discrepancy was 2.07e−16 including the native host.
Next test discrete volume symmetries on off-center and directional
targets and finish the ordered materials control.

## Reuse equivalent directions of a discrete volume

Windows run 53133394650 on `1d99f87` passed 526 quick tests,
11 long tests, 57 older-wheel tests and both binary rebuilds.
The Linux older NumPy and SciPy volume tests passed 43 cases.

For a monostatic volume check all signed axis permutations against
the actual occupied cells and both material tensors. Reconstruct
the complete complex matrix including phase. Additional checked
directions can force a direct solve. See `python -m checks.volume_orbit_report`.
With symmetry alone the six sweeps changed by at most 1.616e−14
of peak. Combining with angular sampling reduced 580 directions
through the poles to 17 including checks. The worst weak change in
the combined runs was 0.00010082 dB. The graded rotated tensor
disabled every nonidentity symmetry. The focused 32-test suite
passed, including a false-symmetry injection. Repacked the standalone
build and added volume symmetry and FFT tests to the Windows older
wheel check. Next inspect all 224 strip compression trials and test
pulse Galerkin integration in the volume solver.

## Inspect individual strip compression and loss of orthogonality

`python -m checks.strip_report` verifies all 224 rectangular
replays at 4 GHz. Gram factors saved storage but exceeded the
ordinary CPU time on the selected direct strips of both the metal
and loaded body. A signed sketch had smaller apparent time and
little storage change. Even a rejected method with the same
fallback appeared faster, so retain the existing method pending
full trials. Check projection orthogonality separately.

The two initial profile commands archived panel inputs in the paths
intended for the fields because argparse allowed an abbreviation
of --save-panels. Both kept the original comparison scores. There
are no stored cross terms for those rows. Disabled abbreviation
and queued independent full-field repeats for ordinary, Gram and
sketch methods. Next finish the volume integration comparison and
the ordered material, shape and tip controls.

## Test geometry warnings on complete sweeps

`python -m checks.displacement_report --full --collect`. All four
resistive sheets at standard settings stayed within 1.733 dB of
their fine controls through the cutoff, but one weak return on
the crease moved 7.062 dB. The geometry alarm missed 44 in-band
errors above 3 dB on the light crease mesh. Even exact agreement of
the shape samples would not settle current resolution. The next
check solves on all input triangles and measures local retries.

## Average source and test cubes and check energy against the series

`python -m checks.pulse_report` checks singular cubature at 120
ordered displacements and all four channels in 40 coarse runs.
The largest tensor change at order eight from order sixteen was
1.594e−12. The two-cell Galerkin rule almost eliminated the power
imbalance on a magnetic sphere but worsened some deep minima.
The dielectric case with real relative permittivity 3.75 at ka 1.48
still missed by 22.624 dB with a measured relative power defect
of 1.7e−8. Keep the shipped collocation rule pending the standard
and fine grids. Windows job 164537844968 at `e0abbbe` passed 533
quick, 11 long and 68 older-wheel tests plus both builds. Next
measure the memory and CPU cost of reflecting the Fourier tensor
from a single octant.

## Test stability separately from the measured matrix error

`python -m checks.strip_stability_report` checks 224 more trials
on the same physical inputs, with one BLAS worker. Two passes of
orthogonalization reduced the direct impedance Gram defect from
0.02294 to 3.138e−7. The worst shortened-product error stayed at
0.014768. A final QR or a spectral rotation did not give a
consistent storage and CPU improvement either. Keep the existing
projection. Single-worker CPU looked unusually low compared with
the previous four-worker experiment, so compare BLAS thread settings
on complete jobs before the next large sweep.

## Check the field effect of local geometry control

`python -m checks.geometry_report --collect` completed 28 runs,
including a fine double solve on all 8,000 original triangles per
sheet. The worst weak standard crease return changed by 2.4908 dB
against this reference. A 0.012 radian target reduced that to
2.1688 dB. In survey mode on the beads, improving the shape to
0.02 radians cut the worst in-band difference from 5.4469 to
3.2960 dB while the worst weak difference went from 9.5048 to
19.2263 dB. Pinning input vertices improved some and hurt others.
Keep geometry_tolerance optional. Next finish the octant checks
and count a repeated sector beyond the full coating mesh guard.

## Count a physical coating beyond the mesh guard

`python -m checks.layer_capacity_report` uses actual sector meshing
at 3, 4, 6, 8 and 10 GHz. On the completed plans the count before
ridge caps was 1.413% and 1.277% low. The 10 GHz survey count is
2,040,588 before caps. The nominal paging forecast is 49.141 GB
minimum active RAM, 317.260 GB disk and 95.910 hours on four
workers. Smaller leaves give a RAM minimum as low as 13.154 GB,
so this is no proof of a hardware impossibility. The mesh guard
remains in force and a physical field at this frequency is untested.
Next finish the complete Fourier replays and port checks.

## Retain only one octant of the Fourier operator

`python -m checks.octant_report --release` compares the full
operator, two prototypes and both shipped kernels' shared source.
On 18 paired release trials setup took 1.7409 versus 7.6248 CPU
seconds, with a median product ratio of 0.9706 and a worst ratio
of 1.4363. Keep the reflection method for its storage benefit.
All six packaged solves agreed with the complete spectrum to
3.136e−15 of peak. On the 32-cell radial case RSS fell from
209.2 to 179.3 MiB. The volume plan includes FFT shape and spectrum
size. Linux passed 53 focused tests and six tests with the older
NumPy and SciPy pair. `python -m checks.portable_report` covers
the native processor and three QEMU CPU profiles, with relative
Fourier product discrepancies below 4e−16 under emulation. Rebuilt
both libraries twice using Zig. Catalog, bundle and offline audit
passed. Next close the overlap controls and test internal wavelength
selection for volume materials.

## Score explicit overlapping solids on full cuts

`python -m checks.ordered_report` compares the ordered geometry
with five independent partitions of space and a layered PEC sphere
series. Worst standard discrepancies through the reference cutoff
were 0.035434 dB for the isotropic boxes, 0.33315 dB with principal
values and 0.12925 dB for the sphere. Each finite sample including
weaker returns met 1 dB. Keep the initial directional refusal and
the successful repeat using clipped cell volumes. Windows started
run 53138217959 at `8c33384`. Next decide the volume wavelength
policy after the fine pulse and resolution runs.

## Repeat cell testing at standard and fine resolutions

`python -m checks.pulse_report --normal --fine` adds 30 standard
and 18 fine trials. In the denser dielectric at k₀a = 2.73 the
center rule reached 2.0771 dB on the fine pair, with 9.4766 dB
below the floor. The pulse rule gave 2.6398 and 8.9502 dB.
Keep center testing. Pin the original two grid counts in the
trial driver for replay after changes to automatic selection.
Git transport briefly lost authentication, then accepted the
previous push. The remote and local commits matched. Next close
the internal resolution trials and review the point comparisons.

## Resolve tied closest faces in the conductor coupling

Windows job 164549817878 at `8c33384` passed 535 quick, 11 long,
archive validation and both rebuilds. On the older wheels the
separated reciprocity check found three cut cells instead of zero.
Reproduced with the continuation of the y face of a box. An equal
closest point on the x face gave a perpendicular normal and no
false cuts. Use the winding number for ambiguous projections
inside the box, including Gauss points near neighboring sheets.
Retain the original assertion. Added both triangle orders, a
second disconnected body and a concave corner. Both Linux
wheel sets passed all 13 checks with `python -m unittest
checks.test_hybrid checks.test_sheet_cells`. Next confirm the
repair on Windows and score the independent point comparisons.

## Challenge the tip and circular choices on separate profiles

`python -m checks.point_report --collect` and `python -m
checks.ring_cut_report --repeat` use ten GHOST meridians, with
eight PEC shapes held apart from choosing the order of the smooth
correction. Default co-polar errors reached 1.4207 dB in band and
4.8749 dB below the cutoff. Grading the triangular tips resolved
the weak cone but worsened the flare in band. With circular sections,
extrapolation reduced the largest errors on the eight PEC shapes
to 0.2029 and 0.51247 dB. Keep both physical choices explicit.
Windows job for `9995bb7` is running. Next review the repeated
electrical sizing runs and finish the Bempp comparison.

## Size volume cells for the internal wavelength

Windows run 53139347759 at `9995bb7` passed 537 quick, 11 long
and 72 older-wheel tests, archive checks and the byte comparisons.
`python -m checks.electrical_report --finer` compares 25 pairs
of direct grids with exact complex fields. In the dense sphere
the worst in-band / weak dB differences at the old minimum were
4.8509 / 11.079. The internal target of 20 gave 1.0007 / 4.4574.
At 24 the maxima were 0.61651 / 2.9919. All five examples then
met 1 dB in band. Select 24 for standard and 32 for fine despite
the extra time and memory. Plan from spectral norms, including
linear knots within the actual material and frequency tables.
For callables and NPZ laws, disclose missing inputs and check
the sampled wavelength. Leave explicit cell counts available.
The focused Linux volume and input checks passed, including
eight new wavelength tests. Next score the same automatic policy
on five reserved materials and test shorter recurrences against
the measured operator and iteration costs.

## Distinguish returned fields from both direct grids

`python -m fullwave.review output.grim --correction --csv change.csv`
compares the output with the direct fine grid alone. Recover it
using the actual scale and complex difference. A scale of zero
means no change there. When extrapolation uses the coarse field
include its warnings in strict refusal. In `python -m
checks.extrapolation_review` every component of the returned and
fine fields round-tripped on 25 inputs. An additional warning
based on the change to the delivered value added 1,297 flags and
no new misses over 3 dB on the first 20 cases. Retain a separate
review. All 33 focused checks, catalog, audit and bundle passed.
Next measure short-recurrence memory and convergence, including
situations where an indefinite bilinear reaction can vanish.

## Compare six volume iterations on the same discretization

`python -m checks.krylov_report cocg cocr bicgstab gm12 gm20`
recomputed the scores on 72 profiles. GMRES, COCG and COCR used
860, 827 and 809 system products. On this shared four-core host
the median COCR CPU ratio was 0.979 and peak RSS ratio 0.953.
All raw complex fields and smooth references are in
`results/krylov_*.jsonl`. Check the per-case table for absolute
errors, peak memory and times. A shorter restart lost on product
count. Next stress the transpose reaction in nearly dual media,
larger grids and higher contrast. Implement a guarded compact
choice if the residuals survive the checks. Windows run
53140258476 at `3219a9e` passed 545 quick, 11 long and 72
compatibility tests. Linux catalog and JSON checks passed.

## Test the automatic wavelength rule on reserved media

`python -m checks.electrical_report --release` scored all ten
materials and `python -m checks.extrapolation_review --release`
checked 6,720 returned complex samples and corresponding direct
solutions. For the five reserved media the worst through −40 dB
was 0.90193 dB on the low-loss sphere. The largest weaker error
was 2.2008 dB for the magnetic sphere. No finite sample escaped
3 dB in these ten automatic jobs. The dense sphere still came
within 0.009 dB of the weak limit. Do not transfer these results
to arbitrary shapes. A separately tested high-contrast case has
large errors on a fixed coarse grid. Next compare it with
automatic sizing and a separate surface calculation. Windows run
53140649825 at `5e9bc9f` passed 547 quick, 11 long and 72
compatibility tests.

## Guard compact iteration and forecast volume work

Added `volume_iteration`. The usual attempt uses GMRES(30).
A pure volume can retry with guarded COCR. A tight budget
selects COCR first, reserving a GMRES(12) backup. Hybrid
models always use a GMRES basis. Check independent Euclidean
residuals before accepting any column. `python -m
checks.krylov_stress_report --release` found 522 products
instead of 955 on seven problems. The largest paired model
saved 91.8 MiB of peak RSS. Despite agreement to better than
0.00036 dB, an under-resolved high-contrast sphere missed by
23.811 dB and raised warnings.

`python -m checks.iteration_budget --release` compared the
original and revised preflight estimates. Fitting only the
first 25 iteration counts reduced the worst factor in CPU
time for five additional media from 2.51 to 1.73. Shared
host wall time was still off by up to a factor of 4.1. See
the report for processor, memory, timing and field error.
A test input exceeded the contrast guard and was corrected
to compare two accepted plans. The original 545-test process
had loaded the old package list before `recurrence.py` was
created and failed that one assertion. A fresh run passed 38
focused checks including the packaged install, both retries,
the memory guard and a dual cube at breakdown. Catalog, audit
and bundle passed. Full Linux repeat in progress. Next score
the automatic high-contrast case on all samples and compare
the independently assembled operators.

## Revisit the lower electrical-size guard

`python -m checks.loop_report` rescored 16 public runs near
the guard and 56 fixed-mesh runs extending far below it. On the
480-current polyhedron at k₀a = 2e−8 the electric equation missed
by 67.54 dB. Simply projecting the assembled matrix into a scaled
loop and tree basis still missed by 31.685 dB. Splitting the
potentials before scaling and using expm1 on loop excitation
and radiation kept the maximum below 0.300 dB through the
floor and 0.309 dB below. Keep the ordinary limits on impedance
and transmission. The loaded sphere missed a weak sample by
6.8882 dB near the present guard. See `results/LONG_WAVE.md`
for grids, timing and memory. Next integrate the stable dense
electric solve with budget and residual guards and challenge
its topology on open or joined metal surfaces.

## Detect homogeneous isotropic tensor inputs exactly

`python -m checks.high_contrast_report` found 12 samples over
3 dB after extrapolating grids of 44 and 71 cells across the
high-contrast sphere. The worst returned error was 8.8754 dB.
The direct finer grid was closer at 4.7862 dB. The linear
residual was below 2e−7, but refinement flagged every miss.
Use the transmission surface solver if all tensor properties
are exactly scalar and constant at every supplied knot. Keep
actual spatial and directional laws, callables, NPZ arrays and
explicit volume or prism choices on their requested paths.
The automatic scalar reduction reproduced all complex fields
of the explicit scalar control. Its maximum error was 0.70759
dB. CPU time was 11.30 s with 254.2 MiB, against 551.80 s
and 1,081.7 MiB for the automatic volume grids on the same
shared EPYC 9V74 with one worker. `python -m
checks.iteration_budget --contrast --release` checked the
later forecast against the expensive problem.

All 36 focused Linux tests passed. Windows run 53142649551
at `46645c2` passed 556 quick, 11 long, 72 compatibility and
the native rebuild. Next integrate the loop and tree system
and compare open, closed and multiply connected currents.

## Low-frequency PEC release

Integrated the split-potential loop and spanning forest solve with the
planner, validation, power and interior tests. The automatic choice
applies below k₀D = 0.001 to bare electric currents, down to 1e−10.
The full solver still refuses unscaled or loaded surface operators
below the original limit. `python -m checks.loop_report --release`
recomputed nine public cases from the saved phasors and independent
series. At k₀a = 2e−8 with automatic resolution the largest error
was 0.073504 dB in band and 0.076185 dB below. The optical power test
lost precision. A distinct check from current moments matched integrated
radiation to 5.909e−11 relative. Keep both results visible.

The preceding Linux quick run passed 556 tests and Windows run
53143932661 at `4ab914e` passed 561 quick, 11 long and 72 compatibility
tests. All 12 focused loop and power tests, the expanded compatibility
group before the last moment test, the bundle build, archive audit
and catalog checks passed here. Next evaluate the independent Bempp
comparison and the block coordinate trials.

## Fix the BLAS scheduling experiment before collecting timings

Preflighted `python -m checks.blas_runs metal 1 --plan` and its
skin counterpart at one BLAS worker. The two 3 GHz plans have
44,748 and 49,536 currents. Repeat each end to end with four
native workers and one, two and four BLAS workers. Alternate
orders three times, record involuntary and voluntary switches,
separate CPU and wall time and check saved phasors on the same
mesh with `python -m checks.blas_report`. Keep these full runs
separate from the large coordinate trials. Windows testing of
`c67cba0` is running. Next score the Bempp controls.

## Compare with an external three-dimensional assembly

`python -m checks.bem_report --collect` recovered 20 Bempp-cl
solutions and 30 FULL_WAVE pairs of cuts on the same inputs.
The [standalone report](results/BEMPP.md) includes CPU, RAM,
timing, residual and error. For a skew brick of dielectric and
magnetic material the 2,304-current high-rule result differed
by at most 0.004742 dB in band and 0.012584 dB below from the
same Bempp mesh. On the 544-current folded sheet the largest
bistatic difference was 0.0000652 dB. On separate grids the
fine solve with 5,591 currents missed HH at (112°, 23°) by
3.2144 dB, with no warning. The external mesh sequence itself
moved by up to 4.2412 dB. Verify edge convergence before using
that one sample as a reference. No third-party sources enter
the bundle. The optional external library is MIT-licensed.

Next compare graded and ungraded rims with separate assemblies.
The production sweep trials with alternate panel partitions and
Gram coordinates are running independently.

## Separate free-edge resolution and integration on the folded sheet

Windows run 53145147302 at `c67cba0` passed 569 quick, 11 long and
94 compatibility checks, the archived score and catalog checks and
the Zig rebuild of both platforms. No assembly source has changed
since then.

`python -m checks.fold_grid fw 4/uniform/1 8/uniform/1 8/rim/1`
repeated the fixed folded-sheet fields to within 1.3e−16 m in
the uniform cases. Change only the distribution of divisions toward
the four free edges. Compare the same triangles in Bempp and the
high integration rule with `python -m checks.fold_grid_report`.
Keep the external n = 8 uniform rerun as a test of ordering too.
The orientation and connectivity match, yet fourth-degree Bempp
fields changed by 5.5632e−7 of peak and 0.000042371 dB in band.
Do not require identical arrays from different quadrature orderings.

Next finish the single-worker graded references, monitor the full
coordinate trials and profile a change to range projection.

## Measure real row bases before changing complex range compression

The earlier `checks.compression_profile` shows most of the
single-thread range cost in the two complex BLAS products.
Use the same rank and storage cutoffs on a real range shared
between both parts of each complex column. Also test removing
a traveling phase and fitting an empirical phase per row.
Rebuild the sector on the current mesh. Measure projection alone,
full compression including dense fallback, factorization, complex
response, residual and memory. Do not infer a net gain from one
product. The first smoke sequence passed with `python -m
checks.real_range` using `prepare --ghz .41`, `blocks --ghz .41
--cases 0` and `factor --ghz .41 --leaf 32 --batch 16`.
Run both 2 and 3 GHz at one worker after the graded folded-sheet
experiment. The full sweeps with different processor partitions
are still running on the main queue.

## Resolve bounded material files before committing a volume grid

On a translated sphere with a uniform NPZ permittivity the old
automatic path planned 19 and 31 cells and missed 136 nonzero
samples by more than 3 dB, all flagged. The normalized power
violation was only 0.000728. The [new sizing and routing
trial](results/GRID_WAVES.md) shows the exact uniform path at
0.708 dB worst, 10.25 CPU s and 254.1 MiB against the old
13.139 dB, 101.76 CPU s and 201.1 MiB. One core of EPYC 9V74.
Commands, elapsed times, null leakage and the miss list are in
that report. Keep both paths reproducible.

Read the admitted automatic bulk arrays, test uniformity exactly,
check full support before dropping a bounded law, and bound
trilinear interpolation by its supporting knot norms. A disjoint
constant one-axis profile could previously pass as a scalar even
when the body lay completely outside its interpolation range.
Reject it. Keep header-only admission for explicit cell counts.
The 37 tests in `checks.test_grid_waves`, `checks.test_homogeneous`,
`checks.test_wavelength`, `checks.test_grid_data` and
`checks.test_subcell` passed here, along with the catalog, audit
and portable zip check. Prior Windows run on `c67cba0` passed
quick, long, compatibility and both build checks. Run the six
remaining radial, warped and graded NPZ fields after real-basis
trials. Continue the graded Bempp sheet and main sweeps.

## Compare loop coordinates for resistive sheets

Extend the small-body investigation to resistive sheets. Use the
sheet-current jump to reduce the air sphere series with the Riccati
Wronskian. The PEC limit and the independent radial determinant
agree in the overlap (`checks.loaded_report_low.check_series`).
Run `python -m checks.loaded_loops NAME KA METHOD` for each
combination in `checks/loaded_report_low.py` on one worker. Measure
impedance-aware tree construction with and without reordering
incident halves and compare to a dense SVD that isolates the
loaded currents. Retain every complex field. No production change
yet. Continue the main sweep, the folded sheet and Windows tests.

## Stabilize dissipative sheets at small electrical size

The [five-basis pilot](results/SHEET_LIMIT.md) measured a relative
field change as large as 0.00565 after ordinary loop scaling against
the SVD control on the same panels. A minimum-weight forest left
a 0.0009004 change on a drum with a fin. Prioritizing the least
loaded junction half as well brought the maximum over all cases
to 5.931e−13. See the report for all CPU, time, memory and error
columns. In the first draft of the sphere score I compared row-order
raw matrices with channel-order fields. Reordering VV, VH, HV, HH
to VV, HH, VH, HV brought the worst error on the 480-current
control to 0.299 dB above the floor and 0.433 dB below. Added an
assertion on normalized complex error. The solver already returned
the correct order.

Use the weighted cycles for scalar sheets in air with R ≥ 0.1 |Z|.
Keep their local mass separate from the scalar and vector potentials,
preserve exact cancellation on the PEC subgraph and use the same
scaling on excitation and reception. Compare heating from both
current columns with optical absorption on power checks.
`python -m unittest checks.test_resistive_loops` passed seven
tests including the three-way contact, a CSV crossing zero and
a complex passive load. The Windows job on `22b923f` passed
578 quick, 11 long and 103 compatibility tests. The production
sphere sweeps in `checks.sheet_charges` are running on Linux.
Revisit mixed returns and their alerts before final acceptance.

## Separate algebraic stability from loss of input symmetry

The Windows quick, long and compatibility tests passed at `bcd43fa`.
[Production sheet controls](results/SHEET_CHARGES.md) account for
all channels and nonzero samples. All four standard settings stayed
within 0.105 dB of the analytic sphere. The coarse sweeps missed
98 samples below the floor and none above it by more than 3 dB.
All large errors occur at HH azimuth offsets of 90 degrees where
the leading isotropic dipole gives zero. Tiny power and matrix
residuals can coexist with a 146.2 dB error. The signed CSV and
JSON retain the details.

Test a group average on the original labeled geometry in
`checks.cycle_sweeps`. At fixed factors, rotate the incident and
receive look and polarization together then restore the translation
phase. Compare identity, three axis cycles, the twelve proper
cyclic signed permutations and all twenty-four. Use timings, weak
errors, absolute leakage at true nulls, and the warning sensitivity
in `checks.cycle_sweeps_report` to decide on a correction.

## Restore cyclic coordinate symmetry lost during sheet remeshing

[Orientation comparisons](results/AXIS_CYCLE.md) found that the
three axis cycles are enough to bring the worst weak error below
0.228 dB on the seven selected coarse grids. Including 12 or 24
orientations bought little. Implement the order-three average only
on scalar free sheets in air within the stabilized range. Require a
bijective rotation of all vertices and labeled faces of the input
and a failed match on the generated mesh. Put the three incident
states through one LU and preserve phase even away from the
working origin. Use the same averaging for far fields, power and
current checks. Record large changes and raise an alert.

`python -m unittest checks.test_axis_cycle` passed four focused
tests on Linux. Windows run on `bcd43fa` completed 585 quick,
11 long and 110 compatibility tests. Repeat the full production
sheet grid with `checks.sheet_charges --release --ordinary`.
The uncorrected series remains reproducible through the original
commands. Continue the 6 GHz cost experiment and external grid
refinement.

## Rerun the public sweep with automatic selection

`python -m checks.cycle_fields_report` rechecked the sixteen
[production sheet trials](results/CYCLE_FIELDS.md) against an
independently generated higher-order sphere series. The three
rotated states were used only on the twelve custom coarse meshes.
The largest error was 0.22693 dB through the floor and 0.22761 dB
below. The 98 weak misses in the original stabilized runs dropped
to zero. These are development cases. All file links, index and
CSV and JSON structures checked.

The 6 GHz metal queue is comparing the third full sweep. Its
second configuration saved compression time but increased overall
elapsed time. Continue with direct measurement of the matrix products
used to join tree nodes on the saved physical sector.

## Fix the standalone module manifest

The Windows job on `2f2dd36` passed the long checks and caught
a missing `axis_cycle.py` in the ZIP in the quick set. I added
the file to the explicit list, scanned local imports before
archive publication (including delayed imports), and added a
failure test with a module missing. Run a real resistive sheet
in the extracted directory as well as the exact metal and magnetic
sphere checks. Those packaged calculations passed locally. Repeat
`python -m unittest checks.test_standalone` on Windows as part of
the quick set and recheck both reproducible library builds.

## Resolve the external folded-sheet discrepancy

The [fold study](results/FOLD_GRID.md) includes the exact commands
and both cuts from each solver. The high integration orders on
the same triangles agreed, but the earlier mesh sequence from
the external calculation changed the magnitude at 112° by several
dB. Grade toward all free rims in both programs. The finer
independent integration changed the largest bistatic difference
with the public fine mesh from 3.2144 to 0.081583 dB. A further
change of discretization in FULL_WAVE moved that comparison to
0.20769 dB. Keep the initial results and do not use either final
grid as truth. The report catalog and the extracted distribution
checks passed on Linux. Next use the saved loaded sector to
separate product cost from other factor work. The main queue
continues the repeated 6 GHz sweep comparisons.

## Measure products inside the physical factor

[Product attribution](results/PRODUCT_TILES.md) includes the
repeat command, hardware, memory and full-row residual for the
saved 4 GHz loaded sector. Multiplication and updates used
42.111 of 74.943 CPU seconds. In particular the triangular
updates matter as much as the visible symmetric joins. Test
reduction slices as well as square output tiling. Keep a
separate guarded experiment on reflecting the nominally
symmetric part of a join. Check strided inputs, offsets,
both precisions, stop checks and the three-real-product
identity with `python -m unittest checks.test_product_tiles`.
Run the variants with the same full-row check next.

## Windows retest and small material pilot in progress

Windows run 53152011056 on `c266575` passed 590 quick tests, 11
long tests, 114 older-wheel checks, the control audit and the two
Zig builds. Obtain the counts with `gh run view 53152011056 --log`.
The later product test cases are in the next run.

Investigate low-frequency homogeneous transmission. Separating the
potentials protects the current basis but leaves amplified errors in
the static part of the curl. The prototype runs `python -m checks.dual_trial`
on a fixed sphere. For a closed genus-zero regional boundary and
divergence-free source and test traces the magnetostatic curl
reaction vanishes. Compare subtraction after integration with
analytic removal before integration, and keep the physical curl for
all terms that involve a tree current. The local library trial uses
a separate build while the production performance queue continues.

## Test real and phase-adjusted range compression

[Range results](results/REAL_RANGE.md) include repeated rectangles
and 24 independent sector processes against the full double matrix.
The plane phase at 3 GHz saved projection work but increased both
ranks and storage. At 2 GHz even the total CPU effect had the
opposite sign. Keep the complex search. Checked all sector
responses, entries and residuals from the archived records, then
released the two dense scratch matrices. The 6 GHz metal trials
finished. Continue with impedance and check the low-frequency
transmission prototypes against the series.

## Separate transmission breakdown mechanisms

[The 35 comparisons](results/COUPLED_LIMIT.md) keep all complex
fields. A direct LU with ordinary coefficients missed a sphere
by 56.92 dB with 960 unknowns at k₀a = 2e−8. Protect charge and
excitation but leave the static curl unchanged and the maximum
is 1.718 dB. Remove the static cross coupling only between loops
and it is 0.299 dB. At the smallest size the difference of two
rounded curls no longer scales correctly. The native experiment
therefore integrates the analytic remainder. Continue with a
separate compilation to check ordinary kernel cost and with
exterior, buried, junction and layered tests.

## Score the full spatial-material archive

Checked both planners against continuous radial, transformed and
graded sphere references. [Fields and times](results/GRID_WAVES.md)
include trilinear interpolation and the original surface geometry.
Among finite returns the automatic runs for these three laws have
no misses over 1 dB, including weak samples. For the radial law
and transformation the largest weak error grew with a denser grid.
Keep the warning for sampling. Rebuilt the complete report, opened
all raw records and checked the catalog. Next verify production
low-frequency regions and the nearly transparent sphere control.

## Balance electric and magnetic transmission currents

Moved the static-free derivative into its own scalar integration
unit. Rebuilt both release libraries with Zig, then verified both
byte for byte. Ordinary Linux `fields.c` has exactly the previous
107,126 bytes of `.text` (`checks.remainder_build`). A 35-test
Linux group passed across the two current families, close panels,
transparent interfaces and the standalone package. The separate
`test_terminated_and_buried` also passed on the top-only layer and
two-region box. Added a distribution check and extended the Windows
older-wheel run. Check both of these on clean imports.

Use the [balanced PMCHWT](METHOD.md#low-frequency-transmission)
only on eligible closed regional skins. Verify all triangle charge
constraints after sparse junction elimination. Restore physical
currents for buried probes, use both moments for radiation and
subtract the two-current transparent companion for weak contrast.
Keep the explicit exclusions for open or multiply connected
material boundaries, films and sign changes. Continue with
processor emulation, the radial coefficients and weak-null tests.

## Exercise the derivative with baseline processor features

Added a close-pair test of the low-frequency material kernel to
the [one-worker QEMU suite](results/PORTABLE.md). On Nehalem
without AVX and Sandy Bridge without AVX2, the normalized curl
differed from its extrapolated limit by 2.481e−13, as on the host
and Haswell. Whole-sphere changes stayed below 3.2e−16 relative
to peak. Next review the two ordinary build variants and finish
the independent coefficient check.

## Check the reference itself at small contrast

Recomputed [all radial coefficients](results/RADIAL_PRECISION.md)
for 13 material and size combinations. Kept both orders and
checked two angular representations. At k₀a = 2e−8 the ordinary
series overstated the nearly transparent sphere's return at
36 directions or channels. Their largest reference is 6.27e−17
of peak with the second projection. Count them as numerical
zeros and retain leakage. At 0.02 weak misses survive this check.
Next finish the two native field sequences and compare exact
rotations of the input to the ordinary generated skin.

## Compare complete factor operations on a loaded sector

[Reopened each response](results/PRODUCT_TILES.md) for the
ordinary repeats and nine alternative product methods. The
largest observed CPU reduction was 18.51% with short reductions.
Both timing variability and the fraction of solve time outside
the product wrappers matter. Keep the same production products
for now. The independent one-thread shape trial is running.
Check the same dimensions with four workers, then a full
sweep. Continue with the transmission and skin trials.

## Windows confirmation of the material kernel

[Run 53157058970](https://github.com/14cole/20261028_GRIM/actions/runs/53157058970)
at `b7398db` passed. Job `164608951778` recorded 602 quick tests,
11 long tests, the archived-control checks, both byte comparisons
and 123 compatibility tests. On Linux the 11 tests in
`checks.test_remainder`, `checks.test_transmission_loops` and
`checks.test_standalone` passed with NumPy 1.26.4 and SciPy 1.11.4
in an isolated package directory. Next compare projected material
orbits and the complete matrix-product candidates.

## Keep the static-free integrator separate

Repeated the [interleaved panel test](results/STATIC_CURL.md)
after installing the specialized binary. Ordinary matrix entries
were bit-identical in both designs. The separate-build median
CPU ratios were 0.979 for PEC and 0.999 for the loaded body.
The single-branch PEC ratio was 1.290. Verified the full catalog.
The first 6 GHz loaded comparison is complete. Continue with
repeat factors and the weak-volume cross-check.

## Repeat long products outside the factor

In the [single-worker shape trials](results/PRODUCT_SHAPES.md)
a balanced output at the 503 by 503 join lowered median CPU time
from 0.536 to 0.383 s. With a 59,301-term inner product, balance
instead increased it from 3.937 to 4.070 s. Every variant was
checked against eight double-precision directions. Wrote
`checks.product_sweeps` to test complete loaded sweeps, in addition
to the four-worker shape repeats. The plan recovered all 75,024
currents. No production change yet. Next compare laminate normals
and verify anisotropic static polarizabilities on tilted bodies.

## Evaluate exact rotations of labeled input skins

[Compare all receive amplitudes](results/DUAL_ORBITS.md) under
one, three, twelve and twenty-four transformations of the same
input sphere. Three cyclic frames reduced the worst main error
for the strong material to 0.3102 dB and the single shell to
1.3424 dB. The coarse two-layer case still missed by 3.7205 dB.
The larger group did little for main samples. Near air the weak
misses at k₀a = 0.02 survive even the larger group. Retain the
small group for a public test with orientation checks. Also
measure a volume formulation where polarization follows the
actual material contrast directly.

## Check the side of every rotated material interface

Share the excitation and receive rotations between the sheet
and transmission equations. Check oriented triangles in each
material block. Subtract the transparent field before evaluating
the symmetry warning and restore each incident phase for power.
The 30 focused loop, sheet, rotation and transparent tests passed
on Linux, as did the two new orientation and translated
transmission tests. Current public reruns through the coarse
double layer agree with the orbit pilot. Complete the comparison
and the independent volume grid study next.

## Isolate a volume polarization error

[Six interface choices and two iteration tolerances](results/INTERFACE.md)
separate the effect of the closest triangle from the volume and
linear solves. The 18-cell grid, k₀a = 0.02 and εᵣ = 1.0001−1e−5i
gave a 45.00 dB maximum weak error. Asking for a residual of
1e−13 kept 44.98 dB. A central difference of cell fractions
gave 0.387 dB, and direct cell clipping for the vector area
gave 0.476 dB. Both restored the contrast tensor symmetry.
The 48-cell repeat with central differences gave 0.237 dB.
The C code in `checks/section.c` is an optional Linux experiment.
Check nonspherical and finite-frequency cases before choosing
an installed method.

## Verify the installed rotation projection

[Public repeats](results/DUAL_ORBITS.md#public-solver-check)
of all 11 material probes agree with the matching pilot to
1.14e−16 of reference peak. At the coarse minimum of 180,
one backed layer missed by 1.3424 dB in the main returns,
two layers by 3.7205 dB. Raising the two-layer minimum to 650
reduced the latter to 1.1757 dB. The near-transparent weak
channel at k₀a = 0.02 still missed by 64.954 dB.
Windows [run 53160313926](https://github.com/14cole/20261028_GRIM/actions/runs/53160313926)
for ef69694 passed 604 quick, 11 long and 125 compatibility
tests and both Zig binary comparisons. Continue the independent
triaxial and finite-size volume comparison.

## Test tensor volume directions on tilted ellipsoids

[Ellipsoid controls](results/ELLIPSOIDS.md) use the electrostatic
and magnetostatic tensors of a smooth triaxial body with independent
dielectric, magnetic and geometry axes. The sphere agrees with
the high precision wave series to 3.3e−16 of peak. On the thin
tilted body, centered differences at 48 cells missed two weak
returns, by up to 13.373 dB. Both tripped local grid-change flags.
Combining 30 and 48 cells linearly in the width reduced the worst
error to 0.22519 dB above and 1.3384 dB below the floor. The
18 and 30 combination still had a 3.1018 dB miss. Next select a
thickness rule and check finite-size cases. Keep skew, thin and
pin separate until the rule is fixed.

## Detect bistatic first-order polarization zeros

When the weak transmission problem uses a transparent companion,
test the electric and magnetic polarization factors in each active
medium separately. For a fixed transmitter, flag numerical returns
with no first-order source even before comparing grid sizes.
Keep the complex field and the strongest affected look. On the
[stored weak sphere](results/BORN_NULLS.md) at k₀a = 0.02 this
caught all 36 finite misses over 3 dB at each of two resolutions.
The other 28 selected samples were zeros in the reference.
Linux passed the 8 null and transparent-reference checks. Next
compare the warning with the tilted ellipsoid controls and the
independent volume method. The ongoing 6 GHz impedance trial is
on its third matrix layout.

## Finish two numerical comparisons and select a grid rule

The [two native builds](results/DUAL_FIELDS.md) used the same
transmission solver from 3b26c84, before averaging over rotations.
At the default resolution and k₀a = 2e−8 the solid, stronger solid
and double layer missed by at most 0.073822, 0.073746 and 0.39807
dB above the floor. Preserve these controls independently from
the later [rotation experiment](results/DUAL_ORBITS.md).

The [finite-frequency study](results/CUT_WAVELENGTH.md) finds
no consistent gain from changing the cut-cell direction. On the
29-cell radial sphere the weak maximum moved from 2.9743 to
3.3315 dB. Keep nearest facets there. Use the fraction gradient
only for one material against air, known index bound and
k₀D times that bound at most 0.5. The [thickness study](results/CELL_DEPTH.md)
gives 0.27914 and 2.4681 dB maxima using at least four cells per
2V/S. Three still missed by 5.065 dB. Freeze four for standard,
two for survey and six for fine before examining skew, thin or
pin. Test the installed solver on those and the tilted weak
transmission bodies next.

## Install the cell rule for small single-material grids

Bounded, nonhybrid single-material solves now report
`volume_resolution.interface_normal`. Clip the material as
before and take centered differences with exterior air.
Report unresolved directions that fall back to volume averages.
Keep the nearest-facet calculation for other cases. Flag a
change across a frequency sweep. Adjust the automatic depth
as selected in the preceding entry. Linux passed all 79
tests from `python -m unittest checks.test_fraction_normals checks.test_volume checks.test_grid_symmetry checks.test_bonds checks.test_wavelength checks.test_grid_waves checks.test_cells checks.test_subcell checks.test_sheet_cells checks.test_hybrid`.
Public ellipsoid repeats are still in progress. Next test the
static mean polarization by integrating a constant surface
charge for each coordinate direction.

## Check the installed gradient and the selected warnings

The [nine ellipsoid runs](results/CELL_DEPTH.md#installed-rule-and-additional-cases)
reproduced all saved pilot fields at the selected depth.
The additional skew, thin and pin cases had 100% in 1 dB
above the floor and at worst 0.82717 dB below. Forty samples
on the thin case still triggered local change flags.
The [installed sphere checks](results/INTERFACE.md#installed-gradient)
matched the gradient pilot at ordinary tolerance.

[First-order cancellations](results/BORN_NULLS.md) selected
every miss over 3 dB on the tilted weak bodies but also some
accurate returns. On the rod at a surface minimum of 500, 61
selected weak samples missed by up to 51.687 dB. At 32 volume
cells the worst was 2.7554 dB. On the flat case the surface
minimum of 500 gave 0.7247 dB and 32 volume cells gave 6.6081.
Next evaluate uniform-polarization integral corrections, keeping
these fields and times as controls.

## Isolate the static polarization term

Windows [run 53163554570](https://github.com/14cole/20261028_GRIM/actions/runs/53163554570)
on 1059fb6 passed 614 quick, 11 long and 125 older-stack checks,
the recorded comparisons and both Zig binary comparisons.
For a single region a uniform polarization gives a surface
charge n·P. Evaluate the static potential of this charge in a
[separate scalar prototype](results/STATIC_CHARGE.md). On
14 shapes the level 1 tensor differed from level 3 by at most
3.86e−6 after normalization. The maximum absolute trace error
at level 1 was 0.000488. The experiment includes independent
prism integrals and a foil with a 0.003 thickness ratio. Next
measure the effect on the actual antenna response and test
weak transmission on nonellipsoids.

## Compare two corrections to the volume operator

Use the static surface tensor of the actual skin and the
discrete volume tensor of the active cells. Apply only their
difference to the total polarization in each diagonal sector.
[The complete runs](results/MEAN_FIELDS.md) include the complex
fields before and after both corrections. For the fast method
compute the grid tensor from autocorrelation. It avoids three
vector convolutions. The largest weak error on the near-air
cases was 0.15297 dB. The coarse high-contrast blade still missed
by 3.193 dB. Over 24 jobs the scalar surface terms took 10.280
CPU seconds and the autocorrelations 0.434. The earlier charge
basis and vector convolutions took 90.427 and 4.742. Next
challenge both the first-order term and the correction on
shapes without a uniform static interior field.

## Bound weak prism errors against independent volume integrals

[Three rotated boxes](results/WEAK_BOXES.md) use contrasts
down to 1e−8 times 1−0.2j in ε or μ. Keep the exact first
variation. Compute the second with a static face integral
at kD = 2e−8 or independent displacement quadrature up to
kD = 0.46, with D the box diagonal. Bound the remaining
series by a geometric sum. At the smallest electrical size
the worst weak errors were 54.304 dB ordinarily, 24.521
with tighter iteration and 54.304 with the mean correction
alone. With both they fell to 0.0029609 dB, or 0.19326
including the allowance. Through the finite-size trials the
combined maximum with allowance was 0.055866 dB. Comparison
orders and high-water marks are in the table. Next install
the combined method for weak uniform regions. Limit the
surface cost and preserve user-selected surface algorithms.

## Match the mean volume response for weak uniform regions

Installed the rank-three static update per sector with
frequency and grid reuse of the geometry integral. Limited
it to small electrical sizes and contrast through 0.01.
Retained the tighter solve when the face budget or tensor
checks prevent the correction. The installed
[tilted prism runs](results/WEAK_BOXES.md) gave worst
0.001456 dB near zero frequency and 0.051983 dB on the
finite sweep. With the series allowance these rose to
0.19176 and 0.054338. Preserve the pre-update
controls at 1059fb6. Native Zig rebuild and bundle passed,
as did 92 focused Linux tests. Next compare automatic
bistatic routing against the previous surface behavior
and preserve explicit method selections.

## Use volume currents for small weak bistatic jobs

The [automatic study](results/WEAK_DISPATCH.md) compares
all channels on the two sphere sizes, six low-frequency
ellipsoid tests and three new prisms. Standard on the sphere
at k₀a = 0.02 reduced the worst weak error from 34.21 dB
with the automatic surface grid and both solves to 0.21395.
All three additional prisms stayed within 0.071038 dB
including the remainder. Checked memory and grid caps
before selection. Made the choice consistent over frequency
and separated the resume files by method. The focused Linux
selection and checkpoint suite passed. Windows on ab9c477
passed 619 quick, 11 long and 125 older-wheel tests, plus
native reproducibility (run 53166643182).
Next test the new library paths on older processors and
profile repeated work in direct volume frequency sweeps.

## Test the charge kernel on earlier x64 profiles

Extended the [instruction-set checks](results/PORTABLE.md)
to the static face integral of a rotated rectangular solid.
Native Linux and all three QEMU paths had a maximum absolute
error of 1.739e−8 against the independent tensor. The full
sphere fields agreed with native to 3.14e−16 of peak or
better. Nehalem lacks AVX. Sandy Bridge lacks AVX2.
Next finish the direct volume frequency profile.

## Complete the short-coordinate sweep experiment

Finished [all 13 jobs](results/COORDINATES.md) at 4 and 6 GHz.
Changing both partition and range representation could save work
on an isolated distant rectangle. On the loaded 6 GHz body all
four full runs landed between 1651.10 and 2041.79 s. The fastest
of those four used the original full expansion. The 6 GHz
metal sweep gained less than a second with the shorter search
on row partitions. Keep the production path. Windows on a577fd0
passed 623 quick tests, 11 long tests and 134 compatibility tests
in run 53168037047. Next score the frequency starts and rerun
the third external comparator on Linux.

## Profile nearby-frequency volume solutions

Retained all fields for [seven direct sweeps](results/VOLUME_SERIES.md)
and four alternative guesses, pinned at a577fd0. The tests kept
every frequency and residual check. The baseline took 1,691
convolutions and 66.523 CPU seconds in all. Removing incident phase
and extrapolating from up to five solved frequencies required
1,229 products and 48.518 CPU seconds. The largest process peak
rose from 122.9 to 135.0 MiB. Counts are more reliable than
timings on this shared machine. All main samples stayed within
1 dB against independent controls, with a weak maximum of 1.48.
Next validate the separate grid reuse change, then put hard memory
and extrapolation guards on the better starting guesses.

## Reuse material cells in direct sweeps

Installed bounded per-call reuse for nonhybrid volume grids.
Constant media reuse effective tensors too. Dynamic properties
are resampled, including every tabulated frequency. A change
of normal rule or grid invalidates the saved data. On the
[seven sweeps](results/VOLUME_SERIES.md) the clipping kernel
ran once per grid. All fields were bit-identical and grid CPU
time changed from 10.592 to 3.884 seconds. Six new reuse tests
and 58 neighboring Linux tests passed. Rebuilt the portable
archive. Next add a separate guarded warm start for GMRES and
pin the cells-only replay to this commit.

## Start direct volume GMRES from earlier currents

Installed the phase-adjusted initial guess and storage guards.
A new true residual must pass. The tests include an intentionally
wrong GMRES success, a discontinuous material, falling frequency,
component and budget changes and the cold retry. All 34 focused
checks and a standalone bundle build passed on Linux. The installed
[sweep study](results/VOLUME_SERIES.md) used 1,229 products,
50.468 CPU seconds and up to 133.1 MiB per process. The worst
main and weak errors against independent controls remained
0.96097 dB and 1.48 dB. The prediction currently skips angular
sampling. Next test long monostatic cuts at dozens of frequencies
and measure the consequences of reusing only repeated columns.

## Check the two grid reservations independently

Windows runs 53169670995 and 53170283127 both passed the
long suite and found the same quick-suite assertion. The
property file test assumed the same reuse storage as a
constant medium. It now accounts separately for geometry
and full susceptibility storage, compares the plan with the
run and repeats the original byte equality with no reuse.
All 27 local file, cache and prediction checks passed.
Rerun the full Windows suite. The third external comparator
run has reached 4 GHz. No changes to its full_wave.py or
native binaries from 852b41e through 966524b on its branch.
Keep testing under the pinned main MeshShape definition.

## Require the added static term to share each symmetry

A symmetry of clipped cells alone does not imply symmetry
of an integral over the original triangles. Test the full
rank-three operator as well as the local electric and magnetic
tensors. A synthetic test exercises both large and small
per-cell changes. All 19 symmetry, mean response and file
tests passed. Continue the long angular comparisons on the
original predictor commit. Those materials never use this term.

## Trial previous frequencies on repeated angular cuts

Windows reruns 53170908557 and 53171115540 passed. The latter
ran 636 quick, 11 long and 147 compatibility tests. Both native
products matched the rebuild. At b0e92a1 compare six complete runs
with 24 frequencies per target, analytic fields, nonzero weak samples
and absolute leakage, in [VOLUME_CUTS](results/VOLUME_CUTS.md).
CPU on a shared Linux EPYC 9V74 four-core quota with one worker
fell from 133.109 to 107.388 s, 168.118 to 96.702 s and
113.327 to 24.956 s. Largest peak RSS rose from 74.2 to
97.0 MiB. Elapsed time increased on the first case. No cold retry.
The largest change at a nonzero sample was below 2.31e−7 dB.
This does not cure the coarse tilted ellipsoid. Both modes
miss 192 main and 144 weak samples by over 3 dB. The largest
errors are 6.6872 and 9.1623 dB with all frequencies flagged.
Next install the bounded history, repeat and check automatic
resolution on that cut. Also isolate the loss of symmetry when
the nearest triangle is tied at an edge.

## Allow bounded reuse at matching angular samples

Budget training and validation rays on both grids, with a fixed
cap even after extra null or fallback decisions. Match exact
directions and polarization vectors. If a second sample at one
frequency coincides with a training ray, keep only one copy in
the history and solve that check cold. The 14 local prediction
and geometry-reuse tests passed. Repeat the complete sweeps with
the installed predictor. Preserve both coarse and fine counterexamples.

## Close the accepted transformations under composition

The angular predictor at bbf9f6a passed 638 quick, 11 long and
149 compatibility checks on Windows in run 53172757823. During
the nearest-direction study an intermediate rule gave 21 accepted
transforms of a grid, a count incompatible with a subgroup of
the 48 signed permutations. Two axis interchanges can each pass
the local tolerance and fail it in combination. Require closure
before finding equivalent rays. The new test checks every product
near the tolerance boundary. All nine local symmetry tests passed.
Next compare the complete boundary treatment against direct and
series controls, with the angular predictor pinned separately.

## Separate projection ties from fraction roundoff

[TIES](results/TIES.md) records 28 complete sweeps. In test 0
the nearest facet yields two accepted isometries. The direction
to the closest point restores 24. In test 1 only averaging tiny
fill differences on verified mesh orbits restored all 24. At
360 azimuths the combined treatment cut 71 solved rays to 24.
On the shared four-core EPYC with one low-priority worker, wall
fell from 13.934 to 2.626 s and CPU from 3.942 to 2.015 s,
74.0 to 74.0 MiB. Worst co-polarized error changed from 1.0026
to 0.994921 dB. This was not universal. The nonradial material
retained all 72 directions and total CPU time increased. None
of the radial case 4 co-polarized samples met 1 dB despite
the recovered symmetry. Install a limited geometry-only rule
with the same strict tensor check. Compare a moment expansion
of incident waves and the automatic tilted grids separately.

## Limit geometric corrections to resolved directions

Installed the closest-point direction only within an absolute
cosine of 0.995 to the chosen face normal. Retain facet normals
for very short segments. Before averaging transformed directions,
require agreement to 1e−8 up to sign. Test a signed permutation
against the entire oriented and labeled skin and check every
occupied cell fraction before changing the geometry. Apply before
sampling the constitutive law on any single-material nearest-facet
path within the documented limits, independently of look reduction.
Save the projection diagnostic alongside the cached geometry.
All 25 local geometry, symmetry, reuse and fraction checks passed.
Repeat the analytic comparisons and check Windows.

## Separate process and wall time on desktop repeats

Add process_s to new generic surface timings and show both wall
and aggregate CPU seconds on the desktop repeats. Compare to an
hour using elapsed time without adjusting it for host load. Smoke
test on Linux EPYC 9V74 with four native and BLAS workers, while
running the external solve, using `nice -n 13 python -m checks.measure ball 1 --options '{"threads":4,"minimum":180}'`.
Measured 16.020 s wall, 6.714 CPU seconds, peak RSS 74.6 MiB,
worst co-polarized error 1.0316 dB against the sphere series.
The comparator branch still points to 966524b. Continue the third
pin timing and the repeat of the volume cuts.

## Verify the released angular predictor

Repeated the [three long volume cuts](results/VOLUME_CUTS.md)
with bbf9f6a, before the geometric changes. All four complex
channels at every frequency matched the pilot bit for bit.
For Linux x64 EPYC 9V74 one worker on a shared four-core quota
the three repeats took 311.859, 451.711 and 119.425 wall seconds,
124.149, 149.207 and 31.773 CPU seconds and peaked at 87.0, 96.8
and 93.2 MiB. The counts of convolution products agree with the
pilot despite the different timing. Worst co-polarized sphere
errors were 1.0026 and 0.22821 dB. The explicitly coarse tilted
grid still missed by 6.6872 dB above the floor and 9.1623 dB
below. The automatic comparison and independent ray study
continue using the pinned version as their comparator.

## Rescore the installed projection on all seven analytic cuts

The [installed repeats](results/TIES.md) at 7e4b64b recovered
24 symmetries on all six uniform or radial cuts and only one
on the spatially mapped material. The 360-angle case used 24
directions rather than 71, changed co-polar magnitudes at most
0.0078576 dB and missed the series by 0.994921 dB at worst.
On the Linux EPYC four-core quota with one worker this run took
1.600 s wall, 1.272 CPU and 74.0 MiB. The 18-cell cut used
nine directions but 38.414 s wall, 6.920 CPU and 83.2 MiB under
load. Its worst error was 0.312438 dB. All seven cuts have alerts,
including the 2.26824 dB radial case. Test the moment predictor
before deciding how to select angular directions for compact grids.

## Complete the third pinned metal comparison

[SHARP](results/SHARP.md) compares the exact 852b41e solver and
both original binaries on main's geometry routines. The branch
head 966524b has the same three files. Linux EPYC 9V74, four
workers on a shared four-core quota, 360 equatorial azimuths.
At 3 and 4 GHz it took 614.05 and 2,156.78 s with 6,331.2 and
12,503.3 MiB peak RSS. Worst errors against either fine-mesh
control were 2.1715 and 1.4894 dB in the band, 7.4816 and
8.4265 dB below. Lean at 3 GHz and default at 4 met or improved
all six metrics separately against both controls. Their earlier
36.19 and 113.65 s times give ratios of 16.97 and 18.98 under
different host load. At 1.5 GHz both meet the goals but no
current default or survey variant yet matches all six external
metrics. The controls have no measured absolute truth.
The audit verified 167 comparisons, 129 tied to run records.
Continue the two impedance pins, new verification settings,
retiming and reserved tests.

## Repeat the independent comparison on the impedance-loaded assembly

Recreate the three sets of resource checks and the full 1.5 GHz
sweeps with [LOADED](results/LOADED.md). Use
`python -m checks.loaded_report --collect` on the fresh fields, then
`python -m checks.audit --write`. Linux EPYC 9V74, four native and BLAS
workers, four-core quota. Concurrent lower-priority work included
volume sweeps and compatibility tests. For 100 + 15j Ω the revised
e84b8b4 and sharp 852b41e versions took 745.70 s at 6160.2 MiB
and 739.01 s at 6027.7 MiB respectively. Worst differences against
either numerical control were 1.223 and 1.220 dB in band and 11.73
and 9.639 dB below. SplitRim took 31.58 s and 818.0 MiB earlier,
with corresponding differences of 0.8172 and 5.8134 dB. All six
criteria matched sharp on both controls. Against revised it missed
on the complex error on highRim, 0.002191 versus 0.002162. Keep
the two controls separate. The 3 and 4 GHz dense plans exceed
the local 11 GiB test allowance. The audit now verifies 171 pairs,
131 tied directly to timing records.

Continue with the reserved references, verification and independent
volume directions. Test projected operator responses against a fresh
FFT on every proposed column before adopting a faster test. Check
complementary impedance walls against both duality and physical
controls, including matched and almost matched walls.

## Seal the independent references for the remaining holdouts

The [reserved cases](results/BLIND.md) include four turned
profiles and six oblique sphere-cluster experiments. Use
`python -m checks.blind_report --controls` to replay control
resolution changes. On Linux EPYC 9V74 with one worker per
control sharing the host, the impedance flare changed most
through −40 dB, 0.3752 dB in 32.79 s at 146.4 MiB. It also had
the largest weak difference, 0.7988 dB. The six cluster controls
agree very closely between truncations. Convergence is a check
on the reference itself. Keep target settings frozen. The GHOST
body preflight refused the hollow annulus because neither end
of the generating curve touches the axis. Keep this recorded
and construct a separate transmission control for this case
without changing the hole. Do not run the 3-D solver against
the ten cases until the production changes are settled.

## Test independent illumination starts and the tilted automatic grids

See [MOMENTS](results/MOMENTS.md) for exact controls, pilot code at
bbf9f6a, full fields and missed angles. With one low-priority Linux
EPYC 9V74 worker the 24-frequency, 360-azimuth automatic ellipsoid
run went from 9,940 FFT products, 653.0 CPU s and 256.0 MiB to
4,726 products, 341.7 CPU s and 262.9 MiB. Wall times were
2,334.714 and 1,375.052 s under competing loads. Worst errors
after extrapolation stayed at 0.28516 dB in band and 0.50998 dB
below. The change on individual weak samples did not exceed
4.872e−6 dB. Direct fine values still missed 3 dB on 48 weak
samples. Retain individual grids and alerts. A second pilot with
tighter pivot tolerances is still running. Next install the
single-product start check and capped direction basis, repeat on
current geometry, and measure whether retaining the full pivot
images is worth their memory.

## Check each generated right side against the actual polarization equation

Added bounded QR selection of pairs of incident waves in
`fullwave.illumination`. Use a proposed current only if the actual
operator test passes or as an initial iterate. Reuse one product
on the first GMRES call only when the input vectors agree exactly.
The independent last-iterate check and cold retry remain. Disable
with `volume_basis=false`. Exclusions and resource limits are
listed in [METHOD](METHOD.md#independent-volume-incident-fields).
`python -m unittest checks.test_illumination checks.test_volume_start`
passed 13 tests including failure injection. The shared
`python -m unittest checks.compat -v` passed 158 tests on Linux
with NumPy 1.26.4 and SciPy 1.11.4. `python bundle.py` included
the new module. Check Windows, new solver on all five controls,
extra direct batches around polarization nulls and the budget for
storing operator images. The reserved targets remain excluded.

## Separate current enrichment from geometry refinement

[The fixed-geometry experiment](results/ENRICHMENT.md) reproduces
38 configurations. On the Linux EPYC 9V74, four native and BLAS
workers on a shared four-core quota, the 2 GHz can with red
splits used 84.226 s and 1780.4 MiB for all variants. The largest
absolute difference through the 40 dB band fell from 3.925 to
2.501 dB, below it from 8.131 to 5.149 dB. The 1 GHz spindle
took 50.298 s at 1173.0 MiB, with the in-band maximum increasing
from 8.977 to 10.337 dB. The full red correction failed to
flag 14 main and ten weak misses. Do not ship this as a decision
rule. The 3-D checks on 5868548 passed Windows quick, long,
integrity, rebuild and older wheels (647, 11 and 158 tests,
run 53179909092). Continue the finned verification sweeps,
independent annulus control and projection trials.

## Compare three auxiliary loads using complementary impedance walls

[Exchange](results/EXCHANGE.md) reports both solutions, including
the inverted wall. The average combines the two local equations
before solving. On the tensor box bistatic test it reduced the
maximum duality discrepancy from 8.09e−5 m to 2.851e−17 m.
With one low-priority worker on the shared Linux EPYC 9V74, the
standard-resolution pair at normalized impedance 0.992 and its
reciprocal took 24.785 s and 205.8 MiB originally or 30.824 s
and 206.7 MiB with averaging. The larger of the two maximum errors
fell from 1.4853 to 0.99286 dB. On the reduced mesh averaging
increased a single wall's worst difference from 5.0266 to
7.4556 dB. A purely resistive auxiliary made every co-polar
sample of the reduced reactive sphere miss by over 3 dB.
Keep the existing default, add the averaged law as a controlled
option, repeat the fine sphere and compare the native path with
the integrated tensor implementation.

## Fill the missing blind control with a meridian trace solve

Keep the original annulus refusal and add separately reproducible
controls. [Annulus study](results/ANNULUS.md) compares electric
and magnetic auxiliary rings and a Fourier Müller discretization,
including sphere checks and a failed attempt to crowd sources near
the corners. On Linux EPYC 9V74, one shared worker at low priority,
the graded trace took 94.957 s wall and 327.7 MiB peak. The finer
trace took 213.082 s and 670.8 MiB. Across the four channels their
largest difference was 0.002063 dB in band and 0.000285 dB weak.
`python -m unittest checks.test_trace_control` passed. Loaded the
annulus archive through `RcsGrid.load` and verified the stored complex
array and power. Keep these controls separate from model selection.
Next finish the two wall implementations and the volume trials.

## Install the optional dual wall

Add `dual_wall` to Options, scalar C assembly and integrated tensor
loads including films and walls in volume problems. The operation
changes only nonzero opaque wall loads. The native entry point
advertises support so an older binary cannot silently skip the
request. Rebuilt twice with Zig 0.13.0 and verified the bundle.
All 28 tests in `python -m unittest checks.test_dual_wall
checks.test_trace_law checks.test_wall_host checks.test_embedded
checks.test_sheet_cells` passed on Linux. These include the local
jump, scalar and tensor agreement, four-polarization exchange including
bistatic fields, and unchanged sheet and film results. Next compare
against the entire integrated-load experiment and finer meshes.

## Keep full angular coverage in each incident wave batch

[Bounded batches](results/RAYS.md) compares four schedules with
the full FFT equation as a check on each start. On the two-frequency
direct tilt test, oversize batches skipped the basis and took
17,304 products, 244.107 s wall and 73.0 MiB. Reusing a basis
from the first half on the opposite half still took 9,580.
Distribute the directions by stride and reuse succeeds with
1,660 products, 8.317 s and 72.5 MiB. Linux EPYC 9V74, one
low-priority worker on a shared four-core quota. All four still
miss by up to 10.163 dB in band and 10.9662 dB weak with only
eight cells along the longest side. On the transformed sphere
the count falls from 15,266 to 3,462 and the worst error stays
at 0.11164 dB. Carry forward the stride candidate, keeping the
gain and representation checks. Next test operator image reuse.

## Preserve the exact sizing of an isotropic wall

The reactive control in `checks.wall_duality` exposed a difference
between scalar and equal diagonal inputs. Projecting an identity
onto the tangent frame added roundoff to the surface wavelength.
The resulting edge target changed a tie during meshing. Preserve
exact scalar multiples of the identity at each set of sites. Check
both the requested edge length and final unknown count with
`python -m unittest checks.test_dual_wall checks.test_trace_law`.
All twelve Linux tests passed. Keep the original projection in
the trial driver and run both production paths on the same grids.
Next record the field comparison in EXCHANGE and finish the bounded
volume sweep scheduler.

## Batch direct volume illuminations within the planned storage

Use strided batches at the preflight direction limit and keep one
pair of current matrices on the local convolution for later
batches. Check coefficient error and gain before reusing a pivot
set. On rejection free the old set and allow a fresh factorization.
Discard the convolution and pivots together at the end of a grid.
The [experiment](results/RAYS.md) includes the alternative schedules.
All 16 Linux tests from `python -m unittest checks.test_direction_batches
checks.test_illumination checks.test_volume_start` passed. The
previous native wall release 0107104 passed the Windows rebuild,
archive, quick, long and compatibility jobs (654, 11 and 158
tests in run 53182485308). Next add bounded residual reuse and
remeasure both changes.

## Retain the left side at verified volume pivots

Add `volume_images` within the budget already capped for incident
directions. Combine independently checked operator products with
the same weights as the currents. Test the residual using the real
incident vector plus a roundoff margin. Recheck outside the
acceptance region and periodically on accepted samples. If an
audit fails, discard every result and history and repeat with
direct products. The prototype results in `results/moment_allcheck.jsonl`
and `results/moment_images.jsonl` are being scored with the direct
controls. Linux passed `python -m unittest checks.test_volume_images
checks.test_direction_batches checks.test_illumination
checks.test_volume_start` (20 tests). The corruption injection
forced a clean rerun and returned the same fields. The storage test
accounts for the independent fraction of total memory as well as
the space remaining. The standalone bundle built. Next measure
the shipped method and the direct alternative on identical batches.

## Check the shipped batches and define the intermediate sweep

Replayed [all angular schedules](results/RAYS.md) on e54d1f9.
The two-frequency direct tilted test used 332 FFT products, 1.235 s
and 73.1 MiB peak. The five-elevation grid used 660, 14.473 s and
73.5 MiB, Linux EPYC 9V74 with one low-priority worker. Relative
to the first release, maximum changes were 3.545e−6 and 2.051e−5
dB. Both tests intentionally retain poor spatial resolution, missing
by up to 10.9662 dB and 5.75876 dB below the floor. Do not generalize
the timing to a resolved model. The current jobs include 4 GHz
verification and automatic-grid volume tests.

At 1.5 GHz earlier [metal](results/SHARP.md) and
[loaded](results/LOADED.md) timing trials left a gap in the
six-metric comparison. Freeze the additional cases in
`checks/intermediate.py` before running them. Transfer the loaded
splitRim prescription to metal. Also test the second verification
edge targets with standard integration and a separate rim change.
These are additional development cases. Do not use the held-out
bodies for selection.

## Tighten independent solves before interpolating their currents

The completed [source trials](results/MOMENTS.md) include reduced
pivot tolerance on the automatic grids. Its 3,456 eligible guesses
required no further solves, versus 173 for ordinary pivots. It used
8,165 products, 1936.056 s wall and 263.4 MiB versus 8,468,
2139.467 s and 265.2 MiB for the original start, with the same
0.28516 dB worst in-band and 0.50998 dB weak error at reported
precision. Linux EPYC 9V74, shared host, one low-priority worker.
It cost more products on the transformed sphere and short cuts.
Test this margin in combination with the new cached checks and
examine duplicate terminal GMRES products. The direct and image
controls for the latest solver are still running.

## Close the finer and public wall tests

[Full comparison](results/EXCHANGE.md) accounts for the original
change of 0.003611 m on the reactive sphere. Preserving exact
isotropy brought the largest implementation discrepancy on the
trial set down to 3.2865e−16 m. On the reduced reactive sphere
the public tensor solve took 68.800 s wall, 94.7 MiB, with
1.7033 dB maximum error versus 1.458 dB on the earlier grid.
Linux EPYC 9V74, one low-priority worker. The finer matched
sphere still had absolute leakage at the analytic zero. Keep
the optional load and the existing default. Next inspect the
cost of final polarization products, then the single-grid fin
study and large desktop cases.

## Evaluate a signed remeshing correction on closed conductors

The first [normal motion controls](results/NORMAL_MOTION.md)
compare two integration orders, projection onto a local plane and
an extra smooth-surface control. Across the small meshes the
twelve-site nearest-surface correction removed ten in-band misses
above 3 dB but caused five more. Its complex change missed nine
original outliers as a diagnostic. For the 2 GHz can, Linux EPYC
9V74 with one shared low-priority worker, 20.45 s and 157.2 MiB,
the worst discrepancy rose from 3.9694 to 5.4825 dB. Do not
install the correction. Continue the two other mesh sizes and
test the exact translation identity for consistency. The second
4 GHz verification solve is in assembly.

## Verify combined responses against the repeated FFT

[All paired checks](results/IMAGES.md) produced 21 byte-identical
complex grids. The automatic run on Linux EPYC 9V74 under competing
load with one low-priority worker and the strided scheduler needed
4,726 products with fresh residuals, 1,783 with reuse. Wall seconds
and peak MiB were 1,171.003 and 265.1, then 487.857 and 273.9.
Main error peaked at 0.28516 dB and weak at 0.50998 dB after the
two grids. A separate direct audit found zero unsafe transfers on
3,184 eligible automatic proposals. Windows Actions run 53183838842
at e54d1f9 passed the 662 quick, 11 long, 158 compatibility tests
and the binary rebuild. The three checked metal runs finished.
Score their two controls, then test the saved terminal product
and the pivot policy. The reserved bodies are running.

## Check the returned mesh at three frequencies against both controls

[The production check](results/CHECKED.md) and [independent array
replay](results/ACCEPTANCE.md) include each 360 direction sweep on
Linux EPYC 9V74, four workers with competing low-priority work.
At 4 GHz the two grids ran in 1,943.78 s with peak RSS 6,090.9 MiB.
All co-polar main errors were at most 0.3275 dB and weak errors at
most 2.2047 dB against both controls. At 3 GHz, 838.22 s and
2,959.1 MiB, all four weak errors above 3 dB against the original
control had a magnitude flag. The worst error against the tighter
control was 1.5247 dB. The aircraft case retains silent failures.
Rescored both external comparisons, the uncertainty and motion
rules. The audit replayed 177 comparisons including 134 checks
against numeric timing records. Prepare for the intermediate grid
test. Corrected the automatic FFT case description to tilted
ellipsoid. Next score the pivot trials and the reserved test set.

## Compare four pivot changes before editing the volume iteration

[Retained pilots](results/PIVOT_PRODUCTS.md) at e54d1f9. A tighter
tolerance at every anchor on turn cost 2,616 rather than 2,272
products. The adaptive rule with a saved last product reduced them
to 2,072. It used 1,279 vs 1,783 on the automatic ellipsoid, 316.790
vs 487.857 s, 272.4 vs 273.9 MiB. Linux EPYC 9V74 with competing
work, one low-priority worker. Maximum automatic errors 0.28516
and 0.50998 dB on main and weak respectively, maximum change on
the returned grids 5.1391e−6 dB. The two terminal variants paired
against their uncached equivalents met the complex limit on every
grid. Implement the adaptive version with bounded storage and a
fallback to the original tolerance. Score the completed shape runs.

## Test longitudinal and full-vector translations on three mesh sizes

[Normal perturbations](results/NORMAL_MOTION.md) on 36 closed-PEC
problems reduced main errors above 3 dB from 25 to 16 and increased
the maximum from 6.6116 to 6.7823 dB. Reject the correction. The
[translation diagnostic](results/TRANSLATION.md) with a 3 dB
threshold along the ray found all 25 main and 27 weak failures,
with 1,622 false flags within 1 dB in band and 50 on weak looks.
Example on the 2 GHz large can, EPYC 9V74 one low-priority worker,
22.04 s, 325.5 MiB, worst main 1.2247 dB and weak 2.7405 dB.
Three analytic, symmetry and independent moment tests passed.
Try the diagnostic on other geometries. First check the volume
changes and score the reserved cases as measured.

## Retain one last product and request better pivots only on expensive grids

GMRES applications now retain one input and one unpreconditioned
response when `volume_images` and the storage budget allow. The
independent residual always uses the returned current. If a pivot
tolerance is tightened on a repeated grid, keep a cold retry with
ordinary tolerance. Disable both paths in verification, power
checks, hybrid problems and restart jobs. Six new tests inject
iteration changes and false convergence, exercise common memory
limits and force the fallback. All 26 targeted tests passed under
both the local stack and NumPy 1.26.4 with SciPy 1.11.4. Added
the same coverage to Windows compatibility. Rerun the five cases
from this version and measure the public implementation separately.

## Rerun the public pivot changes on a clean export

All five [ending runs](results/PIVOT_PRODUCTS.md) at e7acce3
agreed with the adaptive pilot within 1e−11 of peak. The automatic
case was 1,279 products, 103.577 s, 276.5 MiB, worst errors
0.28516 and 0.50998 dB on Linux EPYC 9V74, one worker. This was
a lighter interval on the shared host. The turn test needed
2,072 products, 8.45 s, 94.0 MiB and had 0.11164 dB main error.
The new transfer benchmark uses a separate archive. Next evaluate
the load cases and translation of a pair of material boundaries.

## Score the ten frozen four-channel cases

[Reserved tests](results/BLIND.md) with no setting changes. All
3,800 samples were within 3 dB of the control and 3,695 of 3,696
main samples were within 1 dB. The in-band maximum was 1.6824 dB
on perfect-mono, 33.60 s and 664.8 MiB. Worst weak error 2.1333
dB on the impedance flare, 26.57 s and 449.8 MiB. Linux EPYC 9V74,
four threads with low-priority jobs sharing the host. The largest
weak phase change was 40.8388 degrees. Added the oblique checks
to the uncertainty and motion tables. Keep the cases held out.
The comparator moved to bc50e0177e60ebcc4102780ed4033744d435ffe8.
Git diff and ls-tree confirmed identical driver and two binaries
to 852b41e. Commands in METHOD.md. Next check the intermediate
meshes against both comparator pins and finish the stress audit.

## Compare two-current translation with oblique sphere-pair controls

The [stress experiment](results/TRACTION.md) uses electric and
magnetic traces with normal and tangential contributions. Rebuilt
the tensor from independent quadrature and recovered the PEC
formula. For the coarse 12 mm bulk pair the discrepancy relative
to peak fell from 0.1433 normal only to 0.01505 including
tangential stress, 21.358 s with 95.6 MiB on Linux EPYC 9V74
one worker. Main error 1.3278 dB, weak 1.9536 dB. The 3 dB
longitudinal check missed 12 of 13 in-band errors across the
small cases. Reserve the thresholds in the new ten planned
aircraft and assembly tests. Windows Actions 53187661556 job
164705516621 at e7acce3 passed 671 quick, 11 long and 171
compatibility tests with the native rebuild. Score the completed
intermediate runs, continue the delivery timings and desktop tests.

## Fill the two accuracy-matched comparisons at 1.5 GHz

The five [predeclared intermediate cases](results/INTERMEDIATE.md)
finish the two-control comparison on the development finned body.
Linux EPYC 9V74 four workers. At 1.5 GHz metal splitRim, 36.40 s
and 546.6 MiB, met all six metrics of revised and sharp. Worst
main 0.88571 dB and weak 0.89258 dB. Loaded short, 79.43 s and
1,049.5 MiB, matched revised with maxima 1.0061 dB in band and
7.1623 dB weak. This closes the comparator criterion only. The
separate NumPy audit passes on 187 comparisons with 139 against
the archived metrics. Next finish retiming the public settings,
then the separate 10 GHz tests. The first bare rerun is queued.

## Record hypervisor contention on the long desktop runs

Repeat runs on the same EPYC vary substantially. Keep all wall
times. Snapshot aggregate Linux user, nice, system, idle, wait,
interrupt and steal time on both sides of each long subprocess.
The desktop report will verify the ratios directly from the
recorded counters. They describe the entire VM and do not correct
or normalize any time. Checked counter deltas, no-data handling
and the Linux sampler. The committed five-case study is complete.
Continue delivery, same-grid PEC at 10 GHz and the loaded cases.

## Restore the original phase on every experimental traction

The pilot had kept a reference to the output array before the
solver applied its translation. That would have left derivatives
in the working frame for a displaced body. Keep a separate copy
and explicitly rephase all complex outputs. The earlier 24 pair
runs all have zero working origins. Added a three-coordinate
displacement test on a box. The three traction tests pass. The
public solver is unchanged. Next compare normal displacements
for an explicit interface with the exact radius derivative and
retain both the angular and phase-sensitive results.

## Compare the complete assembly on one Windows worker

Add a separate opt-in timing job to the solver's Windows test
workflow. Time the same fixed meshes, channels and 360 directions,
recover the actual complex fields and check GRIM imports. Only
the comparison needs psutil. Fetch its pinned Git object without
changing the working tree. Keep any preflight refusal in the
record. Tested both preflights and lossless data transport on
all ten Linux controls. Next recover and independently score the
Windows job and finish the fresh Linux comparisons.

## Retest the released assembly paths

[DELIVERY](results/DELIVERY.md) repeats nine metal cuts after
optimization. All four channels are bitwise unchanged. The
four-worker Linux EPYC 9V74 took 87.61 s and 1,357.3 MiB at
3 GHz lean and 310.08 s and 3,381.1 MiB at 4 GHz default.
Worst main/weak errors across the two controls were 1.5062/5.7423
and 0.8440/3.4091 dB. The slower run times matter. These ratios
use the earlier baseline jobs. The independent audit now checks
205 comparisons, 148 directly against timing records. Windows
same-worker timing is running, as are the fixed-radius derivative
test and the 10 GHz same-grid PEC trial with cached plane waves.

## Precheck the held-out traction inputs

The new phase restoration routine shadowed a stored-control reader
of the same name in `checks.traction_challenge`. Use a distinct
import for the latter. Loaded all ten targets and checked every
reference array against the requested angle count and two co-polar
channels. No held-out timings had run since the collision was
introduced. Next finish the radius tests before using the panel
stress to assess the aircraft cuts.

## Differentiate the independent material controls

[RADIUS](results/RADIUS.md) retains the two-step reference
derivatives for 12 sphere pairs and the 24 two-current motion
trials. A first variation back to the input facets resolved every
3 dB miss on these grids, with worst main and weak errors
1.75441 and 0.52229 dB. The known smooth boundary did better.
Checks compare every original field, keep corrections separate
and reduce the reaction to the PEC and air limits. The earlier
general PEC test failed on sharp edges. Next test smooth shapes
without rotational or mirror symmetry before deciding whether to
offer this as a restricted option.

## Add analytic asymmetric controls

`checks.star_series` fits regular and outgoing Maxwell waves
directly on smooth non-axisymmetric surfaces. It measures the
trace residual on a separate rotated quadrature. The geometry
and gradients are analytic. The production triangle solver is
absent from the reference. Tested the normals and area, oblique
reciprocity and agreement with the independent sphere treatment
for a perfect conductor, impedance and lossy magnet. Eight
tests including the reaction regressions passed locally. Keep the
eight shapes, frequencies and materials in `checks.star_cases`
fixed through the trials. Run the order checks before considering
a correction. The previous Windows test suite passed at 3c8bd82.
The longer same-runner timing comparison continues.

## Converge the eight smooth controls

[STAR_REFERENCE](results/STAR_REFERENCE.md) compares three orders
on each interface. Increasing degree 16 to 20 changed the complex
fields by at most 5.218e−8 of peak. Maximum main and weak changes
were 3.7092e−6 and 6.1702e−5 dB. The largest remaining independent
tangential trace error was 3.4177e−5 of incident field. The
fresh runs repeat degree 16 with separate processes and retain
all complex fields for offline scoring. Next compare the original
mesh, normal motion toward the input facets and a local quadratic
fit constrained to each connected surface.

## First same-runner Windows timing comparison

[Windows](results/WINDOWS.md) retains all nine computed cuts and
the one external preflight stop from Actions run 53190674260.
Recomputed both control scores and compared all fields to Linux.
On the four-core EPYC 7763 the 3 GHz lean solve took 33.148 s
and 1,181.5 MiB vs 367.015 s and 5,995.6 MiB for Sharp.
Worst main/weak errors across the two controls were 1.5062/5.7440
and 2.1712/7.4986 dB. At 4 GHz the default took 124.337 s and
3,129.0 MiB. Sharp estimated 12.546 GiB against an 11.456 GiB
guard despite 13.97 GiB available. Repeat on one Windows host with
an explicit reserve after the memory estimate. Keep both trials.

## Reverse the Windows order and use fixed headroom

The first external plan at 4 GHz includes 400 MiB for its own
process, the whole dense array and the angle panels. The Windows
comparison driver now subtracts a further 1 GiB from currently
available memory and keeps at least 2.5 GiB of total physical RAM
for the rest of the system. This applies only to the external
comparison. Start with the most demanding one and run the entire
sequence backward. Added checks of both guards and lossless
complex transport. The original trial still runs with `--first`.

## Test rotation and scale before discretization

[STAR_STRESS](results/STAR_STRESS.md) compares the polarization
change and a finite size difference with the measured exterior
torque and normal stress jump. Omitting curvature on impedance
bodies caused derivative errors as large as 5.24%. At degree 16
all impedance derivatives with the correct curvature term were
within 1e−7 of the independent peak. Across all eight cases the
largest discrepancy was 3.0379e−6 of peak on the high-contrast
dilation. The six local expansion and stress tests pass. Continue
the tests on actual flat meshes, including the standard settings.

## Compare forty curved and faceted solutions

[STAR_MOTION](results/STAR_MOTION.md) scores all angles and
polarizations against the degree 20 controls. All 2,658 standard
in-band samples are within 1 dB. Weak maximum 1.1457 dB. The
quadratic motion improves several cases, but creates two more
weak misses on a coarser inductive skin. Do not substitute this
candidate field. Use the diagnostic in addition to the angular
rule. Their combination still misses four samples above 3 dB
on the lower CAD resolution. Next publish the diagnostic behind
an explicit smooth-surface option with fit, crease and memory
checks and tests of unmodified fields and stored flags.

## Warn about curvature on smooth objects without changing the direct field

Ship `--smooth-check` and store per-sample warnings for review and
CSV export. This is an optional monostatic sensitivity calculation
for isolated, uniform smooth bodies. Reject sharp, ambiguous or
unsupported boundaries. In the portable test the standalone CLI
ran a mesh and a JSON case, then exported all 48 samples with
26 marked. The nine smooth and motion tests plus the portable
and two star-fit tests pass. Next replay the diagnostic on the
paired spheres and the smooth asymmetric controls, and continue
the desktop and Windows timing runs.

## Repeat Windows assembly comparisons in reverse order

[WINDOWS_REPEAT](results/WINDOWS_REPEAT.md) retains the complete
second four-core job on Xeon Platinum 8573C, including independent
RcsGrid loads. All common 3 GHz comparisons passed the six accuracy
checks. Lean wall speedup 7.18×, process peak ratio 5.23×, compared
with 11.07× and 5.07× on the first EPYC. The second 4 GHz external
run stopped at 12.443 GiB, just short of its estimate of 12.546 GiB.
Try a focused 4 GHz comparison with a smaller additional reserve and
the same minimum total reserve. The first two declines remain recorded.

## Isolate the largest dense Windows timing

The focused runner command `python -m checks.windows_sweeps --four`
times the 4 GHz comparator first, then the lean and default paths on
the same host. Allow 768 MiB of additional free headroom and retain
the total runner reserve. Preserve both earlier commands and guard
checks. Both runner-only tests pass. Wait for this separate timing and
the normal Windows verification, then review each control.

## Finish request supersedes the exploratory work

Freeze solver, options and materials at `e1b9fb5`. The user requests
only the four review drawings against all available finer references,
one fin removed with two mesh sizes at three frequencies bare and
coated, a genuine dielectric layer at 3 GHz on two meshes, then a
review handoff and stop. Canceled the unneeded 10 GHz repeat and
pivot trial without publishing partial files. No production changes.

Read this block after any interruption. [The new inputs](https://github.com/14cole/20261028_GRIM/tree/3a24b0fa18d9957d63466f554bdc97f2c4ed7163/orchestration/reviews/accuracy_goal)
are pinned in `checks.vehicles`. Use `python -m checks.vehicles fetch`
then `python -m checks.vehicle_runs review`. The reference maker uses
CAD coordinates (y,z,x) in the tab and decreasing azimuth from +90.
Leave all four drawings intact. The twelve references include all eight
PEC cases and four coated cases at 1.5 GHz. From the supplied files
11,539 bare and 5,790 coated co-polar samples meet the new absolute
−40 dBsm threshold. Compare each such look within 3 dB and require all
weaker looks to stay below threshold. No peak-relative cutoff here.
First Linux test in progress. Run Windows reference tests together
with preparation of the asymmetric and layer grids.

## Prepare the paired grids and verify the missing fin

Use the 84 in canards drawing. In original CAD coordinates remove
the +x aft fin, close its footprint on the two polygonal barrel
flats and replicate the +y half so only y = 0 is a mirror. The check
`python -c "from checks.vehicle_sizes import geometry_summary; print(geometry_summary())"`
finds one closed component, 2,120 faces, one plane, and 0.12693 mm
maximum sampled departure on the intact mirrored skin. Leave this
correction out of all reference comparisons. On the modified target
use PEC and full coverage at 1.4 + 65j Ω on each of two spacings
at 3, 6 and 10 GHz. Use the separate 100 in finned GRIM rocket for a
physical 2 mm nonmagnetic dielectric, relative ε = 2.72 − 0.08j.
All use the 724 review directions and four channels. No new solver
capabilities. The two 10 GHz coated plans report 197,544 and 267,912
unknowns and the larger forecast exceeds the local disk cap. Try
both, keep actual peaks and record every refusal. Run the paired
Windows tests while the Linux solver is busy.

## Fix one finer verification grid before reviewing the other results

Both grids on the codex vehicle met the strong-return goal, but a
single VV look at 3 GHz crossed the absolute floor from below. Four
cases on the first two drawings have returned. The canards cases
missed three and four samples, respectively. Run one more pass on
all twelve original cases using the same public fine quadrature,
edge grading 0.425, and bulk spacings 0.085 and 0.115 wavelengths
at 1.5 and 3 GHz. Use each complete sweep unmodified. Retain every
miss on both resolutions. These are benchmark cases only, no changes
to the solver or its inputs. Next verify archival loads, definitions
and masks and collect the three sets of Windows results.

## Absolute floor, Linux grids and initial archive

[VEHICLES](results/VEHICLES.md) reports the measurements. Reproduce
these three Linux runs with `python -m checks.vehicle_runs cruise-pec-1.5 seven-pec-3-A seven-pec-3-B`.
The original cruise control at 1.5 GHz had no misses. For the missing
fin at 3 GHz, VV and HH alone have five A vs B differences greater
than 3 dB and three crossings from below. Across all four channels
there are 19 and 17 respectively. These are grid differences, not
independent errors. Confirmed every GRIM archive with RcsGrid.load.
The direct dB test and an independent linear-field test agree.
Local reproduction and offline scoring agree. The catalog check
passes. The 10 GHz coated B job has started on Linux. Continue the
Windows runs. Archive original, fine and paired cases as each
completes, then supply HANDOFF.md and stop.

## Archive all twelve initial reference sweeps

All six Windows jobs at `4cb270d` returned both grids. [The results](results/VEHICLES.md)
include every co-polar miss. PEC totals are 12 above 3 dB in 11,539
samples down to −40 dBsm, plus 8 of 45 below it crossing the threshold.
The coated cases have 3 misses in 5,790 and one crossing among two weak
samples. Cruise at 1.5 GHz differs from Linux by at most 0.000734 dB
at and above the floor. All GRIM archive loads, field digests, two
independent threshold checks and the evidence index pass. Run 53196513217
also passed the Windows native job. Still collecting the prescribed
finer and paired grids. No solver changes.

## Validate the frozen code while the large jobs run

The Linux self-test, `python -m unittest discover -s checks -t . -p "test*.py" -v`
and `python -m unittest checks.long -v` passed, 692 quick and 11 long
tests. Used a single BLAS worker for the Linux regressions while a
separate four-worker measurement ran. `python native/build.py` on
Linux verified the same two native hashes as Windows. See [Windows
native verification](https://github.com/14cole/20261028_GRIM/actions/runs/53197482537/job/164736731172)
at `9753396` for both hashes, the 692 and 11 tests and 171 additional
compatibility checks. `python -m checks.audit` verifies 205 earlier
comparisons. The new checks run with `python -m checks.vehicle_report`.
`git diff --exit-code e1b9fb5 -- fullwave native bundle.py` confirms
the implementation is unchanged. Continue only the requested grids
and handoff.

## Complete the supplied reference comparisons

`python -m checks.vehicle_runs fine` on the pinned drawings produced
twelve additional complete Windows sweeps with all four channels.
[VEHICLES](results/VEHICLES.md) and [the miss list](results/vehicle_misses.csv)
use both reference channels at every angle. The fixed fine pass
has 99.048% within 1 dB above or at −40 dBsm. Two PEC and one
fully coated samples exceed 3 dB. Five bare and one fully coated
samples cross the floor from below. Total 9 in 17,376 compared
with 24 initially. Finer discretization does not certify every look.
All controls, digest checks and RcsGrid reads pass. The asymmetric
and physical layer grids stay separate from these counts.

## Physical dielectric layer at 3 GHz

Both Windows layer grids completed and loaded through GRIM. Archive
the results separately from the missing-fin jobs. Use
`python -m checks.vehicle_runs layer-3-A layer-3-B`. The 100 in
assembly rocket on a perfect conductor has separate coat boundaries,
relative ε = 2.72 − 0.08j, μ = 1 and nominal depth 2 mm. The
[measured geometry checks](results/VEHICLES.md) show how a flat cap
at an acute edge changes the normal advance. Across four channels
at 724 directions, twelve samples above or at the floor changed by
more than 3 dB between grids and one weaker sample crossed it. Worst
above-floor difference 10.045 dB. Three co-polar disagreements. No
external control. All missing-fin Windows cases except the two
10 GHz coated grids have also completed. Await those results.

## Complete both meshes of the one-mirror vehicle

All twelve Windows grids for the seven-fin geometry completed
and passed GRIM reload. Reproduce with the `seven-` commands
in [VEHICLES](results/VEHICLES.md). At 10 GHz the finer impedance
run used 9,330.0 MiB, 26.420 GB of scratch and 8,806.31 s. It
exceeds an hour. Across both meshes there are 40 co-polar disagreements
and 164 across all channels at that frequency and coverage. The worst
above-floor difference is 26.934 dB. The two meshes do not certify
the high-frequency fields. See [all misses](results/vehicle_misses.csv)
and [warnings](results/vehicle_alerts.csv). After verification I
interrupted the redundant Linux copy of that job. It released its
scratch and left no grid. No partial timing is in the tables.
Next write the final review handoff and stop.

## Final review handoff

[HANDOFF](HANDOFF.md) points to the code and complete measurement tree
at `2fe40151f1474ba03d39f0aa163b4b07abfe2016`. No solver changes.
Rechecked `python -m checks.vehicle_report`, `python -m checks.catalog --check`
and `python -m checks.audit`. The offline report reproduced byte for byte.
A separate amplitude-ratio check on the retained NPZ files matched all
587 CSV entries by run, row and polarization. The CLI and Python box
examples produced grids that GRIM loaded. No measurements are pending.
Stop here for independent review.
