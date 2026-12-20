# Measurements and interpretation

[Results](README.md) · [Reproduction](REPLAY.md) · [Source patch](native-p1.patch) · [Open questions](REVIEW.md)

## Controlled changes

The starting point is [main at 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4). The changes follow a [shorter scheduling and assembly study](https://github.com/14cole/20261028_GRIM/blob/23a9410c12c1d17f378affe3e5945c48d8df6c8a/README.md). This experiment keeps per-frequency meshing, P1 elements, double precision, the original method selector, fit, inverse tolerance, validation limits, residual checks and live memory checks. It adds no solver option.

### Native assembly

The [new native code](src/near.c) does two kinds of work inside existing batched P1 routines.

1. For separated near panels with a fixed tensor rule, it directly produces a distance and an unscaled normal dot product for each quadrature point pair. This avoids materializing a two-coordinate broadcast difference and temporary arrays for squaring and projection.
2. For ordinary touching panels it computes the real-valued geometry and observation basis, then applies the source weights and optional signed normal projection to kernel values. It writes temporary pairs directly. This leaves the original NumPy contraction and the order of the complex products in place.

The Bessel functions, complex Green kernels, integration rules, polynomial path, acute-corner correction, singular handling and recursive subdivision stay in GHOST. Far interactions and factorization use the original algorithms. The [Python interface](src/p1.txt) validates dimensions and obtains contiguous, aligned buffers. Each call owns its outputs. The C routines allocate no memory, launch no threads, and retain no pointers. The compiler has floating-point contraction disabled. A missing or old library falls through to the existing Python path. Recompiling and testing the currently shipped near library on other platforms remains separate release work.

The initial airfoil run used the [standalone shim](src/build_near.py) from the pilot plus the scheduler. All material runs with native code, the second combined airfoil trial and the standalone integrated airfoil trial used the revised implementation inside GHOST's near library. Both builds use the same arithmetic functions. The Python wrappers, library and build path differ. The two combined airfoil timings are reported separately. The [hash table](bench/source-hashes.json) and [patch test](src/patch_check.py) identify them.

### Memory-aware scheduling

The existing pool already admits frequencies concurrently and reserves memory for the interpreters. The experiment affects only eligible automatic fresh 2D monostatic P1 sweeps.

- [Width comparison](src/width.txt) estimates a first-fit schedule with the actual grants and compares a narrower pool of two-core teams on poorly packed all-dense plans. It limits the extra plan to at most 16 cores and 64 frequencies, retains batch widths, rejects disk or compressed plans and assumes a square-root-of-two thread speedup with a 13% margin. This is a heuristic. It does not predict H-matrix speedup.
- [Copy allowance](src/reserve.txt) increases per-worker grants within spare capacity after reserving the most expensive simultaneous group. The increment per worker is capped by GHOST's copy margin and 75% of the surplus divided by the width. [A final floor](src/floor.py) prevents later paired-polarization pricing from undoing that increase. Shared output, interpreter and live memory checks remain in force. The solver can still reject a dense attempt, for example when allocator pages remain resident after a previous frequency.

A scheduler build can choose exactly the original plan. The [plan queries](tables/plans.csv), actual [grants, fallbacks and backends](tables/frequencies.csv) and [capacity trace](tables/capacity.csv) identify what ran. Changes in backend from a later retry can change fields slightly even if the initial plans were identical.

## Timing and resources

Each run contains 10 distinct integer frequencies from 1 through 10 GHz. A frequency returns 361 monostatic angles including both endpoints and both polarizations. The harness verifies order and finiteness, records the field digest and compares all 7,220 complex samples per sweep. A 4-core Linux cgroup with 16 GiB of memory ran one timed sweep at a time. GHOST controls thread pools within the four-core ceiling. The harness starts BLAS at one thread, disables mirror LU, uses automatic workers and factorization, global meshing, a 256-column angular batch, automatic RHS compression and condition estimation. It collects rather than aborts on a failed quality gate during timing and the postprocessor requires every gate to pass.

| Case | Geometry | Requested RAM cap |
|---|---|---:|
| air | Repository airfoil.geo in inches, mesh generated per frequency | 13.68 GiB |
| magnet | [Six-sided magnetic body](fixtures/magnet.geo), relative permittivity 3.8−0.12i and permeability 1.42−0.08i | 3.40 GiB |
| pair | [Unequal inclined bodies](fixtures/pair.geo) with two lossy materials | 3.40 GiB |
| coat | [Offset PEC core](fixtures/coat.geo) inside a lossy polygonal coating | 3.40 GiB |
| generous | Same magnetic geometry and sweep as magnet | 13.68 GiB |

The three material geometries use meters. The magnetic control at two budgets tests sensitivity to memory pressure. They are purpose-built fixtures, not a statistical sample of customer cases.

For the material cases the arms are original main, integrated native only, scheduling only and both integrated changes. The first pass rotates order by case. The second pass reverses the common arms. Scheduler alone has a single observation at 3.40 GiB and two on the higher-budget magnetic control. The airfoil order is shim plus scheduling, main, other cases, main, integrated plus scheduling, integrated only. See [airfoil launcher](src/air.sh) and [material launcher](src/materials.sh). The published summaries use medians. With two observations the median equals their mean. No confidence intervals, extrapolated core counts or Windows performance estimates follow from this run.

Elapsed time surrounds the real fresh-sweep call. It includes planning, new workers, waiting, retries and result collection. It excludes starting the parent interpreter, parsing the input file and writing the measurement files. A short native build and small verification probes ran during parts of the initial pair. The first shell wrapper was edited to queue a further pair while open. It emitted a parse error after both solvers had exited and both complete result sets were saved. Their gate, count, ordering, field checksum, worker trace and telemetry checks passed. The final launcher has been syntax checked.

Stage times are **sums of instrumented worker intervals** for successful attempts. Intervals can overlap across workers, and operator work can be nested inside hierarchical assembly. Never sum across nested stage labels or subtract the sum of failed attempts from elapsed time. The comparison of returned methods is especially important when a large count of failed dense attempts changes the amount of hierarchical work. The [paired diagnostic](src/paired.py) times the full affected routines on real block inputs, reversing call order on a second pass. These calls share a process and warmed inputs. The timings illustrate where the arithmetic helps and are excluded from end-to-end time.

The monitor samples the parent and its descendants about every 250 ms. RSS counts shared pages once per process. PSS apportions shared pages. Separate maxima can occur at different instants. Shorter allocation spikes may escape sampling. Memory grants are conservative reservations, never measurements. Live host capacity can lower the effective cap. The [slot calculation](src/diagnostics.py) integrates assigned cores times worker duration over four times the elapsed sweep time. It estimates when the cheapest pending grant would have exceeded the cap. It measures neither actual CPU utilization nor a safe reduction in RAM allowances.

## Accuracy and physical checks

- Cross-run fields compare each observation to its matching main observation, per frequency and channel. The comparison is the maximum absolute complex difference divided by the reference channel's peak. The first baseline is used for integrated-native-only airfoil. Exact means matching complex array bytes in the timed results.
- [Direct LU](src/air_reference.py) forces one thread and uncompressed angular RHS on main at 1–4 GHz for the airfoil. The stored residual pairs here belong to the reference solves. Above 4 GHz, the field check is against the main sweep, with the original solver gates. No independent all-row airfoil certificate is claimed.
- [Material validation](src/validate.py) compares all timed fields to main's independent one-thread same-mesh dense solves with direct RHS. A separate [instrumented replay](src/auditrun.py) of the combined sweep saves solution columns temporarily, checks matching excitation vectors and recomputes the true full residual against those dense matrices. It evaluates both existing physical and row-equilibrated backward errors for every column. Replaying can change backend selection. The JSON lists exact replay matches, so the replay residuals are not attributed to unobserved timed columns.
- The numerical comparison levels remain 1e−12 for each backward error and 1e−10 of channel peak for complex fields. Exploratory magnitude and wrapped phase differences use 20 log10 of the amplitude ratio and the argument of the same complex ratio at or above −80 dB. Below that level, record absolute complex difference relative to the channel peak. A sweep with no weak samples cannot validate a deep-null rule. No target or production gate was changed.
- [Analytic series](src/series.py) evaluates a PEC and a lossy magnetic cylinder of radius 0.061 m, using the outgoing second-kind Hankel convention. The magnetic case matches field and normal flux, with the interior radial derivative weighted by the refractive index divided by relative permittivity or permeability. The PEC case uses the Neumann and Dirichlet coefficients. Sum integer orders −44 to 44 at backscatter, check through order 64, and apply the fixed GHOST normalization −4i. No fit to computed fields is made. Two of four frequencies are based on the first positive zeros of J₀ and J₁′. Compare 96, 192 and 384 straight edges to the continuous cylinders. These are independent physical checks. Agreement with dense LU alone measures algebraic agreement on a fixed discretization.

### Audit trail

During the initial material replay, a worker could solve one polarization, refuse a later memory grant, then replay the frequency with a different method. The first capture script recorded extra batches and rejected its own records for the coating and the 3.40 GiB magnetic case. The revised recorder numbers attempts starting at each TE solve and selects the completed two-channel attempt. The audit still requires exactly 722 columns, no remaining captures and matching RHS values. The two affected replays were rerun separately. Original timed sweeps never captured solution vectors.

The separate high-contrast checks use the warped outer boundary and offset dielectric interface from [the G2D-0020 study](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/src/scenes.py), with 260 chords each. [The control script](src/challenge.py) forces direct RHS for the dense reference. It checks automatic and forced compression against that reference, and compares solver outputs and per-batch solution hashes between trees. Dense matrices are digested before the factor is released. The 1 GHz control and 1.13 GHz reproduction are independent of the timing data.
