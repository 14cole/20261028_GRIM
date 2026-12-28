# BoR computation and controls

A body-of-revolution solve meshes the generating curve, solves for azimuthal Fourier modes, and sums their complex fields for each requested aspect. The solve preview reports its backend, expected memory use, and number of mode workers.

## Geometry and angle conventions

Generatrices use `(rho, z)` with nonnegative radius. A closed body runs from
the positive-z axis endpoint toward the negative-z endpoint, so the left normal
`(-z', rho')` points outward. Aspect angles are measured from positive z and
span 0 to 180 degrees. The solver uses outgoing `exp(-i*k*R)` kernels and
passive material inputs with the corresponding signed loss convention.

BoR scattering uses `sigma = 4*pi*abs(amplitude)**2`. Two-dimensional scattering
width uses a different normalization; do not combine raw amplitudes without
the conversion implemented by the feature-assembly tools. See the
[geometry guide](GEOMETRY_INPUT_CHEATSHEET.md) and
[material format](MATERIAL_CSV_FORMAT.md).

## Memory and concurrency

Requested mode workers are an upper bound. The preview and runtime select the
largest concurrency that fits the memory limit, including operator storage,
factorization workspaces, near-integration scratch and safety margins. If one
worker still cannot fit, the solve rejects before preparing operators. The
desktop preview resolves Auto across the complete frequency sweep and reports
the selected backend and worker range. Each frequency's `modal_execution`
records its admitted `worker_plan`; the precise runtime plan uses the actual
near-pair lists and can admit more workers than the conservative preview.

`compressed_storage_mib=0` resolves to the automatic storage budget, divided
among active workers. The estimator and factor construction use the same cap.
The cap covers retained compressed payload; FFT, factor construction, and RHS
workspaces also need memory. Estimates are reservations, not measured RSS.

`table_precision='auto'` retains double precision. Single precision requires
an explicit `single` setting and cannot be used with compressed assembly.
Residual and condition checks do not certify quadrature/coefficient accuracy.

With automatic factorization and assembly, the preview considers dense tables, dense streaming and compressed storage in that order. For a geometry-snapshot sweep it checks all requested frequencies, including frequency-dependent material properties and certification refinement. Direct calls on an already meshed generatrix can try another automatically admitted plan if the first is refused before assembly. A fixed factorization retains the requested backend.

The separate BoR execution option
`near_backend` accepts `auto`, `threads`, or `processes`. Process preparation
uses bounded ordered results and reuses one pool across the preparation phase.
Auto keeps small jobs on threads to avoid spawn/import costs. Entry scripts
need the standard `if __name__ == '__main__':` guard. Unguarded scripts,
frozen executables and interactive hosts use threads.
`near_preparation` records that plan. Direct private preparation without a solve
plan retains the conservative 1 GiB scratch cap. Paired native sampling runs
within these workers without creating an additional OpenMP team per task.

RAM admission includes full accumulated/contribution field arrays and the
frequency/aspect output grid, even when RHS solves use bounded batches.
BLAS limits are selected after mode-worker admission and share the allocated
CPU budget among the workers actually used.

## Modal and quadrature controls

Automatic mode selection starts with a margin above the incident bandwidth. If the Fourier tail has not converged at the cap, the solver can extend it twice. It checks the larger allocation and computes the additional modes while retaining the accumulated complex field. The result lists each extension in `automatic_mode_cap_extensions`. An explicit `n_modes` is an upper limit. The sum stops once two consecutive modes satisfy `mode_tol`. A cap reached before the tail converges results in a refusal.

Self, adjacent and junction panel pairs use graded integration. To compare two integration levels on the same mesh, choose **Advanced > Integration accuracy check > Compare with finer integration** (`quadrature_check='refine'`). The comparison publishes the refined result only when the complex fields agree. To test the geometric faceting error, use a mesh convergence check. The solver also records the EFIE reciprocity defect in `near_quadrature.efie_near_block_asymmetry_max` and warns if it exceeds 1e-3.

## Execution details

`scripts/check_speed_paths.py` reports whether a machine can
use the native samplers, the 2-D native libraries and an optimized BLAS (exit
status 1 when any would fall back). Each BoR frequency's
`metadata["per_frequency"]` entry records what a solve used:
`stream_sampling_backend` (`banded_native_pairs` natively), `stream_far_compression`
(null for the dense store; its `backend` is `processes`, or `threads` when no
process pool was admitted, for example because the entry script has no
`if __name__ == "__main__":` guard), `stream_spill_gb`, `near_preparation.backend`,
and in `modal_execution.systems` each mode's factor `backend` with any
`mirror_fallback` or `hierarchical_fallback`. A top-level
`automatic_factorization_fallback` marks a switch to the compressed
factorization. 2-D results record `linear_backend` (`cpu_hierarchical` for the
hierarchical factor, `cpu` for LU), `dense_fallback_reasons` and, for automatic
runs, `backend_selection`.

## Bounded near and rectangular storage

Self near blocks accumulate directly into preindexed nodal destinations. EFIE
and MFIE combine repeated node pairs; IBC also keeps the source element in the
key so arbitrary element impedances are weighted exactly as before. No full
uncoalesced coefficient cache is constructed first. Independently integrated
reciprocal EFIE pairs are compared before accumulation, preserving the existing
near-quadrature diagnostic. Planning keeps the older conservative upper bound.

Element pairs that differ only by a shift along the axis, as on a straight
tube, are integrated once and used for each of them, within one surface and
between two. Radii and distances count as equal only within the rounding of the
coordinates, so the fields agree with those of separate integrations to 1e-12.
`near_quadrature.prepared_modal_bands` records `pairs` and `integrated_pairs`.
On a 48-inch metal rocket whose tube is three quarters of its length, about a
third of the pairs is left; with 4 workers 3 GHz takes 1.5 s instead of 2.7 s,
6 GHz 3.6 s instead of 6.2 s, and 10 GHz 10.1 s instead of 15.7 s. Bodies
without a straight tube take as long as before.
For the 2,000-element sphere topology, 63,088 raw corner entries reduce to
19,773 nodal entries or 35,544 source-aware entries: at a mode cap of 128,
520.9 MB per raw four-component family becomes 163.2 MB or 293.5 MB respectively.
These are retained coefficient byte counts, not measured process peak memory.

Double-precision cross streams selected by `far_compression` use complete
original quadrature samples in rectangular nodal tiles. Only geometrically
separated tiles whose supporting elements contain no near pair may be reduced.
An SVD proposes factors; comparison against **every original coefficient** must
pass the existing 1e-10 relative Frobenius tolerance and save payload bytes.
Otherwise the exact tile remains dense. Near integration, signed-mode parity,
mode caps, mesh, and material properties are unchanged. This avoids a new
coefficient-accuracy assumption based on sampled rows or solve residuals.

The rectangular store can spill packets to disk under the solve's storage limit. The `stream_spill_gb` record reports the amount written.

See the [numerical methods](NUMERICAL_METHODS.md) for the boundary equations, interface weights and numerical limits.
