# Review of Claude’s five backend investigations

Product baseline `414bb11`. Claude study `claude/stoic-johnson-3i6k4f` at `f2727f0`, plan `cf3917d`. Candidate `codex/ghost-cubic-after-quadratic-probe-stall` at `e2fe358`, PR #33. See `ARCHIVE_CHECK.md` for a field-by-field audit of Claude's results and `NUMERICAL_CHECKS.md` for the refinement and storage experiments. The independent physical tests below start from the public GHOST entry point except where a diagnostic matrix or an assembly microbenchmark is identified explicitly.

## Decision

PR #33 was merged to main at `b541b71c123facdc9b9462f5c527c8d6d955cf3b`. Its entire tree matches the tested candidate `e2fe358`. The product diff is limited to the certified routing controller, its failure diagnostics, focused regression tests and the run-profile explanation. The only user-visible change is Automatic's backend preference on a previously stalled mesh and the corresponding diagnostic entry. There is no new setting or backend.

## 3a. Which backend should start the cubic mesh?

The actionable change is an order preference for a narrow sequence in certified Automatic. A quadratic Compressed solve raises the typed hierarchical GMRES condition-probe stall before field solves. Dense completes that quadratic pass. On the first cubic check over the same panels, if Compressed would run first and Dense is already admitted, the candidate tries Dense first. It leaves the usual quality and mesh checks in force. It records the original and effective choice and the reason. Repricing a previously unfunded cubic Dense solve ahead of Compressed would be a different policy. No evidence here warrants that extension.

We reproduced the archived 13 GiB wall-time comparisons on the original fields and timer files. Pentagon fell from 381.2 to 234.7 s (38.4%), tilted strip from 271.4 to 195.7 s (27.9%). Pentagon and strip TE fields matched bit-for-bit. Strip TM differed by 6.91e-16 of peak, so the literal bitwise criterion missed. The 5.25 GiB headline uses a stock time from another day and product revision. On the 15 GHz airfoil, forcing Dense on an already-working Compressed run cost 529 s and 9.45 GiB versus 135 s and 1.68 GiB. The evidence supports retaining the normal choice until an actual stall occurs.

The text overlay reordered the loop by matching an exception message and left contradictory metadata on the tilted strip (reported selection Compressed, actual cubic backend Dense). The candidate passes the typed result explicitly within the same mesh family. A tagged Dense scratch failure keeps the already admitted Compressed alternative available. Cancellation, unrelated I/O and quality refusals retain their existing handling. Explicit backend selections, protected workers and batch-planned selections retain their ordering. Results from one frequency do not carry into the next. A synthetic two-frequency check injected a stall only at 3 GHz and observed quadratic Compressed→Dense and cubic Dense. At 4 GHz it observed Compressed at both degrees. The full suite passed on Linux (121 tests) and Windows.

Fresh, paired measurements ran stock and candidate on the same hosted VM for each row. Linux ran stock first on the affected case and Windows ran the candidate first. Times include discarded attempts. Both polarizations were bit-identical between revisions across all 180 angles in every row. All jobs certified.

| Physical job | Platform | Stock | Candidate | Decision recorded |
|---|---|---:|---:|---|
| 500 GHz pentagon, 13 GiB | Linux | 452.7 s / 8.34 GiB | 304.1 s / 7.77 GiB | cubic switched to admitted Dense, 32.8% less elapsed time |
| Same pentagon and grant | Windows | 413.8 s / 6.95 GiB | 299.9 s / 6.90 GiB | cubic switched to admitted Dense, 27.5% less elapsed time |
| 410 GHz chevron, 6 GiB | Linux | 131.0 s | 132.3 s | Compressed succeeded, zero overrides |
| Same chevron and grant | Windows | 314.2 s | 327.4 s | Compressed succeeded, zero overrides |
| 382 GHz strip, 6 GiB | Linux | 362.4 s | 353.6 s | only Compressed initially admitted, existing Dense repricing at both degrees |

On both platforms the new and stock pentagon runs ended on the same certified mesh (see raw step records). Linux and Windows each passed 121 tests. The PR's macOS native-build and desktop CI passed on ARM and Intel. Timed routing comparisons on macOS and on a physical 32 GiB workstation are outside this data set.

