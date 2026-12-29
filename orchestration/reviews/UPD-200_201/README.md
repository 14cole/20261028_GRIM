# UPD-200 (FREDDY) and UPD-201 (GHOST)

They correct faults that the Codex reviews of FREDDY (part 2) and GHOST found.

**State: approved.**

## UPD-200, FREDDY: best recipe with two ingredients whatever the seed, and other faults

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8179172631), `0ca1506d`.

- **Best recipe.** The review's epoxy with long carbon fibers: 24 of 24 seeds find −14.42 dB at 0.0317%. In `main` 17 of 24 did, and the worst stopped at −2.76 dB. 103 random formulations with narrow limits and two to four ingredients: none misses my own best by more than 0.5 dB. With three or more ingredients the search is still random, so a second seed is worth a try, as the README says.
- **Phase branch of S-parameters.** About 51,000 random samples in `main` and in the new version, with noise 0, 0.002 and 0.01. With noise more of them are right in every group, except below cutoff, where nothing changes: dielectric at 0.01 all of 4,861 (before 75 wrong with a warning), dispersive at 0.01 wrong in 7% (before 13%), magnetic and lossy at 0.002 wrong in 3% (before 7%). Without a warning 17 of 4,586 magnetic, lossy samples are wrong at a noise of 0.002 (before 5 of 4,620). A second thickness settles those, as the README advises.
- **Question before attaching.** Asked in the right cases: file changed, layers changed, both, exported again without Compute. Not asked when nothing changed.
- Read: "cannot tell" in the causality check, the seeds of Verify candidates, material files read afresh before the handoff, a run that ends after another project was loaded, and the layer with flakes or fibers in its plane, which refuses the angles without data.

Scripts: [freddy_fibers.py](../../cross_review/results/second_round/scripts/freddy_fibers.py), [freddy_mix_random.py](../../cross_review/results/second_round/scripts/freddy_mix_random.py), [freddy_sparameters.py](../../cross_review/results/second_round/scripts/freddy_sparameters.py), [freddy_question.py](../../cross_review/results/second_round/scripts/freddy_question.py).

## UPD-201, GHOST: three small faults

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8179222146), `bc4064fe`.

- **CEM Tools, Rename with copies.** 13,521 random folders, names and keywords, with and without overwrite, in place and into other folders: every copy holds what its source held, a refusal leaves all files as they were, and no temporary file stays. `main` was wrong in 93 of 12,982.
- **Export Last Result.** Stale once the solved file holds another drawing, whether GRIM or another program wrote it, and once the drawing is edited after coming back to it. Good while another file is open and after coming back to the unchanged file. As before, opening the file that is already open marks the result as stale although nothing changed. That is on the careful side.
- **Bistatic results** name the number of segments.

Scripts: [ghost_rename.py](../../cross_review/results/second_round/scripts/ghost_rename.py), [ghost_stale.py](../../cross_review/results/second_round/scripts/ghost_stale.py), [ghost_codex.py](../../cross_review/results/second_round/scripts/ghost_codex.py).
