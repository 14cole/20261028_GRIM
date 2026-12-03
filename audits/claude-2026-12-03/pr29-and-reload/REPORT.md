# PR #29 review, and whether retained heap can refuse the second polarization's reload

Main 46ad4c9. PR #29 product commit 6d1b4e8. Plan and criteria (`PLAN.md`, eecc4bb) were committed before I opened the evidence
at d49f9f7, the PR's test files, or the reload study at b42b5c9.
Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows, no macOS. Single runs.

## Decisions

1. **PR #29: merge.** All seven criteria pass.
2. **Reload: yes, it happens in a real solve**, but only on a path that needs an opt-in setting at any size that matters.
   Prototype `release-before-reload.patch` (4 lines) fixes it. I recommend integrating it; it is a small, low-priority change.

## Part 1. PR #29

Trigger: declared fault injection (`injection.diff`, 4 lines at the top of the worker entry point in a scratch copy of 6d1b4e8).
A pool worker whose frequency is named in an environment variable raises `MemoryError`. Nothing the PR touches is modified.
Fixture: S-shaped thin magnetic film, 3,002 unknowns, explicit Compressed, 9.0 / 9.5 / 10.0 GHz, two workers, 3 GiB,
180 angles, both polarizations, through `run_fresh` with a recovery folder (`pr29_check.py`).

| Criterion | Result |
|---|---|
| 1. Only the refused frequency is redone by the parent | 9.0 and 10.0 saved by workers at 42–43 s; 9.5 published by the parent at 84 s |
| 2. Fields equal a clean run | 1.1e-15 TE, 2.2e-15 TM (live and reopened) |
| 3. Execution record | `units_deferred_for_memory: 1`; one entry: 9.5, `MemoryError`, exact message |
| 4. Same frequency and message, once each | live Solve report text: once. Reopened completed run: once. Combined `.grim` metadata and its report text: once. Reopened again after export (state `exported`): once |
| 5. Clean run | count 0, no line in any of the three places |
| 6. Folder written by main 46ad4c9 | opens on 6d1b4e8, fields bit-identical, no line, exports normally |
| 7. Tests | 76 tests in 16 non-GUI modules pass, including the PR's 2 new and 2 added tests |

Also checked: two refusals in one sweep (10.0 and 9.0 named in that order) give two entries in request order (9.0, 10.0),
consistent in all three places; fields within 2.8e-15 of the clean run.

Remarks, none blocking:
- A clean completed run reopened from disk has no `frequency_execution` at all, while the live result has one. That was already
  so on main; the PR stores the record only when there is a deferral.
- If the parent's retry also fails, the run is not `completed`, so the worker's original message is not stored in the manifest.
- I did not drive the Qt dialog; I called the function it displays. No Windows run by me (Codex reports both platforms).

Agreement with Codex's evidence (d49f9f7): same behaviour on a different fixture, backend and injection point. No disagreement.

## Part 2. Spool reload after the first polarization (main 46ad4c9)

### Where the reload exists

The second polarization is written to disk and reloaded only on the tile-pair path (`build_pair`). On default settings that
path is not reached at a material size: thin layers never pair (the ring and spiral of issue #27 built their polarizations
separately), and bodies of 1,024 unknowns or more use the hierarchical pair, which stays in RAM. It is reached above 1,024
unknowns when the hierarchical operator is excluded: the documented opt-in `compressed_far_method: verified_cur`, or a
run-time hierarchical rejection (not exercised here). My runs use `verified_cur`. Everything else is the efficient default,
explicit Compressed, automatic storage, and the user's RAM budget.

### Fixture

Homogeneous lossy magneto-dielectric pentagon (eps 4 - 0.2i, mu 1.5 - 0.1i; `diel.py`), fixed P1 mesh, 3 GHz, 180 monostatic
angles, both polarizations, one frequency, 4 CPUs, through `run_fresh` (`reload.py`). Its tiles barely compress
(558 MB stored against 576 MB dense at 5,998 unknowns).

### Deciding result

| | 2,999 panels, 5,998 unknowns, budget 1.125 GiB | 6,000 panels, 12,000 unknowns, budget 4.0 GiB |
|---|---|---|
| Stock main | **refused at reload** after 68 s | **refused at reload** after 257 s |
| Refusal text | `Compressed spool reload requires 0.535 GiB additional allocation; 0.496 GiB is admitted by stable_reservation` | `... requires 2.137 GiB additional allocation; 1.609 GiB is admitted by stable_reservation` |
| Spool to reload | 557,537,968 bytes | 2,277,378,000 bytes |
| At the reload: RSS / heap in use / heap free | 748 MB / 25 MB / 620 MB | 2,640 MB / 29 MB (funded run) / 2,492 MB |
| First operator alive? | no: after a garbage collection the only tile operator is the unloaded spooled partner | no, same |
| One `malloc_trim(0)` before the admission (probe) | RSS 756 MB -> 147 MB in 32 ms; **published**, 84 s | (not run as a probe) |
| `release-before-reload.patch` | **published**, 85 s, peak RSS 0.88 GiB | **published**, 321 s, peak RSS 2.75 GiB |
| Fields vs funded Compressed (9 GiB) | bit-identical | bit-identical |
| Fields vs same-mesh Dense, worst of TE / TM | 6.7e-15 | 1.6e-13 |
| Quality gate | passed | passed |

