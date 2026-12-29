# UPD-205, PPT: the four faults of the third review round

Commit 98ea01c0ad607f6f3916d050995e1bc3ad2a24f3, reviewed together with UPD-204 on `main` f52955c4 (tree 91f65b490b03ce35c72e9684eec08006350f65d2). [The findings](../../cross_review/results/third_round/ppt.md).

| Check | `main` | with UPD-205 |
| --- | --- | --- |
| Statistics of several files, some of which store a direction twice, 2,499 random sets ([ppt_seam.py](../../cross_review/results/third_round/scripts/ppt_seam.py), seed 3) | maximum, mean, median, percentile and warning wrong in some | none wrong |
| Sector edges with a closed first file, 1,008 sets | more than half wrong | none wrong |
| Cuts at the seam taken over from Plotting ([ppt_cut_at_seam.py](../../cross_review/results/third_round/scripts/ppt_cut_at_seam.py)) | refused, or fewer curves | 12 of 12 the same |
| Frequencies left out in Plotting ([ppt_frequencies_left_out.py](../../cross_review/results/third_round/scripts/ppt_frequencies_left_out.py)) | came back on the slide | refused, with the way out; complete selections go over |
| Frequency sweeps of files that share one frequency or none ([ppt_no_common_frequency.py](../../cross_review/results/third_round/scripts/ppt_no_common_frequency.py)) | refused | go over, the slide shows what Plotting shows |
| A report that another program saves during a confirmed replacement ([ppt_saved_meanwhile.py](../../cross_review/results/third_round/scripts/ppt_saved_meanwhile.py)) | overwritten | kept, with a message |
| Everything Plotting hands over, 80 s of random selections ([ppt_transfer.py](../../cross_review/results/second_round/scripts/ppt_transfer.py), seed 6) | | every slide the same as Plotting, or refused with a reason |
| Shared frequencies, 18,678 sets (seed 8); shared directions and statistics, 4,079 sets (seed 9) | | none lost, extra or wrong |
| The cases of the second round ([ppt_codex.py](../../cross_review/results/second_round/scripts/ppt_codex.py), 2 and 3) | | as before |

Two frequencies that would read the same now have more digits in the list and in the titles.

**Result:** right. [Windows run 52504249740](https://github.com/14cole/20261028_GRIM/actions/runs/52504249740): 103 of 103 test files, 14 of 14 probes, 3,947 random actions (seed 6701) without an error. Merged into `main` as `7f17623d` on 2026-12-29.
