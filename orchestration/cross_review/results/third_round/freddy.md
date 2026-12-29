# Third round, FREDDY

Nothing serious. Three findings with wrong numbers or an error, all repeated, and some small ones.

## 1. S-parameters: some lossy or resonant samples get a wrong phase branch

The branch is chosen by the group delay alone, which says little in a very lossy sample or near a resonance. What the wrong branch then gives is often recognizable: it isn't passive, or the right one has μ = 1 at every frequency.

| Noise-free samples, own slab formula | wrong now | this morning | with the trial |
| --- | --- | --- | --- |
| Debye dielectrics with μ = 1, up to 28 mm thick, 970 samples | 80, 8 of them without a note | the same kind | 0 |
| Magnetic samples with one resonance, 873 samples | 100, all with a note | 93 | 13 |

**Example, without a note:** ε = 2 + 4/(1 + jf/10), 28 mm, free space, 12.4 to 18 GHz. At 15.2 GHz ε is 3.21 - 1.84j. FREDDY gives ε 1.90 - 1.49j and μ 0.65 - 0.09j.

**Example, right this morning:** ε 12 - 0.024j with a magnetic resonance at 10 GHz, 8 mm in WR-90: branch 0 instead of 1. (This one also stays wrong with the trial; both branches are passive.)

**Tried** in [freddy_branch_trial.diff](scripts/freddy_branch_trial.diff): among the branches that `_choose_branch` looks at, first those with μ = 1 at every frequency within the error of the S-parameters, then the passive ones, and the group delay decides among equals. With random samples in coax and waveguide, thin and thick, with noise of 0, 0.002 and 0.01 ([freddy_sparameters.py](../second_round/scripts/freddy_sparameters.py)), the trial is as good as now in every group. FREDDY's own tests weren't run with it.

Scripts: [freddy_branch_debye.py](scripts/freddy_branch_debye.py), [freddy_branch_resonant.py](scripts/freddy_branch_resonant.py), [freddy_branch_examples.py](scripts/freddy_branch_examples.py).

## 2. Added rows: the largest error is too small when a sheet makes the resonance (this morning too)

A 5 ohm/sq sheet over 56 mm of foam on metal, 2 to 18 GHz with a step of 4: between the rows the reflection is off by 0.024, FREDDY says 0.0071 and adds no row. Script: [freddy_rows_examples.py](scripts/freddy_rows_examples.py).

**Cause:** `stack_test_points` (`impedance_rows.py`) doesn't count what a sheet reflects. A stack of four pairs with a loss tangent of 0.00001 is missed for the same kind of reason; such materials don't exist, so that needs no work.

## 3. IBC Batch: a stop of 1e30 or a step of 1e-40 raises an error that nothing catches (new today)

`decimal.InvalidOperation` in the line that says "Setup changed" (`_setup_changed`, `_run_setup`, `plan_ibc_thickness_batch`).

## Small

- `travelled` in `impedance_rows.py` is not US spelling (traveled).
- Without the refinement, a two-ingredient search lists nearly the same recipe several times when the best one lies at an end of the range.
- One of 20,000 random mixtures is refused by Bruggeman now and wasn't this morning; no wrong value.
- **IBC Batch** takes 5.4 s instead of 1.3 s for 191 files with a measured table of 10,001 rows.

## Checked and right

4,500 random stacks against a solver with 60 digits (31 were silently wrong this morning); added rows on 820 ordinary stacks and in 400 files read with GHOST's reader; 15,000 S-parameter samples that are thin, noisy, coarse or near cutoff; two-ingredient searches with 1,000 and 3,000 samples; Inverse Design and its verification; the notices, saving and opening projects during running tasks, stop and resume.
