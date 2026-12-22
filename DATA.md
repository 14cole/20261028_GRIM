# Data dictionary and audit method

Every path below is relative to this evidence root. Use `seq` for one child of the primary plan. The six bistatic children have separate records keyed by case, arm and channel. All per-angle results are text, with no raw operators, factor files, solution arrays, executables, personal paths or machine identifiers. SHA-256 values for local-only artifacts identify records retained locally.

## Identities and units

| Label | Meaning |
|---|---|
| `audit` | Full instrumented monostatic comparison, 361 angles and VV/HH |
| `tile` | Same sweep after deliberate nested-fit refusal |
| `fault` | One controlled recovery mode, capped at one computational thread |
| `timing` | Fresh uninstrumented driver, separated from matrix and error capture |
| `auto` | Large automatic timing, one pair per geometry |
| `wide` | Separate instrumented automatic run on a large mesh |
| `single` | One large same-mesh stock dense reference polarization per process |
| `stock` | Unmodified main with requested hierarchical compression |
| `old` | Frozen G2D-0061 near and proxy paths |
| `new` | G2D-0063 full research candidate, including working memory edits |
| `bare` | Full candidate forced onto its ordinary tiled recovery path |
| `solve` | Separate tiled solve check, without the extra tile row test |
| `checked` | Separate tiled solve check plus the per-row tile acceptance guard |
| `ref`, `VV`, `HH` | Unmodified dense LU. The last two labels are single-channel references |

VV corresponds to TE and HH to TM. Channel angles are degrees. Stage times are seconds. Byte columns use a B suffix or an explicit bytes name. MiB and GiB are powers of 1,024. Missing or inapplicable observations are blank. A blank is never evidence of zero work. Import angle masks as text. A space separates ranges. All indices are zero based except the primary process sequence.

[Meshes](results/meshes.csv) binds each [synthetic snapshot](results/scenes) to a mesh and system size. The snapshot digest is SHA-256 of Python's default `json.dumps` with sorted keys over the tuple of path-free geometry, units, GHz and polynomial degree. Mesh hashes cover node coordinates in little-endian float64 followed by rows of little-endian int64 containing segment type, IBC flag, positive and negative material IDs and node IDs. Array digests use contiguous C-order payload bytes. [Batch identities](results/batches.csv) record RHS and delivered X hashes before far-field reduction. Within each comparison the mesh and RHS must agree. Never use a dense reference from another geometry, assembly or solver version to form a solution.

## Full-row comparisons

* [Cases](results/cases.csv), [channels](results/channels.csv) and [batch errors](results/batch-errors.csv) give the three acceptance counts, their union and separate maxima. A maximum may occur at a different angle for each metric. First occurrences are reported on ties. Batches begin at 0 and 256, with counts 256 and 105.
* [Per-angle files](results/angles) are keyed by sequence, label and angle. `physical`, `eq` and `field` retain full precision for independent thresholding. [All misses](results/misses.csv) lists every failed column once, including overlaps. [Angle masks](results/miss-angles.csv) give the same events as inclusive ranges. A range 0–360 includes both endpoints.
* [Dense scales](results/dense-scales.csv) gives the two reference norms, scale spreads and matrix and scaling digests. All error sums and maxima use all original rows. [Linux overlap](results/linux.csv) compares counts and peaks against the pinned kit tables at the corresponding labels. Cross-platform comparisons are descriptive. A different mesh digest bars any claim of identical arrays across platforms.

Let A be the original independently assembled dense operator, H the compressed operator returned to the solver, b a single original excitation, x the delivered coefficients and x₀ the stock dense solution. Use positive dense row and column scales r and c, R = diag(r), C = diag(c). For any column residual v the two reported measures are

```text
p(v) = ||v||∞ / (||A||∞ ||x||∞ + ||b||∞)
q(v) = ||R⁻¹ v||₁ / (||R⁻¹ A C⁻¹||₁ ||C x||₁ + ||R⁻¹ b||₁)
```

The acceptance criteria are p(b − Ax) ≤ 1e−12, q(b − Ax) ≤ 1e−12 and |f − f₀| / max_angle |f₀| ≤ 1e−10. The last quantity uses the complex amplitude difference and the dense peak for that polarization. A column exceeding several limits contributes once to `any_misses`. All 361 columns are included in the field test even below the diagnostic amplitude floor.

The driver checked every ordinary delivered solution against the matching dense factor and recorded each column's p and q. For the forced faults, a successful solution was replayed against the previously captured matching dense matrix, RHS and scales. Dense reference solutions were separately checked against A. Offline, in one-thread arithmetic, apply the stored H blocks in solver order, check block coverage and restore original row order. The exact residual identity before roundoff is

```text
b − Ax = (b − Hx) + (H − A)x
```

The `h_` and `op_` columns normalize these two vectors **using the same dense scales and denominators**. The approximation vector comes from subtracting the two residuals. The norms of the terms need not add. On hierarchical audit and wide rows, `near_eq` and `far_eq` come from direct block differences applied to x. `direct_eq` first adds the signed contributions. Roundoff can differ from the subtractive form. Tile rows have no near/far split. On a dense retry H = A. None of these diagnostic terms replaces the acceptance tests.

