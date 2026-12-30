# R1 cross-check on the newer outline submission

**On [4392375c](https://github.com/14cole/20261028_GRIM/tree/4392375c0745c3a454fab92bd2f0dd13fdcf45be), the [cutoff trial](../R1/cutoff.patch) fixes the one failing joint test and leaves all 14 other test outcomes unchanged.**

The new submission passes the previous failing outline test on its own. It still reproduces the frequency-list dependence. Run `bash PO_REVIEW_4/R1_new/repeat.sh` from the review checkout with the [Round 3 acceptance prerequisites](../../PO_REVIEW_3/R2). This exports the exact submission to scratch space, runs the tests in separate Python processes before and after applying the candidate there, then checks the status difference. The two application files touched by the diff are identical in the two submissions. The six unrelated failures are edge detection, mixed metal, Plotting transfer, diagonals, mirror and turn.

The reference is the same PO computation at 3.4 GHz alone. Adding 1 GHz should have exactly zero effect. The acceptance tolerance is 0.000001 dB. This is an external Codex repeatability test of two PEC boxes with an 8.835 mm step, 24 triangles, elevation 40°, VV and HH, 12 azimuths each. Absolute RCS uncertainty is unknown. On this cut 3 of 24 changes exceeded 3 dB, two VV at 20–30 dB down and one HH at 40–50 dB down. The candidate gave zero changes. The 8.830 mm control passed throughout. See [R1](../R1) for costs, the wider grid and the limitations of the search.

| Look | Alone, dBsm | Stock batch, dBsm | Batch minus alone, dB | Patched batch, dBsm | Depth below same-pol peak, dB |
|---|---:|---:|---:|---:|---:|
| 16° VV | −39.2897 | −44.7812 | −5.4915 | −39.2897 | 27.817 |
| 144° HH | −55.1747 | −60.7598 | −5.5851 | −55.1747 | 42.452 |

[Stock levels](stock/levels.csv) · [Stock depth](stock/depth.csv) · [Trial levels](patched/levels.csv) · [Trial depth](patched/depth.csv)

![Stock cuts](stock/frequency.png)
![Trial cuts](patched/frequency.png)
