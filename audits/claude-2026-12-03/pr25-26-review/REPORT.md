# Review of PR 25 (71038f0) and PR 26 (6d6ad0d), base main 043e9c8

Plan and pass/fail criteria: `PLAN.md`, committed before I read the diffs' tests or Codex's raw result files.
Host: one Linux container, 4 logical CPUs, about 15 GiB RAM, desktop CPU budget 3. No Windows, no Slurm, no 32 GB host.
Single runs. Production unchanged by me.

## Verdicts

| Item | Verdict |
|---|---|
| PR 25, batch Dense forecast | **Accept.** Two things I could not check are listed below. |
| PR 26, fully nonlocal thin layers prefer in-memory Dense | **Accept.** One side effect to document. |
| My earlier proposal to lower the conductor cutoff to 6,000 | **Withdrawn.** Codex's counterexample reproduces here. |

## PR 25

Fixtures: conductor pentagon, 10,000 unknowns, 2 GHz; S-shaped magnetic thin layer, 12,002 unknowns, 9 GHz.
`predict_2d_resources_many` with submission planning (`probe_batch.py`, `results/batch_forecast.txt`):

| Fixture | Requested | Base: Dense entry | PR: Dense entry | Compressed entry, base → PR |
|---|---|---|---|---|
| pentagon | dense | 1.063 GiB, labelled `compressed_hmatrix_v2` | 5.449 GiB, `dense_phase_v1` (solver peak 3.592) | — |
| pentagon | automatic | 1.063 GiB | 5.449 GiB | 1.063 → 1.063 |
| thin layer | dense | 2.778 GiB, labelled `compressed_phase_v2` | 7.308 GiB, `dense_phase_v1` (solver peak 4.969) | — |
| thin layer | automatic | 2.778 GiB | 7.308 GiB | 2.778 → 2.778 |

- The defect is real on my fixtures: the base quotes a Dense job at the Compressed figure. The pentagon actually peaked at 4.98 GiB
  when I ran it Dense, so the base quote was under by a factor of 4.7.
- The PR figures equal 0.6 + 1.35 × the Dense phase estimate, as described. Compressed entries are unchanged.
- The desktop planner (`select_backend`) gives the same selection on base and PR for four fixtures (`results/choice.txt`).
- Tests: `test_batch_dense_forecast` (5) and five neighbouring modules pass on the PR tree (`results/tests.txt`).

Not checked by me:
- The worker-side change (a fixed-Dense worker honouring its booked RAM). I read the code path
  (`fixed_dense_reservations` → `dense_reservation_gib` → `execution_scope(memory_budget_gib=...)`) and it does what the report says,
  but I did not drive the local or Slurm batch driver.
- The full suite. `unittest discover` stalled in a GUI test in this container after 54 passes and I stopped it; I ran the non-GUI
  modules individually instead.

## PR 26

Held-out fixture: an open two-turn spiral film (`spiral.py`), 5,100 panels, 10,202 unknowns, 0.2 mm thick,
permittivity 3.0 − 0.2i, permeability 1.3 − 0.1i, 9 GHz, 180 angles, both polarizations, fixed P1 mesh.

| Run | Backend chosen | Wall | Peak process-tree RSS | Fields vs PR Automatic |
|---|---|---|---|---|
| Base, Automatic, 1 frequency | tiled Compressed | 366.3 s | 2.16 GiB | 1.5e-13 |
| PR, Automatic, 2 frequencies serial | Dense in RAM | 146.8 s (73.7 s for the first) | 3.66 GiB | reference |
| PR, explicit Dense, 1 frequency | Dense | 76.0 s | 3.63 GiB | bit-identical |
| PR, Automatic, 2 frequencies, pool | Dense, 2 workers | 176.3 s | 7.08 GiB (reserved 10.30 of 13.65) | 8.5e-16 |
| PR, Automatic, 2 frequencies, 9 GiB budget | Dense, sequential | 147.5 s | 3.64 GiB | bit-identical |

- Selection is as claimed and the solve is 5.0× faster than base Automatic on this film, for 1.5 GiB more RAM.
- Exclusions all match the base selection (`results/choice.txt`, `results/choice_exclusions.txt`): the same film with permeability 1;
  the 10,000-unknown conductor; budgets of 3.0–4.5 GiB; explicit disk storage. From 5 GiB up, and with explicit memory storage, the
  PR selects Dense.
- Pool: no lost workers, no retries, peak inside the reservation. At 9 GiB the pool is not funded and the sweep runs serially;
  I did not see the worker deferrals Codex reports for explicit Compressed, because Automatic no longer goes there.
- Tests: `test_nonlocal_layer_routing` (5) and the six neighbouring modules pass on the PR tree.

Side effect to document: films that used to pool on Compressed now pool on Dense, where the pool is slower than serial on a 3-CPU
grant (176 s against 147 s here, +20%). This is the limitation PR 24 already records; it is still far faster than base
(366 s for one frequency). It does make the Dense pool case more common.

Not checked by me: certified (refined-mesh) runs, Windows, the batch planner path of PR 26, and the injected-LU-loss fallback.

## Conductor cutoff

Codex's seven-tine comb (`comb_fixture.py`), 6,000 panels, 12 GHz, base main, desktop budget 3, order D / C / C / D:
Dense 26.1 and 25.0 s at 1.93 GiB; hierarchical Compressed 37.1 and 35.6 s at 0.97 GiB; fields within 5.9e-13.
Dense is about 30% faster, the opposite of the pentagon at the same size. A size-only limit of 6,000 would slow this body down.
I withdraw that proposal. Codex's condition for a replacement (a predictor available before assembly) is the right one;
electrical size per panel looks like the obvious candidate to try, but I have not tested it.

## Reproduce

```
cd audits/claude-2026-12-03/pr25-26-review
python spiral.py 5100 3.0 -0.2 1.3 -0.1 results/spiral.geo ; python spiral.py 5100 3.0 -0.2 1.0 0.0 results/spiral_nonmag.geo
python probe_batch.py <tree> ../../claude-2026-12-02/improvement-study/results/dense10000.geo 2.0 dense     # also thin6000 9, and automatic
FZ=automatic [BUDGET=5.0] [STORAGE=disk] python probe_choice.py <tree> 9 results/spiral.geo
P26=<export of 6d6ad0d> BASE=<export of 043e9c8> W=../../claude-2026-12-02/admission-review/sweep.py bash run.sh
BASE=<export of 043e9c8> bash run_comb.sh        # comb6000.geo from Codex's routing-response/comb_fixture.py
```