A fresh same-VM serial sweep on Linux also certified both the 500 and 250 GHz pentagon jobs. The candidate (run first) took 564.1 s at 7.92 GiB. Stock (run second) took 716.8 s at 8.23 GiB. Only 500 GHz had an override. The second frequency retained its normal Dense/Dense order. All 720 complex samples were bit-identical. The process mapped the shipped native far kernel, table library and BLAS.

We independently tried to falsify the P2→P3 prediction on five additional conductor inputs, including rotated strips and asymmetric tapered hexagons. On all five, Compressed stalled at both degrees on the same panels and Dense certified the final result. The four hosted cases retain panel-endpoint hashes and typed failures. Their failed initial cubic attempt alone cost 42.0–56.4 s. Those are observed discarded attempts, distinct from a measured candidate speedup. This intentionally selected set cannot establish how often the trigger fires or succeeds across user geometries.

The desktop's Automatic frequency scheduler often runs more than one frequency in parallel. A single frequency, serial sweeps and frequencies retried by the parent after its pool drains can qualify. A worker with a reserved share of RAM, a batch-planned execution, or a request that explicitly chooses Dense or Compressed keeps its original order. Both candidates must fit the existing budget and the Dense live checks still apply. Per-job peak RAM can rise when an admitted Dense solve runs first.

## 3b. Why Compressed stalls, and whether to give up earlier

The mechanism fits the recursive approximate inverse. A well-conditioned full matrix can contain nearly singular diagonal submatrices in the chosen spatial ordering. An accurate off-diagonal factorization by itself cannot fix the cancellation that occurs when the algorithm solves through those diagonal submatrices. The raw parent condition numbers from Claude are 2-norm singular-value ratios for unscaled principal submatrices. The shipping full-system condition estimate uses equilibrated coefficients and the 1-norm. The ratio of those two reported numbers has no direct interpretation. The archive retained the largest 14 tuples in lexicographic order per build and includes a block error of 2.84e-12, so its ‘every block near 1e-14’ claim goes beyond the data. The relaxed GMRES physical traces in Claude's archive reached successive quadratic runs, not the planned direct test on the cubic mesh.

We checked four geometries at P2 and P3 using the shipping retained operators and inverse order. The P2 quarter SVD on the tilted strip was 4.94e14 versus Claude's 5.02e14. The other three P2 quarter SVDs reproduced to four significant figures. Using pivoted LU and a 1-norm estimate after scaling by the production equilibration, the untilted strip went from 1.46e15 on a working P2 half to 1.62e17 at stalled P3. The working chevron was 5.93e11 at P2 and 1.59e10 at P3. These large estimates identify proximity to roundoff, not precise digits beyond machine accuracy. A different candidate half-partition improved the untilted strip P3 to 1.36e13 on the tested child but worsened the working chevron P3 to 9.93e14. That measurement alone does not establish a better solver.

A new 5.65 m (18.5 ft) asymmetric channel at 15 GHz supplied a physical counterexample at the solver stage affected by the proposed early exit. The 4,228-panel quadratic Compressed solve completed for both polarizations even with initial condition-probe backward errors of 2.89e-4 (TE) and 6.59e-4 (TM). At cubic degree on the same panels, a TE probe went from 1.11e-3 to 1.14e-4 after one correction and then to 6.13e-17. Compressed completed the 180-angle cubic TE solve. An independent hosted run on that exact cubic TE mesh (12,684 unknowns, same endpoint hash) had a first error of 1.51e-3, still 2.22e-4 after one correction. It published all 180 angles within 4.69e-13 of funded same-mesh Dense. Compressed used 1.61 GiB in 101 s versus Dense at 5.31 GiB in 94 s, and both had a condition estimate of 226,331. In the original two-polarization job a later TM adjoint probe stalled, triggering the normal Dense fallback. This distinction matters: the proposed rule would discard valid work, and the existing fallback still had a genuine role on that mesh.

