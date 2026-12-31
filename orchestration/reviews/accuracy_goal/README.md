# Does one goal of 3 dB make sense for every look?

2026-12-31, on the owner's question whether 3 dB at +10 dBsm and 3 dB at -80 dBsm should count alike.

**No.** At +10 dBsm an error of 3 dB is 5 to 10 m², at -80 dBsm about 0.01 mm². What a solver gets wrong is a field of its own, added to the right one, and it moves a look by

| What is wrong lies below the look by | 0 dB | 6 dB | 10 dB | 20 dB | 30 dB |
|---|---|---|---|---|---|
| Error at most | +6 dB, no limit down | +3.5 / -6.0 dB | +2.4 / -3.3 dB | +0.8 / -0.9 dB | +0.3 / -0.3 dB |

so 3 dB can be kept down to about 10 dB above the strength of what is wrong, and no further.

## Where GRIM misses, by the level of the look

Measured on 2026-12-31 on `main` (`27fbd6c3`).

| Level of the reference | Looks | **Full wave** within 3 dB | PO within 3 dB | PO with "Solve the round body with GHOST" |
|---|---|---|---|---|
| above 0 dBsm | 405 (6%) | 100% | 84% | 87% |
| -10 to 0 | 2,241 (31%) | 100% | 52% | 58% |
| -20 to -10 | 3,247 (45%) | 99.9% | 44% | 47% |
| -30 to -20 | 1,128 (16%) | 95.5% | 32% | 33% |
| -40 to -30 | 195 (3%) | 67.7% | 15% | 10% |
| below -40 | 24 (0.3%) | 2 of 24 | none | none |
| all | 7,240 | 98.1% | 45.9% | 49.3% |

Bare metal, four finned vehicles 84 to 100 in long at 1.5 GHz and one of them at 3 GHz, 181 azimuths at elevations 0, 10, 20 and 30, VV and HH. The reference is the orchestrator's own moment-method solver on other triangles, which isn't part of GRIM.

The same with coatings, fourteen runs of these vehicles at 1 GHz, against Codex's coated triangle solver, which isn't part of GRIM either:

| Level of the reference | Looks | **Full wave** within 3 dB | PO within 3 dB |
|---|---|---|---|
| above 0 dBsm | 1,147 (6%) | 100% | 64% |
| -10 to 0 | 8,356 (41%) | 100% | 28% |
| -20 to -10 | 7,795 (38%) | 100% | 40% |
| -30 to -20 | 2,449 (12%) | 98.8% | 43% |
| below -30 | 525 (3%) | 89.1% | 36% |

- **Full wave gets about the same amount wrong at every level:** as strong as a return of -38 dBsm in the middle, -42 to -33 dBsm for half of the looks. So it misses in weak looks only: of the 139 bare looks off by 3 dB or more, 98% are weaker than -20 dBsm and 61% weaker than -30 dBsm. Down to -30 dBsm 99.2% are within 3 dB, down to -40 dBsm 98.4%. Every average over 10 degrees is within 3 dB, and so is the strongest look of every such sector. With coatings 86 of 20,272 looks are off by 3 dB or more, all weaker than -20 dBsm.
- **PO misses at strong levels, too:** what it gets wrong is as strong as -17 dBsm in the middle, -22 to -12 dBsm for half of the looks. Of its 3,920 bare looks off by 3 dB or more, 76% are at -20 dBsm or stronger. Leaving out the looks below -40 dBsm moves its share from 45.9 to 46.0%, and leaving out those below -30 dBsm to 46.9%. Its average over 30 degrees of azimuth is within 3 dB in 70% of the sectors and within 5 dB in 84%; the strongest look of such a sector in 70 and 82%. With "Solve the round body with GHOST" the averages are within 3 dB in 72% and within 5 dB in 90%.

![Level and difference over azimuth](azimuth_3GHz.png)

The rocket at 3 GHz and elevation 10, the run with the most weak looks.

### How far the references can be trusted at weak looks

A reference is off by a little itself, and at weak looks that counts. How far apart the two finest references of each run are, and how far **Full wave** is from the finest one, each as the return that the difference would have by itself:

| Run | The two finest references apart | **Full wave** from the finest | Looks from -40 to -30 dBsm, and **Full wave** within 3 dB there |
|---|---|---|---|
| finned rocket, 1.5 GHz | -48 dBsm | -43 dBsm | 28, 93% |
| four canards, 1.5 GHz | -46 dBsm | -37 dBsm | 7, 3 of 7 |
| straight wings and a tail, 1.5 GHz | -47 dBsm | -34 dBsm | 7, 6 of 7 |
| mid wings and tail fins, 1.5 GHz | -43 dBsm | -34 dBsm | 22, 12 of 22 |
| finned rocket, 3 GHz | -47 dBsm | -39 dBsm | 131, 65% |

At 3 GHz both references are as coarse as the triangles of **Full wave** itself (sides of 0.2 and 0.22 wavelengths). So part of what counts as missed below -30 dBsm there may be the reference's own error, and the 67.7% above is a lower bound that rests mostly on this run. The other four runs do show what **Full wave** gets wrong.

## The goal

Decided by the owner on 2026-12-31. The orchestrator had proposed -30 dBsm as the floor, and the owner chose -40.

- **Whole vehicle:** each look within 3 dB down to a floor of -40 dBsm, for vehicles of this size. That is 50 to 54 dB below their strongest return. A weaker look only has to stay below the floor, too: compare both levels after adding the floor to them.
- **Gaps, seams, fasteners:** by what they add to the vehicle they sit on. A part 30 dB below the body moves the total by at most 0.3 dB, and an error of 3 dB in the part by at most 0.1 dB. Two designs of the same part are compared with each other at any level.
- **PO** can't meet it on finned vehicles at these frequencies: 46% of the looks above -40 dBsm are within 3 dB, 49% with "Solve the round body with GHOST".

Not covered: higher frequencies, where there is no full-wave reference for a whole finned vehicle.

## Scripts

| Script | What it does |
|---|---|
| `by_level.py REFERENCES FULL_WAVE PO [floor=-30]` | the first table and the figures below it |
| `azimuth_plot.py REFERENCE.npz FULL_WAVE.npz PO.npz ELEVATION OUT.png TITLE [floor=-30]` | the picture |
