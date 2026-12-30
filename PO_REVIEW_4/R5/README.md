# R5 · Joint visibility at a fixed frequency

**Splitting each edge only on wavelength rungs that reach the joint removed all 310 remaining changes above 0.000001 dB on 2,160 shadow comparisons, with zero gains or losses at 3 dB.**

[Second diff](split.patch) · [R1 alone](evidence/cutoff.csv) · [Both patches](evidence/combined.csv) · [By polarization](evidence/summary.csv) · [By elevation](evidence/cuts.csv) · [By depth](evidence/depth.csv)

Run `bash PO_REVIEW_4/R5/run.sh` at the review root with the [R1 dependencies](../R1/README.md). Codex built the two comparison runs and reference outside GRIM. The script checks revision `c7edff98ee165cc1e925faa015015b7656e497e1` and applies the two diffs to temporary copies only.

## Why the shadow changed

The [R1 correction](../R1/cutoff.patch) makes the early contact probes independent of the rest of the sweep. Yet [Joints.as_one](../../GRIM_Backend/po/calculation/joints.py#L221-L250) subdivides a piece into four if **any** wavelength reaches the contact. Partial shadow then samples four new locations even at a frequency whose contact test stayed false.

The [rim diagnostic](evidence/rim.csv) shows this directly for a 13 mm step. Neither interpolation rung at 3.4 GHz reaches the step. Inserting 1 GHz changed the 110 mm upper rim at 3.4 GHz from 24 pieces of 4.583 mm to 96 of 1.146 mm. The length stayed the same. The patch keeps an original piece on rungs that fall short, giving its four children zero weight there. On rungs that reach, the children replace the original. The combined batch now has 120 stored pieces of which the same 24 contribute at 3.4 GHz as in the standalone reference.

## Independent checks

Two touching bare-metal boxes span 370 × 110 mm and rise 60 and 73 mm. The clear control has 24 triangles. A suspended third box makes 36. One bounce, one worker, 3.4 GHz alone and with 1 GHz added, azimuth 0° through 355° by 5°, VV and HH. The original blocker and clear control use elevations 8°, 28° and 50°. The [three new blocker placements](replay.py) use 16°, 37° and 61° with different dimensions and reversed face diagonals. Their sizes and positions were held out from developing the patch.

Each signed change is batch minus standalone on the same implementation. The standalone reference levels matched between implementations to 0.00000001 dB. The independence requirement is 0 dB, with 0.000001 dB allowed for numerical noise. Depth is below the sampled standalone peak on that case, frequency, elevation and polarization. Physical accuracy remains unknown.

| Case | R1 VV above tolerance | R1 HH above tolerance | R1 max absolute change, dB | Both patches above tolerance |
|---|---:|---:|---:|---:|
| Clear | 0/216 | 0/216 | <0.000001 | 0/432 |
| Original blocker | 34/216 | 34/216 | 0.162 | 0/432 |
| hold0 | 28/216 | 28/216 | 0.127 | 0/432 |
| hold1 | 54/216 | 54/216 | 0.330 | 0/432 |
| hold2 | 39/216 | 39/216 | 0.718 | 0/432 |

On the three held-out blockers, 242 of 1,296 comparisons exceeded tolerance before this change and zero afterward. At 3.4 GHz, 55° azimuth, 16° elevation, hold2 VV went from −44.330 dBsm alone to −45.048 dBsm in the R1 batch, −0.718 dB at 43.467 dB below peak. The combined batch gave −44.330 dBsm. Neither version exceeded 3 dB in any depth band. Each column shows the elevation with the largest absolute change for that geometry.

![Level and signed change versus azimuth](evidence/cuts.png)

## Cost and change to standalone levels

Across [15 pairs of solves](evidence/timing.csv), one Linux process per implementation, CPU time rose from 25.79 to 27.40 seconds, elapsed time from 26.65 to 32.16 seconds and peak process RSS from 112.11 to 112.80 MiB. Each timing in the raw files belongs to a whole cut and is repeated on its rows. The totals count each cut once. Wall time on the shared host varies. Keeping both representations can add visibility rays.

Replaying [all 3,456 R1 comparisons](evidence/previous.csv) gave zero batch differences, with standalone levels within 0.000000000001 dB of R1. The [strict suite](evidence/strict/observations.json) retained the same eight passes and seven unrelated failures as R1.

A deliberately different [standalone check](mixed.py) sets the step to 8 mm, between the 6.250 and 8.839 mm interpolation reaches at 4 GHz. Only the longer rung should split. The original blocker changed 68/432 levels by more than the numerical tolerance when switching from R1 to both patches. The clear control changed 0/432. At 220° azimuth, 28° elevation, HH, the level was −39.772 dBsm with R1 and −39.640 dBsm with both, +0.132 dB at 30.978 dB below the R1 peak. Zero over 3 dB in [every depth band](evidence/mixed_depth.csv). This is a change of visibility sampling with no independent physical reference. [Standalone levels](evidence/mixed.csv) · [Azimuth cuts](evidence/mixed.png)

Use the second change for repeatability if the extra work is acceptable. It leaves the hard physical cutoff and contacts wholly between probes unresolved.