A complete 14.8 GHz run on the same 5.65 m body certified at 5,854 cubic panels / 17,562 unknowns. Stock Automatic took 716.5 s and 9.16 GiB, compared with forced Dense at 418.8 s and 10.07 GiB. All 360 complex field samples were bit-identical. On the first 4,170 panels, Compressed stalled in TM at both P2 and P3. On that same P3 mesh its TE channel succeeded with a first error of 2.07e-3 and first-correction error of 6.86e-4. Its field agreed with same-mesh Dense to 3.90e-13. This is an in-band example of a repeated stall and a real false rejection by the proposed cutoff. The two times compare stock backend policies. A candidate timing on this body was not measured.

The proposed 1e-4 first-error cutoff is unsound. On a known matrix with a full condition number of 1.375, the production hierarchical inverse started at 2.01e-2, still exceeded the cutoff after the first correction (5.58e-4), then agreed with Dense to 2.32e-15. At a more extreme subblock condition the same matrix construction induced a real typed stall; putting the two coupled indices in the same leaf removed it. See `refinement_witness.json` for every trace. The physical evidence and that controlled experiment support research into stable elimination or grouping. They give no basis for treating initial error or subblock condition number as a rejection threshold.

## 1. Assembly and CPU utilization

CPU time divided by elapsed time supports Claude's observation of 1.6–2.1 active cores on average on that four-CPU host. Python stack frames cannot distinguish native BLAS/OpenMP workers, all waiting threads, or interpreter overhead from native code inside a Python frame. The reported fractions of samples with one visible Python thread are not measurements of time spent running on one physical core. The sampler also labels several unrelated nested functions in hmatrix.py as visit, including matrix products and scaling. They cannot be added up as one assembly hotspot.

We tested an exact research prototype that reuses query-local row and column mappings and already-sorted node selections. Thirty query-plan comparisons across three geometries matched, including weights, jumps and membership. On fresh Linux processes, four CPU grant, two uninstrumented runs per version, the 6 GHz core/shell-plus-PEC case (2,178 unknowns) went from 7.44 to 7.08 s median. On the shipping 4 GHz airfoil (11,392 unknowns) the median was 51.41 to 50.83 s. All tested complex fields were byte-identical. Aggregate inclusive query time on the airfoil improved more than end-to-end time, because calls overlap and other solver stages dominate. On the hosted two-physical/four-logical-core VM the 6 GHz stock case took 10.08, 7.22 and 7.22 s with 1, 2 and 4 CPUs respectively. This is a small and hardware-specific opportunity. I would retain the current implementation unless a representative larger workload shows a larger benefit.

## 2. Starting mesh

Keep the shipping coarsening limit. All 16 comparisons certified. Only two of four geometries reached the predeclared time improvement of at least 25%. At coarsening 24, the dielectric job took 42.2 versus 101.4 s but peak memory rose 1.88→3.26 GiB. On the chevron the 24 setting took 147 versus 165 s and raised peak memory from 2.40 to 3.47 GiB. The dielectric and conductor pentagon both crossed the Dense preference boundary on the smaller cubic systems. Certification and agreement with the stock field do not supply an external accuracy reference. A global default based on these observations would trade memory for time on some inputs and make others slower.

## 4. Polynomial reuse

Leave the opt-in switch off by default. In the three hierarchically Compressed jobs the polynomial projection did not execute. Those comparisons say little about the cost or benefit of reuse when it actually runs. The pentagon did exercise it during Dense fallback (5.80 s projection, 2.45 s spool write, 2.38 s restore), and elapsed time was 395 versus 381 s. This is insufficient evidence to add a user-facing option or promote the existing experiment.

## 5. Tolerance and precision

Keep the current gates and factor storage. The tolerance ladder varied three settings together. Rescoring all 180 complex fields for both polarizations found a chevron change of 7.58e-8 at 1e-8 (report upper bound 2e-8), and 1.005e-9 at 1e-10 (reported upper bound 7e-10). At 1e-6 the chevron failed its exact sampled-row solve check after 788 s and peaked at 4.39 GiB. Stock finished in 165 s at 2.40 GiB. This is a complete-job failure even though other shapes produced fields.