`scaled_row` and `op_scaled_row` locate the largest absolute scaled residual entries within a column. `solution` is ||x − x₀||∞ / ||x₀||∞. `d_physical` and `d_eq` refer to dense self checks. `replay_` quantities compare the independent application to the in-process check. `strength` is |f₀| divided by the channel peak. Absolute dB and phase errors are reported only for strength at least 1e−4, using |20 log₁₀ |f/f₀|| and |arg(f/f₀)| in degrees. Their absence near a null has no effect on field acceptance.

## Implementation and resources

* [Runs](results/runs.csv) lists the selected backend, condition estimate, factor columns and resource costs for each primary job. [Paths](results/paths.csv) records actual library loading, OpenBLAS pool budgets, native near work and the proxy event. [Library digests](results/libraries.json) identify loaded binaries. Loading a library does not establish an eligible call. `panels` counts accepted work, `unsupported` records delegation and `proxy` is the driver's observed proxy state.
* [Factors](results/factors.csv) gives per-polarization retained storage, operator ranks, inverse data, solver checks, refinements, forecasts, accepted upgrades and fallback counters. Storage sums on the run table include both reported operator payloads. Inverse storage uses each final inverse. These sums are distinct from process peaks and exclude temporary storage. `geometry_coefficients` and `geometry_queries` in runs count shared work once by dividing each factor count by its reported target share before summing. [Layouts](results/layouts.csv) counts actual stored blocks, matrix payloads, dense equivalents, ranks and tile admission. Reported retained bytes can include storage beyond the numeric payloads.
* Each factor's sample count, sampled errors, probe checks, row-error bounds and internal backward errors describe the product checks. They do not measure full-row error on the original dense system. [Sweep](results/sweep.csv) covers solved versus delivered columns, QR, basis reuse, numerical fallbacks and internal residuals. A solved column can be a basis vector. [Corrections](results/corrections.csv) records direct retained-check calls and batch widths. `did` records a pre-check over 1e−12. These widths do not count unique failing azimuths. [Weights](results/weights.csv) gives scale selection before a fit, including fits later refused.
* [Paired diagnostics](results/paired-diagnostics.csv) compares instrumented old to new, bare and solve to checked, and one to four threads. Left and right identify the denominator and numerator, respectively. Complex changes use the left channel peak. Compare each side to the separate dense references for acceptance.
* [Injections](results/injections.csv) preserves driver outcomes, errors and causal exceptions. [Warnings](results/warnings.csv) records scene diagnostics. [Prior Windows controls](results/prior-windows.csv) links the historical comparisons. [Observation identities](results/observation-notes.json) includes the pre-timing review receipt and helper digests. Runtime warnings captured locally by the fault driver are counted separately in its trace. The observer interruptions are in [the log](LOG.md). [Series](results/series.csv), [convergence](results/convergence.csv), [bistatic channels](results/bistatic6.csv) and [bistatic incidences](results/bistatic-cols6.csv) are supplementary physical checks.
* [Resources](results/resources.csv) covers free physical RAM and free system commitment separately, job membership and exit, sample intervals, admission counters when available, raw seal hashes and UTC timestamps. `process_commit_peak_B` is the maximum observed Windows PeakPagefileUsage high-water mark for the primary child. `working_set_peak_B` uses the larger of its peak working set and the value observed in the child. Tree RSS, tree private commitment and temporary occupancy are sampled instantaneous maxima. They can miss short events. A zero temporary sample does not rule out short-lived I/O. Raw matrices and logs written outside the temporary directory are excluded. The local records are retained separately.
* [Stages](results/stages.csv) uses the driver's profile. Timers can nest and should not be added. `compressed_assembly` includes the relevant construction work on the compressed route. `rhs_compression` can include solves. Solver time spans the execution context and solve, kit elapsed includes driver setup, process time uses Windows creation and exit timestamps, CPU is process user plus kernel time, and supervised wall includes the launcher wait. Audit callbacks and instrumentation make the corresponding times unsuitable for paired speed estimates.
* [Pairs](results/pairs.csv) reports new minus old, with percent calculated as 100 × (new / old − 1). [Case medians](results/case-medians.csv) takes medians of adjacent paired changes. The two time columns themselves are within-arm medians. [Summary](results/timing-summary.csv) gives each case equal weight in the median and provides the separate ratio of sums. Negative means lower. Read [identity checks](results/timing-identity.csv) before using a timed result. Clean timing captures rank, operator bytes and coefficients from the kit. Use linked instrumented rows for the inverse, queries, retries, correction and warning breakdown.
* [Variation](results/timing-variation.csv) flags solver times more than 20% from their own three-run median, an interpoll gap over 0.5 s or unchanged sampled CPU for more than 0.5 s. This is a descriptive review aid only. It excludes no measurement and changes no solver or accuracy threshold. Fresh processes include import and startup in process elapsed. No thermal or CPU frequency lock, cache flush, scheduler change or manual adjustment was used.
