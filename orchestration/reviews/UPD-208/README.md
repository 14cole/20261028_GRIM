# UPD-208, Plotting and ISAR: Mask Cut with two looks close together, PIO and PTM exports, names of held sectors

Commit 7d094dc5399d51fa3e50e2f553e81d54327a6d51, reviewed together with UPD-206, 207 and 209 on `main` 7f17623d (tree ffe392d39e8d48776d1c1f72e0d6ccd4b03d82d2). [The findings](../../cross_review/results/third_round/plotting.md).

| Check | before | with UPD-208 |
| --- | --- | --- |
| Mask Cut of two sweeps that meet at 20 and 20.001°, 201 frequencies ([script](../../cross_review/results/third_round/scripts/isar_close_looks.py)) | refused, "needs about 7.5 GiB" | 1.6 s, Include -0.57 dB |
| The same at 20.01°, 81 frequencies | several seconds | 0.9 s, -0.54 dB |
| Two joined sweeps in the window ([script](../../cross_review/results/third_round/scripts/isar_join_cut.py)) | | cut in 0.5 s, Include -0.39 dB against the exact field |
| PIO export of data whose exp(-jωt) stands only in `phase_reference` ([script](../../cross_review/results/third_round/scripts/plot_pio_sign.py)) | target at -0.30 m instead of +0.30 m | +0.30 m |
| Names of held sectors in files that store both ends of the circle ([script](../../cross_review/results/third_round/scripts/plot_held_names.py)) | wrong ends | "Az 350 to 10 deg", "Az 0 to 360 deg" |
| 14 random uneven and mixed sweeps ([script](../../cross_review/results/second_round/scripts/isar_steps_random.py), seed 7) | | the same, one value by 0.1 dB |

**Left as it is, as agreed:** a whole circle with 0.05° steps near 90° in Composite takes one to two minutes; the fine looks need the large grid.

**Seen by the session, still to be corrected:** a sweep through 0/360 or 180/-180 whose step changes by more than 2.5 times within three coarse looks of the seam gives two images or more. [Repeated](../../cross_review/results/third_round/scripts/isar_step_change_at_seam.py): 947 of 28,597 random sweeps. It is older than today (cc7573ce: 307 of 8,234).

**Result:** right. Complete tests: 117 of 117 files on Linux; [Windows run 52508500561](https://github.com/14cole/20261028_GRIM/actions/runs/52508500561): 103 of 103 test files, 14 of 14 probes, 4,339 random actions (seed 6704) without an error. Merged into `main` as `3bc9abb7` on 2026-12-29.
