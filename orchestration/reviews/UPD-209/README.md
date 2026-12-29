# UPD-209, Assembly: seams along round bodies and from the tip of a nose, and a deleted points file

Commit d3fcb69f0dc2e7ca2e336019a61871abc98acacd, reviewed together with UPD-206 to 208 on `main` 7f17623d (tree ffe392d39e8d48776d1c1f72e0d6ccd4b03d82d2). [The findings](../../cross_review/results/third_round/assembly.md); this is 1 to 3 of 4.

| Check | before | with UPD-209 |
| --- | --- | --- |
| 1,052 random tubes with 24 to 180 flat sides, a seam on top and in most cases a block beside it, from 0.75° up ([script](../../cross_review/results/third_round/scripts/assembly_seam_blocked.py), seed 2) | about 8 of 100 looks wrong (seed 1) | 0 of 24,444: seen where nothing is in the way, hidden by the block where it is |
| The same, less than 0.7° up | about 27 of 100 | 37 of 5,887, all exactly level at tubes with 24 sides |
| Seam 1° off the top of the example rocket, from the other side ([script](../../cross_review/results/third_round/scripts/assembly_seam_on_tube.py)) | nothing from 1.25 to 3.5° | within 0.3 dB of the right value |
| Share of places around a tube at which the seam is lost ([script](../../cross_review/results/third_round/scripts/assembly_seam_places.py)) | up to 80% | 0% from 0.25° up |
| Seam from the tip of a cone, left and right, 36 sides and more, level and above ([script](../../cross_review/results/third_round/scripts/assembly_seam_from_tip.py)) | up to 35 dB apart | within 0.1 dB, and at the right value |
| Points file deleted while the vehicle is open ([script](../../cross_review/results/third_round/scripts/assembly_points_deleted.py)) | Save, Save as and changes failed | all work, the file is written again |
| Random saving, moving and building of vehicles ([script](../../cross_review/results/second_round/scripts/files_random_vehicles.py), seed 403) | | nothing wrong |
| Time of a build in the random check | 0.036 s | 0.039 s |

The page asks for the points file no more often than before, so a drive that is away doesn't hold it up longer.

**Known limit, as for 3-D parts:** exactly level looks at bodies with about 24 to 36 flat sides can still differ from left to right.

**Still to come:** fault 4, one frequency edge-on that depends on the others in the body's file.

**Result:** right. Complete tests: 117 of 117 files on Linux; [Windows run 52508500561](https://github.com/14cole/20261028_GRIM/actions/runs/52508500561): 103 of 103 test files, 14 of 14 probes, 4,339 random actions (seed 6704) without an error. Merged into `main` as `ae2699b6` on 2026-12-29.
