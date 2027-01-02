# Is the coupled solver worth having? A trial with a fixed end

For a Codex session, best the one that did the PO Solver reviews, because this solver is its own work. From the orchestrator session, 2027-01-02.

## Outcome: ended at step 1 on 2027-01-02

[Codex's report](https://github.com/14cole/20261028_GRIM/blob/e5c9971c093f8d384a584973c4767ac27fe01b20/COUPLED_TRIAL/HANDOFF.md): by its count the solver as it is written needs 55 GB at 10 GHz on the simplest of the five bodies and 238 to 2,582 GB on the others, and on those it would take two to eight times as long as Codex's full-wave solver. So the trial ended before a look was solved, as the rule below says. What stays unknown is its accuracy with unlike fins, two sets of them, and coatings.

**What I checked.** The table follows from Codex's counts (`trial.py --check`). Its share of the fins and the skin around them comes out alike on other triangles, those of GRIM's own **Full wave**. With these I counted what such a solver would need at 10 GHz if it were written anew: single precision, one part between mirror planes at a time, the tables of the joint made piece by piece ([`count.py`](results/coupled_trial/count.py)).

| Body | Mirror planes | Fins and the skin around them, share of the unknowns (Codex's count) | Work, against a direct solution of the whole skin | Memory for one part: whole skin | With rings |
|---|---|---|---|---|---|
| `cad_codex` | 2 | 13% (14%) | 17 times less | 10.1 GB | 0.2 GB |
| `cad_canards` | 2 | 44% (50%) | 2.3 times less | 10.2 GB | 1.9 GB |
| `cad_cruise` | 2 | 43% (45%) | 2.5 times less | 20.9 GB | 3.9 GB |
| `cad_cruciform` | 2 | 61% (64%) | 1.4 times less | 22.5 GB | 8.3 GB |
| Seven fins | 1 | 40% (45%) | 2.6 times less | 36.3 GB | 5.9 GB |

- **The stop is right.** With two sets of fins the rings have little left to save, and joining them to the triangles costs most of it again. Three times as fast is out of reach on four of the five bodies, however it is written. The count leaves out the filling of the tables, which the hybrid needs in addition.
- **The reason that Codex gives first, the size of the joint's tables, is a matter of how the program is written:** it keeps twelve orders of them at once in double precision, 9 to 106 GB. One order at a time in single precision would take 0.4 to 4.4 GB.
- **What is left of the idea is memory,** about a third to a sixth of that for the whole skin on the four larger bodies. That would matter if accurate runs of a full-wave solver turned out to take too much memory or time at 10 GHz. The [review of the two full-wave solvers](full_wave_solvers.md) tells. Until then nobody works on the hybrid.

The brief, as it was given:

**The question.** The round skin is solved in rings, as GHOST does it, the fins and the skin around them with triangles, and currents flow across the joint. Does that give full-wave accuracy for whole vehicles up to 10 GHz, bare and coated, and is it clearly faster than a full-wave solver of the whole skin? A no is a good result, too: then the idea ends there.

**10 GHz on one desktop PC is what counts.** Up to about 5 GHz GRIM has a full-wave solver for that already, and at 10 GHz it is out of memory.

## Where it stands

- [PO_REVIEW_18/R4](https://github.com/14cole/20261028_GRIM/tree/codex/po-review-19-539abd95/PO_REVIEW_18/R4) and [PO_REVIEW_19](https://github.com/14cole/20261028_GRIM/tree/codex/po-review-19-539abd95/PO_REVIEW_19), with the field held at zero at 192 points inside the body: at 10 GHz every one of 864 looks is within 3 dB, on two drawings of a rocket of 96 x 8 in. About 1,100 CPU seconds and up to 5.4 GiB. Bare metal, and it uses that the four fins are alike.
- A second version by another session, without that remedy: 99.6% of 8,921 looks within 3 dB on the first four bodies below, at 1.5 to 5 GHz in bare metal. With all of its matrices in memory it would reach 5 to 9 GHz in 24 GB (an estimate).
- Not tried by anyone: unlike fins, large wings above 5 GHz, coatings.

## Where to work

Repository `14cole/20261028_GRIM`, a new branch `codex/coupled-solver-trial` from `codex/po-review-19-539abd95`, in a new folder `COUPLED_TRIAL/`. Nothing goes into GRIM. No pull request, and no change to `main` or other branches.

## Bodies, looks, controls

- **Bodies:** the four drawings in [`accuracy_goal/drawings`](https://github.com/14cole/20261028_GRIM/tree/claude/pensive-thompson-qgtjro/orchestration/reviews/accuracy_goal/drawings), `cad_codex`, `cad_canards`, `cad_cruise` and `cad_cruciform` (triangles in meters, nose toward +z), and the body with seven fins from "One mirror plane" in the [handoff of the full-wave solver](https://github.com/14cole/20261028_GRIM/blob/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE/HANDOFF.md).
- **Looks:** the 724 directions of that handoff (elevations 0, 10, 20 and 30 degrees, 0 to 180 degrees from the nose in steps of 1), VV and HH.
- **Controls that exist:** at 3 GHz in bare metal [`accuracy_goal/references`](https://github.com/14cole/20261028_GRIM/tree/claude/pensive-thompson-qgtjro/orchestration/reviews/accuracy_goal/references)`/*_3.npz` for the four; in [`codex_full_wave/one_mirror`](https://github.com/14cole/20261028_GRIM/tree/claude/pensive-thompson-qgtjro/orchestration/reviews/codex_full_wave/one_mirror) for the seven fins `pec_3.npz`, `pec_6.npz` (bare) and `all_3.npz` (coated all over, 1.4 + 65j ohm).
- **The others:** Codex's full-wave solver (`codex/full-wave-solver`, `tools/FULL_WAVE`) in two mesh sizes, both with finer triangles along the sharp edges. Its large runs in the handoff miss looks because they lack them ([page](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/codex_full_wave/README.md)). Where the two sizes differ by more than 1 dB, leave the look out and say how many.

## Four steps, each can end the trial

1. **Count first.** For every body at 3, 6 and 10 GHz: unknowns, memory and expected time of the coupled solver and of the full-wave solver. Compressed matrices for the triangles, as in the full-wave solver, are fine, and so are mirror planes, if both solvers use them. If the coupled solver can't stay within 24 GB at 10 GHz on at least three of the five bodies, or can't be three times as fast there, stop and report.
2. **3 GHz, bare metal,** all five bodies.
3. **6 and 10 GHz, bare metal,** all five. Where 10 GHz doesn't fit in 24 GB, take the highest frequency that does, and say which.
4. **Coated** with 1.4 + 65j ohm: the seven fins all over at 3 and 6 GHz, and `cad_cruise` at 6 GHz with a coated body and bare wings and fins. Then the seven fins all over at 10 GHz, for time and memory alone.

**Passed** is a step when

- of the looks at -40 dBsm or more at least 99% are within 3 dB of the control, and weaker ones stay below -40 dBsm;
- no run takes more than 24 GB of memory;
- it is at least three times as fast as the full-wave solver at the same accuracy. Both run alone on the same four cores, and the time is that of the whole run, meshing included.

If a step isn't passed, stop there. One set of settings for everything: none chosen by body, frequency or look.

## The end

`COUPLED_TRIAL/HANDOFF.md` with

- one table, a line for each body, frequency and skin: looks, misses, largest miss, and for both solvers unknowns, minutes, GB of memory and GB of disk;
- level and difference over azimuth at elevation 0, one picture for each body at its highest frequency;
- what it can't do, and one command that repeats a run.

Then one short comment with the link on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81). No further rounds and no new features. Whether anything of it goes into GRIM is the owner's decision.
