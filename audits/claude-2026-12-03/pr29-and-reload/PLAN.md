# PR #29 review and the spool-reload question: plan, written before opening Codex's evidence

Read so far: the request, the product diff 46ad4c9..6d1b4e8 (product files and the documentation hunk), and production code on
main 46ad4c9 (`compressed/runtime.py`, `polarization_cache.py`, `execution/memory_budget.py`, `twod/assembly/session.py`).
Not opened: evidence commit d49f9f7, the PR's test files, and the reload study at b42b5c9.

Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows. Single runs unless stated.

## Part 1. PR #29

Trigger. Main already contains the heap release, so the issue-27 ring no longer refuses, and I know no natural case where one
worker refuses while its sibling succeeds. I will use a declared fault injection: a scratch copy of 6d1b4e8 with one added
statement at the top of the worker entry point (`frequency_sweep._compute`) that raises `MemoryError` with a fixed message when
an environment variable names that worker's frequency and the process is a pool worker. Nothing the PR touches is modified.

Fixture: S-shaped thin magnetic film, 1,500 panels (3,002 unknowns), explicit Compressed, 9.0, 9.5 and 10.0 GHz, two workers
requested, 3 GiB, 180 angles, both polarizations, through `run_fresh` with a run-owned recovery folder. Refused: 9.5 GHz.

Pass criteria (all required for "merge"):
1. Only 9.5 GHz is recomputed by the parent: the recovery callback receives a parent result for 9.5 only; 9.0 and 10.0 are
   saved by workers; three frequencies computed in total plus the one refused attempt.
2. Fields of the injected run equal a clean run of the same tree (bit-identical or below 1e-12) for both polarizations.
3. `metadata.frequency_execution` has `units_deferred_for_memory == 1` and one `memory_deferrals` entry with 9.5, `MemoryError`
   and the exact injected message.
4. The same frequency and message appear exactly once in each of: `solver_report_text` of the live result; `solver_report_text`
   of `RecoveryRun.open(folder).result()`; the metadata of the combined `.grim` written by `export_run`, and the report text
   of that metadata.
5. Clean run: no deferral line in the three places, `units_deferred_for_memory == 0`.
6. A recovery folder written by main 46ad4c9 (no `frequency_execution` in its manifest) opens on 6d1b4e8 without an exception
   and without a deferral line.
7. The PR's own tests and the non-GUI modules pass.
Also looked at: two refusals in one sweep (order of entries), and a scratch-capacity deferral not being counted as memory, if
they can be driven by the same injection.
Not possible here: the Qt Solve dialog itself; I call the function it displays (`ui/solver.py` -> `solver_report_text`).

## Part 2. Can retained heap pages refuse the second polarization's reload? (main 46ad4c9)

What the code says. The second polarization is written to disk and reloaded only on the tile path (`build_pair` with a
`SpooledOperator`). The reload is admitted by `MemoryBudget.require_reload`: new bytes must fit in
reservation - max(owned numeric + planned overhead, RSS - baseline RSS). RSS includes freed heap, so the mechanism exists on
paper. Reaching it at a material size needs the tile path with a session partner: thin layers never pair (type-1 segments), and
bodies of 1,024 unknowns or more use the hierarchical pair, which stays in RAM. The tile pair is used above that size only when
the hierarchical operator is excluded: the documented opt-in `compressed_far_method: verified_cur`, or a run-time rejection.

Hypothesis: yes, at a budget between "one operator plus workspace" and "two operators plus workspace", stock refuses the
reload because the first polarization's freed operator and inverse are still resident.

Fixture (mine): homogeneous lossy magneto-dielectric pentagon (eps 4 - 0.2i, mu 1.5 - 0.1i, `diel.py`), fixed P1 mesh,
3 GHz, 180 monostatic angles, both polarizations, one frequency, sequential, explicit Compressed with
`compressed_far_method: verified_cur`, otherwise the efficient defaults (automatic storage). Sizes: 3,000 panels first, then
6,000 if the first is uninformative. If this fixture never reaches `SpooledOperator.load`, I will say so and try the
multi-region path (a coated body) once.

Procedure.
1. Funded references on the same mesh: explicit Dense, and the same Compressed configuration at 9 GiB.
2. Instrument (run-time wrapping only) `SpooledOperator.load` and `admit_reload`: RSS, glibc free heap (mallinfo2), live tile
   operators after garbage collection, the ledger's limits, the refusal text.
3. Budget scan downward from 9 GiB by halving, then bisect between the last budget that publishes and the first that does not,
   to 32 MiB resolution or 12 runs. Classify every refusal by where it is raised (planner/admission before assembly, assembly
   cap, factorization, reload).
4. At any budget whose refusal is at the reload: rerun with `malloc_trim(0)` immediately before the reload admission.

"Yes" requires all of: stock refuses at the reload admission in an ordinary end-to-end solve; no live first operator at that
moment; the trim run publishes under the identical budget; every ledger, cap and quality check left in force; both
polarizations within 1e-9 of Dense and 1e-12 of the funded Compressed run over 180 angles.
"No, at the sizes tested" if every budget either publishes or refuses somewhere else; then I report sizes, budgets, the RSS
and free-heap readings at reload, and how much margin the reload had.
A reload refusal that GHOST already recovers from by itself (rebuilding the partner) counts as "cost, not failure": I report the
wall-time cost and whether the trim removes it.

Any prototype stays a patch file under this folder on my branch; production is not changed.
