# Does one goal of 3 dB make sense for every look?

2026-12-31, on the owner's question whether 3 dB at +10 dBsm and 3 dB at -80 dBsm should count alike.

**No.** At +10 dBsm an error of 3 dB is 5 to 10 m², at -80 dBsm about 0.01 mm². What a solver gets wrong is a field of its own, added to the right one, and it moves a look by

| What is wrong lies below the look by | 0 dB | 6 dB | 10 dB | 20 dB | 30 dB |
|---|---|---|---|---|---|
| Error at most | +6 dB, no limit down | +3.5 / -6.0 dB | +2.4 / -3.3 dB | +0.8 / -0.9 dB | +0.3 / -0.3 dB |

so 3 dB can be kept down to about 10 dB above the strength of what is wrong, and no further.

## Where GRIM misses, by the level of the look

Measured on `main` of 2026-12-31 (`b443c78af`), and **Full wave** again with its finer edges and smaller share, which are in `main` since 2027-01-01 ([UPD-278](../UPD-278/README.md), [UPD-279](../UPD-279/README.md)). All shares are of looks within 3 dB.

| Level of the reference | Looks | **Full wave** now | **Full wave** before | PO | PO with "Solve the round body with GHOST" |
|---|---|---|---|---|---|
| above 0 dBsm | 675 (6%) | 100% | 100% | 86% | 89% |
| -10 to 0 | 3,384 (29%) | 100% | 99.9% | 55% | 58% |
| -20 to -10 | 5,477 (47%) | 100% | 98.8% | 45% | 48% |
| -30 to -20 | 1,752 (15%) | 99.6% | 87.7% | 35% | 33% |
| -40 to -30 | 251 (2%) | 89.6% | 70.5% | 12% | 9% |
| below -40 | 45 (0.4%) | 20 of 45 | 15 of 45 | none | none |
| all | 11,584 | 99.5% | 96.6% | 47.6% | 49.9% |

Bare metal, four finned vehicles 84 to 100 in long, each at 1.5 and 3 GHz, 181 azimuths at elevations 0, 10, 20 and 30, VV and HH. The references are much finer full-wave solutions, kept in [`references`](references). The [second page](full_wave.md#how-far-the-references-can-be-trusted) says how they were made and how far they can be trusted.

**Corrected on 2026-12-31:** in its first version this table rested on five of these eight runs. Its only reference at 3 GHz had triangles no finer than those of **Full wave** itself, so it read 98.1% for all looks and 98.4% for those above -40 dBsm, where 96.6 and 96.9% are right.

The same with coatings, before the two updates: fourteen runs of these vehicles at 1 GHz, against Codex's coated triangle solver, which isn't part of GRIM:

| Level of the reference | Looks | **Full wave** within 3 dB | PO within 3 dB |
|---|---|---|---|
| above 0 dBsm | 1,147 (6%) | 100% | 64% |
| -10 to 0 | 8,356 (41%) | 100% | 28% |
| -20 to -10 | 7,795 (38%) | 100% | 40% |
| -30 to -20 | 2,449 (12%) | 98.8% | 43% |
| below -30 | 525 (3%) | 89.1% | 36% |

- **Full wave gets about the same amount wrong at every level:** now as strong as a return of -45 dBsm in the middle, -50 to -41 dBsm for half of the looks, before as strong as -35 dBsm. So it misses in weak looks only. Above -40 dBsm 99.9% are within 3 dB at 1.5 GHz and 99.5% at 3 GHz, 99.7% together; before it was 98.3, 95.5 and 96.9%. The 33 looks that still miss are weaker than -22 dBsm, and the largest miss is 12.6 dB, at a look of -38.8 dBsm. Every average over 10 degrees is within 3 dB, and so is the strongest look of every such sector. With coatings 86 of 20,272 looks are off by 3 dB or more, all weaker than -20 dBsm.
- **PO misses at strong levels, too:** what it gets wrong is as strong as -17 dBsm in the middle, -22 to -13 dBsm for half of the looks. Of its 6,068 bare looks off by 3 dB or more, 77% are at -20 dBsm or stronger. Leaving out the looks below -40 dBsm moves its share from 47.6 to 47.8%. Its average over 30 degrees of azimuth is within 3 dB in 73% of the sectors and within 5 dB in 86%; the strongest look of such a sector in 72 and 83%. With "Solve the round body with GHOST" the averages are within 3 dB in 76% and within 5 dB in 90%.

![Level and difference over azimuth](azimuth_3GHz.png)

The rocket with four tail fins at 3 GHz and elevation 10, the run with the most weak looks, with **Full wave** before the two updates. The [review of UPD-279](../UPD-279/README.md) has a picture of before and now.

## The goal

Decided by the owner on 2026-12-31. The orchestrator had proposed -30 dBsm as the floor, and the owner chose -40.

- **Whole vehicle:** each look within 3 dB down to a floor of -40 dBsm, for vehicles of this size. That is 50 to 54 dB below their strongest return. A weaker look only has to stay below the floor, too: compare both levels after adding the floor to them.
- **Gaps, seams, fasteners:** by what they add to the vehicle they sit on. A part 30 dB below the body moves the total by at most 0.3 dB, and an error of 3 dB in the part by at most 0.1 dB. Two designs of the same part are compared with each other at any level.
- **Full wave** nearly meets it: 99.7% of the looks above -40 dBsm. How it came there, and what it would take for the rest, stands on [the second page](full_wave.md). How fine the mesh has to be for it stands [here](mesh_fineness.md).
- **PO** can't meet it on finned vehicles at these frequencies: 48% of the looks above -40 dBsm are within 3 dB, 50% with "Solve the round body with GHOST".

Not covered: PO above 3 GHz. For **Full wave** one of these vehicles at 5 GHz stands on the second page.

## Scripts

| Script | What it does |
|---|---|
| `by_level.py REFERENCES WAY=FOLDER[:KEY] … [floor=-40]` | the first table and the figures below it |
| `azimuth_plot.py REFERENCE.npz FULL_WAVE.npz PO.npz ELEVATION OUT.png TITLE [floor=-30]` | the picture |