Claude did not prototype complex64 storage. In a separate 12 GHz solve we rounded only stored far factors and evaluated them in double precision against the stock sampled-row operator check. Both polarizations failed the 1e-11 limit at approximately 2e-8. Maximum factor-array savings were 8.22–8.24 MiB per operator. This evaluates the proposed uniform representation. Selective or error-budgeted mixed storage remains a distinct, untested approach.

## Fixtures and scope

The reported 100 GHz ‘dielectric cylinder’ in all eleven recorded runs is a homogeneous lossy magneto-dielectric pentagon with exactly the PEC pentagon's five straight edges, 0.34 × 0.14 m. The 15 GHz material airfoil is the `fin_bumper` fixture in inches with 350 primitives. The two strips are rotated versions of one 20:1 rectangle. Counting these as different circle, polygon and independent strip geometries would overstate coverage. The runtime comparisons are fixture and hardware dependent. No dedicated physical 32 GiB workstation was tested. The macOS evidence covers native-build and desktop CI only.

## Separate 15 GHz reference-process failure

The independent full forced-Dense reference on the 5.65 m geometry stopped after approximately 26 min 45 s on hosted Linux. The wrapper exits with the child process's return code, and the observed shell exit was 245, consistent with a child return of −11 (SIGSEGV). No traceback, core dump or final fields were archived for that process. Its cause is undetermined. This was stock `414bb11`, not the routing change. It leaves the complete-job 15 GHz forced-Dense comparison unavailable. The 4,228-panel same-mesh reference and the complete 14.8 GHz reference both succeeded. The diagnostic trace is from GitHub Actions 47632861040, job 146029163244. A future reproducer should retain per-phase progress and resource samples even when the child dies, and enable native fault tracing before attributing the crash to a backend, allocator or library.

## Next objective

The implementation decision is limited to backend ordering. None of these results calls for a third backend or another user setting. If solver development continues, the most discriminating next measurement is the amplification caused by solving the two child systems in the actual off-diagonal-factor directions, followed by the backward error of the parent Woodbury correction. Compare the working quadratic and failing cubic matrices of the untilted strip with the chevron as a control. A replacement split or inverse should earn its place by completing a previously stalled geometry with the existing coefficient, residual, condition and mesh gates and a measured end-to-end advantage. Further sweeps of a fixed ordering angle, looser gates or the same global coarsening cap have lower priority.

## Where the evidence lives

Repository is `14cole/20261028_GRIM`. These are research branches. Their scripts, exact fixtures, run logs and field arrays are separate from the product PR.

| Check | Branch or revision | Directory in the repository |
|---|---|---|
| Original study | `claude/stoic-johnson-3i6k4f` at `f2727f0` | `audits/claude-2026-12-06/backend-investigations/` |
| Rescoring, solver and storage witnesses, integration review | `codex/ghost-backend-investigation-review-2026-12-06` | `audits/codex-2026-12-06/backend-investigation-review/` |
| Windows/Linux complete jobs and tests | `codex/ghost-cubic-routing-hosted-validation-2026-12-06` at `a509ad6` | `audits/codex-2026-12-06/cubic-routing-hosted/` |
| Independent geometries and error traces | `codex/ghost-p23-direction-checks-2026-12-06` | `audits/codex-2026-12-06/degree-direction/` |
| P2/P3 retained subblocks | `codex/ghost-inverse-subblocks-2026-12-06` at `340fc35` | `audits/codex-2026-12-06/inverse-subblocks/` |
| Regional assembly, fields, CPU scaling | `codex/ghost-regional-assembly-investigation-2026-12-06` at `fb4e6ad` | `audits/codex-2026-12-06/regional-assembly/` |

Reproduction of the archive and the two numerical witnesses is in the two companion Markdown files. The two-frequency failure injection uses the product candidate and imports its test double. From the candidate checkout root run `PYTHONPATH=tools/GHOST:tools/GHOST/tests python /path/to/two_frequency_witness.py`. The hosted research branches include scripts for the fresh physical solves. Only external elapsed times from equivalent complete jobs are compared; setup-only diagnostics and refused runs are identified separately.