The refusal ends the solve: nothing is published and the first polarization's finished work is lost. Peak RSS of the patched
runs stays inside the budget (0.88 of 1.125 GiB; 2.75 of 4.0 GiB). The patch calls the existing `release_free_heap()` once in
`SpooledOperator.load` before the unchanged `admit_reload`; the storage cap, ledger and quality checks are untouched.

### How wide the affected range is (2,999 panels)

| Budget (GiB) | Stock | Patch |
|---|---|---|
| 9, 2.25, 1.5, 1.375, 1.25, 1.1875 | published (84–90 s) | |
| 1.125 | refused at reload | published |
| 1.0625 | refused at reload | published (fields 1.4e-14 from the funded run) |
| 1.0 | refused earlier: "Compressed inverse exceeded its retained-storage cap" | same refusal |

So at this size the false refusal covers budgets from just above 1.0 to just under 1.19 GiB. At 12,000 unknowns the same
arithmetic puts it between the inverse-cap limit and about 4.5 GiB; I ran one budget (4.0). Stock publishes whenever the budget
exceeds roughly two operators plus workspace.

### Against the plan

All "yes" conditions hold: refusal at the reload admission in an ordinary end-to-end solve; no live first operator; publishes
under the identical budget after one release; checks in force; within 1e-9 of Dense and 1e-12 of funded Compressed.

### Agreement with Codex's study (b42b5c9)

Their synthetic-tile experiment shows the same gate refusing falsely and asks for a real-geometry follow-up; this is it. Same
mechanism, same remedy. Their natural 112-unknown control completing is consistent: the window needs an operator that is large
against the budget.

### Limits

- Needs `verified_cur` (or a hierarchical rejection) to reach the tile pair above 1,024 unknowns. I found no default-settings
  case, and Dense is 4–5 times faster than this path on these fixtures (16 s against 84 s; 70 s against 309 s).
- One geometry, two sizes, one budget at the larger size. No multi-region (`_regional`) pair, no polynomial spool
  (`RetainedOperatorSpool.restore`), no frequency pool, no Windows (Codex found Windows unaffected for the issue-27 case).
- 72 non-GUI tests pass on main + patch; no new test written. The patch is a file, not a branch (I can push only to mine).

## Reproduce

```
cd audits/claude-2026-12-03/pr29-and-reload
# Part 1: <P> = export of 6d1b4e8 with injection.diff applied to execution/frequency_sweep.py; <M> = export of 46ad4c9
REVIEW_REFUSE_GHZ=9.5 python pr29_check.py --root <P> --geo results/thin1500.geo --out results/chk_refuse95
python pr29_check.py --root <P> --geo results/thin1500.geo --out results/chk_clean
REVIEW_REFUSE_GHZ=10.0,9.0 python pr29_check.py --root <P> --geo results/thin1500.geo --out results/chk_refuse_two
python pr29_check.py --root <export of 6d1b4e8> --open <recovery folder written by main> --out results/chk_old_folder
# Part 2: <R> = <M> + release-before-reload.patch
python diel.py 3000 results/diel3000.geo ; python diel.py 6000 results/diel6000.geo
python reload.py --root <M> --geo results/diel3000.geo --freq 3.0 --budget 1.125 --out results/d3000_c_b1.125          # refused
python reload.py --trim --root <M> --geo results/diel3000.geo --freq 3.0 --budget 1.125 --out results/d3000_c_b1.125_trim
python reload.py --root <R> --geo results/diel3000.geo --freq 3.0 --budget 1.125 --out results/d3000_patch_b1.125
python reload.py --root <M> --geo results/diel6000.geo --freq 3.0 --budget 4.0 --out results/d6000_c_b4.0              # refused
python reload.py --root <R> --geo results/diel6000.geo --freq 3.0 --budget 4.0 --out results/d6000_patch_b4.0
python reload.py --root <M> --geo results/diel3000.geo --freq 3.0 --budget 9 --factorization dense --far full --out results/d3000_dense
```
Scores: `results/reload_score.txt`; PR 29 records: `results/chk_*.json` and `*.report.txt`.
