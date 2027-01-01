# What **Full wave** needs to keep 3 dB down to -40 dBsm

2026-12-31, for [the owner's goal](README.md): on whole vehicles 84 to 100 in long each look within 3 dB down to -40 dBsm. This is the orchestrator's trial outside GRIM. The owner said yes to the finer edges on 2026-12-31 and to the smaller share on 2027-01-01, and the PO Solver session built both.

**In `main` since 2027-01-01** ([UPD-278](../UPD-278/README.md), [UPD-279](../UPD-279/README.md)). With both, 33 of the 11,539 looks above -40 dBsm miss by 3 dB or more, before 359: 99.7% are within 3 dB and 96.9% within 1 dB. "Today" on this page means `main` before them, `b443c78af`. One thing was built otherwise than in this trial: triangles are cut along edges that turn by more than 42 degrees, not 22. With 22, round bodies drawn with 12 to 16 sides are cut along each of their sides and take four to five times the memory for nothing.

**In short:** nearly all of what **Full wave** gets wrong comes from the triangles along sharp edges and at pointed tips. Cutting each of them in two takes the looks above -40 dBsm that are within 3 dB from 96.9 to 99.4%, over four finned vehicles of bare metal at 1.5 and 3 GHz. With coatings it is 98.1 → 99.7% (two of them, 1.5 GHz). The 66 bare looks that still miss are all weaker than -22 dBsm. Edges that turn inward, as at the foot of a fin, need no cut. Without cuts there it takes 1.2 to 1.4 times the memory at 3 GHz, and the highest frequency that fits a PC with 32 GB drops by 4 to 10%. A share of 0.01 instead of 0.05 of the magnetic equation brings long bodies closer near the nose, at no cost. A further step, to solve only one side of a vehicle whose left and right are alike, would more than pay for that. It waits until Codex's separate solver, which has this built in, has been reviewed.

## Where the misses come from

The current on metal peaks along sharp edges and at pointed tips, and one row of triangles 0.11 to 0.22 wavelengths wide can't follow it. Two things show that this is what **Full wave** gets wrong:

- **Bodies with an exact answer.** What **Full wave** gets wrong on a ball lies 50 dB and more below what the ball returns. On bodies with edges it is as strong as the returns in this table. The answers come from GHOST's solver for round bodies, at 1.5 GHz, with sides of 0.22 wavelengths:

  | Body, bare metal | Triangles as they are | Cut once along edges and at tips | Cut twice |
  |---|---|---|---|
  | Disk, 0.3 m wide and 4 mm thick | -46 dBsm, 98.8% of all looks within 3 dB | -62 dBsm, 100% | -65 dBsm, 100% |
  | Tube with flat ends, 0.2 m wide and 0.6 m long | -45 dBsm, 99.2% | -51 dBsm, 100% | -53 dBsm, 100% |
  | Cone with a pointed tip, 0.2 m wide and 0.4 m long | -42 dBsm, 96.3% | -51 dBsm, 100% | -56 dBsm, 100% |

- **Finer triangles everywhere help less than finer ones at the edges.** The vehicle with straight wings at 1.5 GHz: sides of 0.13 instead of 0.16 wavelengths take what is wrong from -32 to -35 dBsm, one cut along the edges takes it to -42 dBsm for fewer unknowns.

## First step: cut the triangles that touch an edge or a tip

After **Full wave** has made its even triangles, each one that touches an edge of more than 22 degrees (42 in `main`) that turns outward is cut in two along it, at a third of its height. At tips and corners, where the angles around a point fall short of a full turn by more than half a radian, the sides that leave the point are cut even where they are edges themselves. Sides shorter than 0.15 of the wanted one stay whole. The shape of the skin doesn't change.

[`finer_edges.diff`](finer_edges.diff) does this in GRIM's own code, 78 lines in `full_wave.py` and nothing new in the window. GRIM's 20 tests of **Full wave** pass with it. The rule that chooses the size of the triangles stays: at most 12,000 unknowns wanted, sides from 0.11 to 0.22 wavelengths.

The four finned vehicles through GRIM's own path, `main` → with the cut, looks above -40 dBsm. In these runs the edges that turn inward were cut, too; without that the accuracy is the same for fewer unknowns, see [below](#edges-that-turn-inward-need-no-cut):

| Vehicle | Frequency | Unknowns | Time of the run | Within 3 dB | Within 1 dB | Largest miss |
|---|---|---|---|---|---|---|
| Finned rocket | 1.5 GHz | 11,799 → 9,630 | 49 → 30 s (1) | 100 → 100% | 96.7 → 99.7% | 2.3 → 1.3 dB |
| | 3 GHz | 15,087 → 17,415 | 88 → 126 s | 96.4 → 98.2% | 81.9 → 90.5% | 17.2 → 9.5 dB |
| Four canards | 1.5 GHz | 9,252 → 10,443 | 30 → 31 s | 98.1 → 99.5% | 88.5 → 97.5% | 11.0 → 6.7 dB |
| | 3 GHz | 15,243 → 19,908 | 91 → 166 s | 96.0 → 99.8% | 77.5 → 97.3% | 11.7 → 3.8 dB |
| Straight wings and a tail | 1.5 GHz | 9,180 → 11,253 | 30 → 47 s | 97.9 → 99.8% | 83.8 → 96.9% | 18.9 → 6.3 dB |
| | 3 GHz | 23,355 → 28,185 | 249 → 344 s | 94.7 → 99.7% | 69.9 → 96.2% | 29.5 → 10.4 dB |
| Mid wings and tail fins | 1.5 GHz | 10,143 → 12,735 | 37 → 55 s | 97.0 → 99.2% | 78.7 → 94.6% | 14.0 → 8.9 dB |
| | 3 GHz | 22,824 → 30,915 | 240 → 556 s | 95.0 → 99.3% | 72.1 → 92.2% | 12.7 → 4.9 dB |
| **All four** | 1.5 GHz | | | **98.3 → 99.6%** | 86.9 → 97.2% | 18.9 → 8.9 dB |
| | 3 GHz | | | **95.5 → 99.2%** | 75.3 → 94.1% | 29.5 → 10.4 dB |

724 looks in VV and HH each, on 4 cores, one run after the other. (1) The very first run, which also compiled and loaded everything.

At 5 GHz the vehicle with four canards goes from 94.5 to 99.9% within 3 dB and from 71.7 to 94.3% within 1 dB, the largest miss from 23.7 to 4.1 dB, for 42,068 instead of 34,824 unknowns. The finned rocket goes from 97.0 to 97.9% within 3 dB and from 81.8 to 88.8% within 1 dB, the largest miss from 20.5 to 14.5 dB, for 38,948 instead of 36,208 unknowns; 27 of its 30 misses lie within 30 degrees of the nose, see [below](#a-smaller-share-of-the-magnetic-equation-helps-near-the-nose). These runs and their references (0.19 wavelengths, two cuts, 74,432 and 56,112 unknowns) used the mirror planes below, to fit into 16 GB.

The same with other sizes and with a second cut, for all four vehicles together. "Wrong" is the field that separates a solution from the reference, as the return it would have by itself, in the middle of all looks:

| Triangles | 1.5 GHz: within 3 / 1 dB | largest | wrong | 3 GHz: within 3 / 1 dB | largest | wrong |
|---|---|---|---|---|---|---|
| as they are today | 98.3 / 87.0% | 19.6 dB | -35 dBsm | 95.3 / 74.1% | 13.5 dB | -34 dBsm |
| 0.22 wavelengths, one cut | 99.6 / 95.1% | 9.1 dB | -40 dBsm | 99.4 / 95.7% | 8.1 dB | -44 dBsm |
| 0.19, one cut | 99.8 / 97.3% | 7.2 dB | -43 dBsm | 99.8 / 97.3% | 8.8 dB | -47 dBsm |
| 0.16, one cut | 99.8 / 97.8% | 5.8 dB | -45 dBsm | | | |
| 0.22, two cuts | 99.8 / 97.9% | 7.3 dB | -44 dBsm | 99.6 / 97.8% | 8.4 dB | -48 dBsm |
| 0.19, two cuts | 99.97 / 99.3% | 10.0 dB | -49 dBsm | 99.9 / 98.6% | 5.5 dB | -53 dBsm |
| 0.16, two cuts | 100 / 99.5% | 2.8 dB | -50 dBsm | the reference | | |

5,786 looks above -40 dBsm at 1.5 GHz and 5,753 at 3 GHz: 181 azimuths from the nose to the tail at elevations 0, 10, 20 and 30, VV and HH. The references are much finer solutions with the same equations, see [below](#how-far-the-references-can-be-trusted).

By the level of the reference, both frequencies together, in GRIM's own code:

| Level of the reference | Looks | **Full wave** today, within 3 dB | With the cut |
|---|---|---|---|
| above 0 dBsm | 675 | 100% | 100% |
| -10 to 0 | 3,384 | 99.9% | 100% |
| -20 to -10 | 5,477 | 98.8% | 100% |
| -30 to -20 | 1,752 | 87.7% | 98.5% |
| -40 to -30 | 251 | 70.5% | 84.5% |
| all above -40 dBsm | 11,539 | 96.9% | 99.4% |

Today 359 of the 11,539 looks above -40 dBsm miss by 3 dB or more, 113 of them by 5 dB or more, at up to -6 dBsm. With the cut 66 do, 16 of them by 5 dB or more, all weaker than -22 dBsm. Of the 45 looks below -40 dBsm 18 come out above -37 dBsm today and 5 with the cut. What is wrong is as strong as -35 dBsm in the middle today, and -43 dBsm with the cut.

![Level and difference over azimuth](edges_3GHz.png)

### Edges that turn inward need no cut

Where two faces meet at an angle that opens toward the air, as at the foot of a fin, the current has no peak. 29 to 48% of the sharp edges of the four vehicles are of this kind. All four together with and without the cut there, each pair with the same sides, looks above -40 dBsm:

| Frequency | Cut along | Unknowns, on average | Within 3 dB | Within 1 dB | Largest miss | Wrong |
|---|---|---|---|---|---|---|
| 1.5 GHz | all sharp edges | 11,704 | 99.67% | 97.5% | 7.4 dB | -43 dBsm |
| | outward ones only | 10,723 | 99.72% | 97.6% | 7.3 dB | -43 dBsm |
| 3 GHz | all sharp edges | 24,357 | 99.34% | 94.8% | 13.3 dB | -44 dBsm |
| | outward ones only | 22,458 | 99.32% | 94.8% | 12.0 dB | -44 dBsm |

So the diff cuts outward edges only. The unknowns drop by 3 to 15%, depending on the vehicle. For the size that the tab tells, 20 triangles per side along an outward edge fit the four vehicles and the example rocket within 0.91 to 1.16 times the real number (`main` has 10).

### What it costs

The cut adds unknowns along the edges. Below about 2 GHz the tab's rule makes up for most of them with slightly longer sides: at 1.5 GHz the runs above took 30 to 55 s and at most about 2 GB. Above, where the sides are at their longest already, the runs at 3 GHz needed 1.3 to 1.8 times the memory and 1.4 to 2.3 times the time with every sharp edge cut. With outward edges only it is 1.2 to 1.4 times the memory. This is what the tab would tell then, on `main` → with the cut:

| Vehicle | Memory at 3 GHz | at 5 GHz | Highest frequency with 26 GB free, bare | coated all over |
|---|---|---|---|---|
| Finned rocket | 2.3 → 2.8 GB | 12.1 → 14.2 GB | 6.2 → 6.0 GHz | 4.2 → 4.0 GHz |
| Four canards | 2.7 → 3.7 GB | 13.6 → 17.5 GB | 6.0 → 5.6 GHz | 4.1 → 3.7 GHz |
| Straight wings and a tail | 4.6 → 6.2 GB | 25.9 → 32.2 GB | 5.0 → 4.7 GHz | 3.4 → 3.1 GHz |
| Mid wings and tail fins | 5.1 → 7.1 GB | 28.4 → 36.3 GB | 4.9 → 4.5 GHz | 3.3 → 3.0 GHz |

A PC with 32 GB has about 26 GB free.

Larger triangles on the smooth skin could pay for the cut in bare metal. All four vehicles at 3 GHz:

| Triangles | Unknowns, on average | Within 3 dB | Within 1 dB | Largest miss | Wrong |
|---|---|---|---|---|---|
| today: 0.22 wavelengths | 19,127 | 95.5% | 75.3% | 29.5 dB | -34 dBsm |
| 0.28, one cut | 15,088 | 97.6% | 85.2% | 33.5 dB | -39 dBsm |
| 0.25, one cut | 18,623 | 98.5% | 89.8% | 24.0 dB | -41 dBsm |
| 0.22, one cut | 24,105 | 99.2% | 94.1% | 10.4 dB | -43 dBsm |

So with the cut a run of today's size is closer than today, and one with a fifth fewer unknowns is, too. For the goal 0.22 is the better choice.

### A smaller share of the magnetic equation helps near the nose

**Full wave** solves the electric field equation plus 0.05 times the magnetic one, which keeps it right at the false resonances of a closed body. The magnetic one is the less accurate of the two, and what it gets wrong shows most where the return is weak, near the nose of a long body. The same triangles with the cut and three shares, looks above -40 dBsm:

| Bodies | Share | Within 3 dB | Within 1 dB | Largest miss | Wrong |
|---|---|---|---|---|---|
| All four, 1.5 GHz | 0.05 | 99.79% | 97.9% | 12.4 dB | -43.7 dBsm |
| | 0.02 | 99.90% | 98.0% | 8.3 dB | -44.3 dBsm |
| | 0.01 | 99.86% | 98.1% | 6.9 dB | -44.5 dBsm |
| All four, 3 GHz | 0.05 | 99.32% | 94.8% | 12.0 dB | -43.9 dBsm |
| | 0.02 | 99.48% | 95.4% | 9.7 dB | -44.3 dBsm |
| | 0.01 | 99.51% | 95.4% | 10.1 dB | -44.5 dBsm |
| Finned rocket, 5 GHz | 0.05 | 97.89% | 88.8% | 14.5 dB | -48.0 dBsm |
| | 0.02 | 98.38% | 90.4% | 13.9 dB | -48.3 dBsm |
| | 0.01 | 99.09% | 91.5% | 12.6 dB | -48.7 dBsm |

Within 30 degrees of the nose the finned rocket at 5 GHz misses 27 of 235 looks with 0.05, 19 with 0.02 and 9 with 0.01. A smaller share costs neither time nor memory.

Does 0.01 still keep **Full wave** right at false resonances? They were found on the cut triangles with GRIM's own matrix. Right on each one the body was solved with the electric equation alone and with the shares, and compared with the mean of the electric equation's results just beside it. Looks more than 3 dB off, and the largest difference:

| Body | Frequency | Electric equation alone | Share 0.05 | 0.02 | 0.01 |
|---|---|---|---|---|---|
| Plate, half an inch thick (1) | 1,476.40 MHz | 22.1%, 41.1 dB | none, 1.1 dB | none, 1.2 dB | none, 1.1 dB |
| | 1,484.51 MHz | 12.3%, 42.5 dB | none, 0.9 dB | none, 1.2 dB | none, 1.3 dB |
| | 2,994.92 MHz | 3.9%, 27.0 dB | none, 0.6 dB | | none, 0.8 dB |
| | 3,008.02 MHz | 5.7%, 22.6 dB | none, 0.8 dB | | none, 0.4 dB |
| Plate, 2 in thick (1) | 1,475.25 MHz | none, 0.6 dB | none, 0.2 dB | none, 0.1 dB | none, 0.0 dB |
| | 1,488.37 MHz | none, 0.6 dB | none, 0.4 dB | none, 0.2 dB | none, 0.1 dB |
| | 2,995.59 MHz | 17.0%, 30.0 dB | none, 1.5 dB | | none, 0.6 dB |
| | 3,008.33 MHz | 9.8%, 28.5 dB | none, 3.0 dB | | none, 0.8 dB |
| Box, 150 by 150 by 12.7 mm (2) | 1,413.75 MHz | 19.2%, 16.2 dB | none, 0.1 dB | none, 0.0 dB | none, 0.0 dB |
| Four canards (2) | 1,508.96 MHz | 1.5%, 15.3 dB | none, 1.3 dB | none, 0.6 dB | none, 0.4 dB |
| | 1,509.01 MHz | 0.5%, 6.8 dB | none, 1.3 dB | none, 0.6 dB | none, 0.4 dB |
| Finned rocket (2) | 1,512.81 MHz | 0.1%, 6.5 dB | | | none, 0.7 dB |
| | 1,513.63 MHz | 0.5%, 7.7 dB | | | none, 0.9 dB |
| | 1,513.67 MHz | 0.3%, 6.3 dB | | | none, 1.2 dB |
| | 3,001.32 MHz | 2.3%, 20.0 dB | 1.0%, 10.3 dB | | 0.3%, 5.7 dB |
| | 3,001.36 MHz | 2.7%, 12.6 dB | 1.0%, 10.4 dB | | 0.3%, 5.1 dB |
| | 3,001.46 MHz | 0.7%, 7.9 dB | 0.8%, 10.6 dB | | 0.1%, 3.5 dB |

(1) Looks above -40 dBsm. (2) All looks, deep nulls too. So 0.01 keeps it right there, and mostly closer than 0.05 does.

Bodies that are coated only in part have a remedy of their own on the coated skin, a small loss on the inner side of the coating. It stays as it is, and with 0.01 on their bare skin they stay right, too. All looks, deep nulls too:

| Body and coated part | Frequency | No remedy at all | Share 0.05 | 0.01 | Against |
|---|---|---|---|---|---|
| Can, front half with 0.02+20j ohm | 1,243.47 MHz | 1.0%, 12.3 dB | none, 2.1 dB | none, 1.3 dB | GHOST |
| | 1,243.58 MHz | 1.0%, 8.4 dB | none, 1.9 dB | none, 1.2 dB | GHOST |
| Can, lids with 0.02+20j ohm | 1,175.90 MHz | none, 1.4 dB | none, 1.1 dB | none, 1.4 dB | GHOST |
| Can, side with 0.0005+100j ohm | 1,016.77 MHz | none, 2.1 dB | none, 1.4 dB | none, 2.0 dB | GHOST |
| Plate, 2 in thick, one half with 0.01+31j ohm | 1,483.28 MHz | 17.6%, 41.6 dB | none, 1.3 dB | none, 2.0 dB | just beside it |
| | 1,491.68 MHz | 19.6%, 27.3 dB | none, 1.6 dB | none, 0.6 dB | just beside it |

Exact round bodies through GRIM's own path, the cut along outward edges in both, share 0.05 → 0.01, all looks:

| Body, bare metal | Within 1 dB | Within 3 dB | Largest miss |
|---|---|---|---|
| Can, 0.2 m wide, 0.5 m long | 99.9 → 99.9% | 100 → 100% | 1.6 → 1.7 dB |
| Disk, 36 mm thick | 99.9 → 99.9% | 100 → 100% | 2.3 → 2.3 dB |
| Pointed body, 1.6 m long | 99.4 → 99.4% | 99.97 → 99.97% | 4.0 → 3.8 dB |
| Cone with a sharp rim | 99.8 → 99.7% | 99.98 → 99.98% | 5.7 → 4.4 dB |
| Lens with a knife edge of 3.8 degrees | 98.8 → 98.7% | 99.96 → 99.96% | 8.9 → 8.9 dB |
| Disk, 2 mm thick | 99.96 → 99.96% | 100 → 100% | 1.1 → 1.1 dB |
| Deep round duct, 0.16 m wide, 0.45 m deep | 99.9 → 99.9% | 100 → 100% | 1.6 → 1.7 dB |
| Can with a groove 3 mm wide and 20 mm deep | 97.1 → 99.3% | 99.7 → 99.9% | 13.1 → 5.7 dB |
| Can with a step of 2 mm around it | 99.9 → 99.9% | 100 → 100% | 1.3 → 1.8 dB |
| Disk, 6 mm thick, its rim rounded in 3 steps | 99.9 → 99.95% | 100 → 100% | 1.9 → 1.9 dB |
| Tube, 20 mm wide, 1.2 m long | 99.8 → 99.8% | 100 → 100% | 2.4 → 2.3 dB |

So the narrow groove's misses come from the magnetic equation. (With the edges at its bottom cut, too, the largest was 10.1 dB with 0.05.) The other bodies stay as they were.

With 0.01 GRIM's 20 tests of **Full wave** pass but one: `test_a_resonance_inside_the_body_does_not_show` wants the least singular value of a small ball's matrix at its first false resonance above 0.6 of the usual one. It is 0.91 with a share of 0.05, 0.64 with 0.02, 0.39 with 0.01 and 0.07 with none. The ball's levels are the same with all of them. [`share_test.diff`](share_test.diff) asks for levels instead, a kilohertz beside the false resonance of that thin box: 9 dB off without the share, at most 0.02 dB with 0.01 or 0.05. It passes with 0.01 and with 0.05, on Python 3.11 and 3.13.

### Coated vehicles

Two of the vehicles at 1.5 GHz with a thin dielectric coating (1.4 + 65j ohm), today → with the cut, looks above -40 dBsm. Both columns use the sides that the tab would choose:

| Vehicle | Coated | Unknowns | Within 3 dB | Within 1 dB | Largest miss | Wrong |
|---|---|---|---|---|---|---|
| Four canards | the body, bare fins | 16,988 → 17,640 | 98.5 → 99.7% | 89.1 → 97.7% | 15.7 → 4.6 dB | -34 → -42 dBsm |
| Straight wings and a tail | the body, bare wings | 17,216 → 19,700 | 97.9 → 99.7% | 84.2 → 97.0% | 10.6 → 6.8 dB | -32 → -41 dBsm |
| Four canards | all over | 19,216 → 21,464 | 99.0 → 99.7% | 89.4 → 97.7% | 5.6 → 3.8 dB | -35 → -40 dBsm |
| Straight wings and a tail | all over | 20,008 → 24,144 | 97.0 → 99.7% | 80.6 → 96.4% | 11.6 → 6.5 dB | -31 → -39 dBsm |
| **All four runs** | | | **98.1 → 99.7%** | 85.8 → 97.2% | 15.7 → 6.8 dB | -33 → -40 dBsm |

These runs and their references (0.13 wavelengths, two cuts, the electric equation alone on bare skin) used the mirror planes below, too. The next coarser triangles, 0.16 wavelengths with two cuts, have 5,789 of the 5,790 looks within 3 dB of these references and 99.4% within 1 dB, and are -47 dBsm from them. A separate solution at this level doesn't exist: Codex's coated triangle solver gives levels at 1 GHz only, on triangles too coarse to show the gain.

## Second step: mirror planes

Most vehicles have a left and a right side alike, and many a top and a bottom, too. Such a body falls into 2 separate problems with one mirror plane and into 4 with two, each with the currents of one half or one quarter of the skin. The matrix takes a half or a quarter of the memory, and its solution a quarter or a sixteenth of the time.

[`mirrored.py`](mirrored.py) tries this with GRIM's own matrix, cut included. It finds the planes by itself, through or between the fins, and gives the whole body's fields to -119 dB on a box, a tube and a wedge turned in space, with one to three planes, bare, coated, with two coatings and with bare ends. On the four vehicles it finds both planes in 2 to 7 seconds. A wing tip that is 2 mm higher than the other one is enough for none.

The vehicle with four canards at 3 GHz with two cuts, 724 looks on 4 cores:

| | Unknowns | Matrix | Time |
|---|---|---|---|
| as a whole body | 27,258 | 5.94 GB | 366 s |
| with its two mirror planes | 27,528 in 4 parts | 1.52 GB | 58 s |
| the same, one part at a time | 27,528 in 4 parts | 0.38 GB | 124 s |

The three agree: against the reference 100, 99.9 and 99.9% of the looks above -40 dBsm are within 3 dB. With 26 GB free, two planes would take the finned rocket to about 8.7 GHz and the vehicle with straight wings to about 7.2 GHz, and one part at a time to about 12 and 10 GHz. These four are estimates from the number of unknowns, not runs.

It has its limits. Both sides must have the same coatings, too. A vehicle without a mirror plane, or with a part on one side only, needs the whole solution as today. And in GRIM it is more work than the first step: finding the planes in drawings that are only nearly alike, and one more way through the solver to test and keep.

## Exact round bodies through GRIM's own path

Against GHOST, today → with the cut along every sharp edge. All looks count here, deep nulls too, at 3 to 6 frequencies from 0.5 to 5 GHz, VV and HH:

| Body, bare metal | Unknowns at most | Within 1 dB | Within 3 dB | Largest miss |
|---|---|---|---|---|
| Ball | 4,626 → 4,626 | 100 → 100% | 100 → 100% | 0.04 → 0.04 dB |
| Can, 0.2 m wide, 0.5 m long | 9,837 → 7,134 | 99.5 → 100% | 99.97 → 100% | 5.6 → 1.1 dB |
| Disk, 36 mm thick | 6,375 → 6,600 | 99.6 → 99.9% | 99.97 → 100% | 3.2 → 1.6 dB |
| Pointed body, 1.6 m long | 14,079 → 14,403 | 97.6 → 99.4% | 99.77 → 99.97% | 9.7 → 4.0 dB |
| Cone with a sharp rim | 4,737 → 5,808 | 98.5 → 99.8% | 99.88 → 99.98% | 23.0 → 5.7 dB |
| Lens with a knife edge of 3.8 degrees | 7,494 → 7,008 | 91.0 → 98.8% | 99.58 → 99.96% | 15.8 → 9.2 dB |
| Disk, 2 mm thick | 6,696 → 5,616 | 99.5 → 100% | 100 → 100% | 2.5 → 1.2 dB |
| Deep round duct, 0.16 m wide, 0.45 m deep | 9,828 → 10,683 | 99.4 → 99.9% | 99.99 → 100% | 3.5 → 1.6 dB |
| Can with a groove 3 mm wide and 20 mm deep | 7,326 → 8,187 | 96.7 → 97.7% | 99.7 → 99.6% | 10.1 → 10.1 dB |
| Can with 12 ribs, 3 mm wide, 2 mm high | 8,391 → 20,001 | 97.9 → 99.5% | 99.7 → 100% | 7.5 → 2.9 dB |
| Can with a step of 2 mm around it | 8,415 → 7,554 | 99.5 → 99.9% | 100 → 100% | 2.9 → 1.2 dB |
| Disk, 6 mm thick, its rim rounded in 3 steps | 4,806 → 5,178 | 99.8 → 99.8% | 100 → 100% | 2.2 → 1.8 dB |
| The same, rounded in 12 steps | 9,144 → 14,688 | 99.8 → 99.9% | 100 → 100% | 2.1 → 1.9 dB |
| Tube, 20 mm wide, 1.2 m long | 6,549 → 10,974 | 99.2 → 99.8% | 99.9 → 100% | 5.0 → 2.9 dB |

The groove stays as it was, so what is wrong there doesn't come from the triangles beside its edges, but from the magnetic equation, see [above](#a-smaller-share-of-the-magnetic-equation-helps-near-the-nose).

## How far the references can be trusted

No separate solver was accurate enough at these levels. So the references are solutions of the same equations (the electric one alone) on GRIM's own even triangles, made much finer: sides of 0.11 wavelengths at 1.5 GHz and 0.16 at 3 GHz, all with two cuts, 22,044 to 64,938 unknowns. They come from my script, which isn't part of GRIM, and fit into 16 GB only because it uses the mirror planes. They are kept in [`references`](references).

- **Against exact answers.** The disk above, solved with sides of 0.11 wavelengths and two cuts, is -73 dBsm from GHOST's solution. With 0.16 and two cuts the tube is -62 dBsm from it. The cone is -57 dBsm from it with 0.16 and one cut.
- **Against the next coarser triangles.** At 1.5 GHz the solutions with 0.16 and two cuts have every look above -40 dBsm within 2.8 dB of the references, 99.5% within 1 dB, and are -50 dBsm from them. The references at 3 GHz have these triangles. For two of the vehicles there are finer ones, 0.13 with two cuts: against them the references have every look within 2.4 dB, 99.3% within 1 dB, and are -55 dBsm off.
- **Against a separate solver.** My own solver of the earlier reviews shares no code with GRIM and has triangles made by gmsh on the true round shape. At 1.5 GHz it has 98.6 to 99.8% of the looks above -40 dBsm within 3 dB of the references. It has no finer triangles at edges, so it is itself -35 to -44 dBsm off.

## What stays

With the cut 66 of the 11,539 looks above -40 dBsm still miss by 3 dB or more, 27 of them between -30 and -20 dBsm and 39 between -40 and -30. The largest miss is 10.4 dB, at a look of -39.7 dBsm. The finned rocket at 3 GHz has 26 of them. A second cut and shorter sides would take these in, too: with sides of 0.16 wavelengths and two cuts every look of the four vehicles at 1.5 GHz is within 3 dB, for about twice the unknowns of one cut.

## Recommendation

1. **Build the first step into Full wave** (done, UPD-278). It is one change in one file, nothing new in the window, and it takes the looks above -40 dBsm within 3 dB from 96.9 to 99.4%.
2. **Lower the share of the magnetic equation to 0.01**, after the first step (done, UPD-279). It is one number and one test, and costs neither time nor memory. The finned rocket at 5 GHz goes from 97.9 to 99.1% within 3 dB with it.
3. **Hold the second step.** It would buy back the memory of the first one and more. But Codex is writing a separate full-wave solver that has mirror planes and compressed matrices built in, and a new session is to review it. If that one passes, this work would be for nothing.

## Scripts

| File | What it does |
|---|---|
| [`drawings`](drawings) | the four vehicles, triangles in meters, nose along +z |
| [`references`](references) | their finer solutions: `F` in meters, 724 looks (elevations 0, 10, 20 and 30, each with 181 azimuths from the nose to the tail) by VV and HH; `N` unknowns |
| [`references_coated`](references_coated) | the same at 1.5 GHz for two vehicles with 1.4+65j ohm on the body (`body`, the fins bare) or all over (`all`) |
| [`finer_edges.diff`](finer_edges.diff) | the first step in GRIM's code as tried here, on `main` `b443c78af`, with the cut along outward edges only |
| [`share_test.diff`](share_test.diff) | a test of the share on levels, for `test_po_full_wave.py` |
| `mirrored.py CHECKOUT MESH.npy GHZ [name=value …]` | one vehicle, with cuts and mirror planes; CHECKOUT is `main` from UPD-278 on, or `b443c78af` with the diff; `side=0.11 cuts=2 share=0` makes a reference like ours at 1.5 GHz, `side=0.16` at 3 GHz |
| `apart.py [floor=-40] REFERENCE.npz CASE.npz …` | how far solutions lie from a reference |
| `edges_plot.py REFERENCE.npz TODAY.npz WITH.npz LABEL ELEVATION OUT.png TITLE` | the picture |
