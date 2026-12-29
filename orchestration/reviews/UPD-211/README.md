# UPD-211, Assembly: edge-on looks read the same whichever other frequencies are in the build

Commit 9e06fba86928befe19919e457f37cc2ebbabf4cb, on top of UPD-209. Reviewed together with UPD-206 to 210 on `main` 7f17623d (tree b91b629a84be987420153b6d22c269b588b7897c). [The finding](../../cross_review/results/third_round/assembly.md); this is 4 of 4.

Edge-on looks are traced from 1/16 wavelength above the skin. That was the wavelength of the highest frequency in the build; now each frequency has its own.

| Check | before | with UPD-211 |
| --- | --- | --- |
| A seam behind a wall of 0.3 in, 2 GHz, edge-on ([script](../../cross_review/results/third_round/scripts/assembly_two_frequencies.py)) | -35.9 dBsm alone, nothing beside 3 GHz | -35.9 dBsm both times |
| A 3-D part there | -45.9 dBsm alone, nothing beside 3 GHz | -45.9 dBsm both times |
| [Random decks and tubes with low walls](../../cross_review/results/third_round/scripts/assembly_frequencies_random.py), three frequencies in one build against each alone (seed 1), edge-on | 535 of 12,960 looks differ, by up to -16 dBsm | 0 of 12,780 |
| The same, looks from above | 48 of 20,736, by up to -35 dBsm | 38 of 20,448, all below -91 dBsm |
| [Seams beside blocks](../../cross_review/results/third_round/scripts/assembly_seam_blocked.py), seed 3, from 0.75° up | | 0 of 9,236 wrong |
| Time of a small build, three frequencies | 0.055 s | 0.056 s |

[Whole builds](../UPD-198/same_builds.py), `main` f52955c4 against UPD-209 and 211 together: the rocket of UPD-139 with its joint and latches is the same to the last bit. The example rocket changes at elevation 0 by at most 0.1 dB.

**Known limit:** on a curved body with coarse triangles, a lower frequency can still change a little at the edge of a shadow when a higher one joins.

**Result:** right. Complete tests: 117 of 117 files on Linux; [Windows run 52508500561](https://github.com/14cole/20261028_GRIM/actions/runs/52508500561): 103 of 103 test files, 14 of 14 probes, 4,339 random actions (seed 6704) without an error. Merged into `main` as `2291f6ef` on 2026-12-29.
