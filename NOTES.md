# Windows research log and data guide

[Engineering report](README.md) · [Procedure](REPRODUCE.md) · [Assignment](https://github.com/14cole/20261028_GRIM/blob/1c1fcef1c3aaf1d9048cb02ba20561739f397999/orchestration/assignments/G2D-0058-v001.json) · [Source and environment digests](data/environment.json)

## Timeline

All times below are UTC on 22 December 2026. Sequence numbers follow the Windows process creation order.

| UTC | Observation and decision |
| --- | --- |
| 00:49–00:53 | Reviewed the standalone kit, compared Git objects with the two manifests, verified admission headroom and found no competing compute job. Recorded the [owner acknowledgement](https://github.com/14cole/20261028_GRIM/blob/5c3ba0f49778bffbb255e2391145583089c57946/orchestration/progress/windows/G2D-0058-v001-001.json). |
| 00:58:42 | Sequence 1 completed the stock ramp solve and wrote all requested outputs. A local reporting check then stopped the sequence. See the reconciliation below. |
| 01:00–01:02 | Verified the existing capture and continued at sequence 2. Completed the remaining one-thread controls, audit and six checker tests. |
| 01:02–01:04 | Ran the four-thread controls and checker. Recomputed all field comparisons, inspected the error vectors, checked hashes and verified the [small-case checkpoint](https://github.com/14cole/20261028_GRIM/blob/75e63c842214e1110d76926f8f0a7f575e061191/orchestration/progress/windows/G2D-0058-v001-002.json). |
| 01:04–01:08 | Sequences 36–42 completed the one-thread cards pairs and timing check. |
| 01:09–01:11 | Sequences 43–49 completed the four-thread pairs and timing check. Final process exit was at 01:11:31.854 UTC. No replacement trials were run. |
| After measurement | Compared all private record digests, operator evidence, solution and field hashes, stage times and process counters. Constructed these compact data tables from an explicit selection of fields. |

## First capture accounting

The first stock run returned exit code zero. Windows confirmed containment, sufficient RAM and commit, a clean exit and no remaining job members. The measurement kit wrote a complete record. My added reporting condition expected its `rhs` field to equal 722. The record contained 564. The wrapper marked its post-check unsuccessful and stopped before the next solve.

The [sweep input counter](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/linalg/sweep.py#L275) counts the requested columns. The [factor event](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix_factor.py#L383) counts columns presented to the numerical factor. They can differ under angular compression. In each channel, 361 requested columns used 26 basis columns plus 256 direct columns. The four returned arrays had 1,422 rows with widths 256, 105, 256 and 105. Their hashes, dimensions and finite values and the 361 × 2 field array were verified directly. Dense LU subsequently checked all 722 columns.

I kept the original wrapper, exception, unsuccessful post-check seal, result files and an additional coverage certificate. The next wrapper verified that specific immutable capture, checked 361 requested inputs in each channel, and reconciled factor counts separately. All later checks retained the same numerical thresholds, process guards, kit, solver and observation code. The first capture was never recreated. The [process ledger](data/processes.csv) marks it `corrected_column_accounting`.

## Observations and limits

- **Memory visibility.** Each timed kit high-water value matched the Windows high-water samples obtained by the external observer, including both working set and commit. The observer first saw the final peaks about 5.46–6.81 s before the measured entry returned. The 100 ms samples bound the observation times only. A stage or allocation trace would be needed to attribute each peak precisely.
- **Large-case checks.** Work was identical within each pair. The sampled backward-error limit stayed at 1e-12. The distinct operator error diagnostic uses 1e-11. The timed runs retained no solution matrices, direct angular RHS hashes, mesh hashes or large dense reference. Their field hash, fixed scene digest, mesh counts, dispatch and operator records agree. Large-mesh coefficient or solution-array bitwise equivalence cannot be claimed beyond the retained records.
- **Uncertainty.** Light reduced the working set and commit in both orders, for each budget. There are only three matched pairs with one light-first pair at each budget. There was no randomization, equivalent-frequency replication, cold-cache isolation or direct memory-bandwidth measurement. The ranges in [summary.csv](data/summary.csv) describe the observed spread. They do not characterize the distribution on other machines. No workloads or thread budgets were pooled.
- **Regressions and ambiguity.** Light required more setup and projection time. The kit's [light installation](https://github.com/14cole/20261028_GRIM/blob/9f84c262075accdf78937785053ebffbbb1bf9a8/memory.py) reads, rewrites and compiles Python function text in memory. Setup includes that work along with imports, so only the interval is identifiable. Both CPU and wall time had unfavorable pairs. Some small one-shot cases used more memory than stock, which uses a different assembly path. Sequence 33's mixed control used 593.81 MiB of commit versus 569.12 MiB for sequence 32. This inactive path had no shared queries or projection events. There is no replication to assign the difference to a cause.
- **Warnings.** Each solve reported the dangling endpoints of its open sheets. All normal quality gates passed. There was one transient process-sampling race in the offline four-thread checker, sequence 35. The checker exited zero with a clean job. All 44 solver captures had zero such races. No native solver guard failed, no measurement process was killed, and no process reached the one-hour supervisor limit.
- **Prior work.** The scheduling timeout, unmatched A3 and deferred settings were preserved. No PR, production checkout, product dispatch, forecast or machine setting was changed. No optional large fan, additional seed, failure injection, GUI, pool scheduling or 3D workload was exercised.

## Data guide

Join numeric tables by `sequence`. The accuracy tables identify small runs by threads, case and arm, then channel and batch. Empty cells mean unavailable or inapplicable. Integer byte fields use bytes and MiB denotes 2²⁰ bytes. SHA-256 values refer to the exact bytes identified below.

| Record | Scope |
| --- | --- |
| [Environment](data/environment.json) | Main and kit pins, library and source manifests, trusted observer digests, host, limits, flags and record counts. |
| [Runs](data/runs.csv) | 44 solver invocations. Solver, setup, process, CPU, stage, peak, geometry, seed and output records. The operator signature hashes the kit's ordered pair of factor summaries. The mesh hash is present only in small audits. |
| [Processes](data/processes.csv) | 49 process returns including the five offline checks. Native exit times and CPU, supervisor time, minimum sampled system headroom, resource samples, containment, scratch and per-invocation archived output volume. |
| [Memory](data/memory.csv) | Captured admission and construction counters. Some earlier solver records are summarized or omitted by the solver. Only retained checks contribute to the two requirement maxima. The ratios use the process high-water reading divided by the retained compressed solve requirement. They are not simultaneous allocator measurements. |
| [Per-channel work](data/channels.csv) | VV and HH records including requested and factored columns, angular fallback counts, ranks, operator and inverse storage, condition method, validation sampling, refinement, error diagnostics and forecasts. The [inverse implementation](https://github.com/14cole/20261028_GRIM/blob/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST/ghost_backend/compressed/hmatrix_factor.py#L158-L166) distinguishes observed rank from the configured ceiling. |
| [Stage times](data/stages.csv), [calls](data/stage_calls.csv), [assembly components](data/assembly_components.csv) | Inclusive solver durations in seconds. The assembly summary uses `hmatrix_assembly` where available and `operators` on dense runs. Components or parallel tasks may overlap. Adding all stage times would double count work. |
| [Batch audit](data/batch_audit.csv) | 96 batches. Finite full-row maxima, first maximizing azimuth, failure counts, RHS and solution digests and hashes of physical, equilibrated and field error vectors in ascending angle order. |
| [Field audit](data/field_audit.csv) | 48 channel records. Per-polarization normalized error, magnitude and phase checks, signal floor coverage and field digests. |
| [Per-pair effects](data/pairs.csv) and [summary](data/summary.csv) | 16 metrics for each of six pairs. Lower values give negative changes. Percent changes use the paired arm as the denominator. Zero baselines have no percentage. Each budget's summary includes the light-first observation separately. |
| [Capture seals](data/seals.csv) | Digests of the retained private files and the prior seal. No private log, environment dump or solution matrix is included. Reviewers can verify internal consistency and compare fresh captures. Private hashes alone cannot independently establish the underlying observations. |

The full operator record digest covers the solver's per-polarization `compressed` dictionary. The inverse digest covers the final preconditioner dictionary apart from its time-dependent `construction` resource record. Both use sorted compact JSON with ASCII escapes. Shared geometry requests appear in both channel records. To count geometry work once, subtract the shared entries or calls from the two-channel sum. These counts need not count distinct matrix indices. Separate retained arrays are summed once per polarization.
