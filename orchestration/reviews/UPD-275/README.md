# UPD-275, PO Solver: "Full wave" for coated bodies

PO Solver session, commit `9f3ea0a0147df0587cea2e44eb8eae80a0510d09` ([submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8249771202)); it contains [UPD-274](../UPD-274/README.md) (bare metal) as corrected in `449e1aa68`. Reviewed on 2026-12-31, on `main` with 273 updates.

**Result: right, merged together with UPD-274.**

- Every coating file that the tab takes for PO now works with "Full wave", too: on the whole body, on a part of it, or one for each block.
- Its levels hold against the exact series of a coated ball, against GHOST for round bodies, and against a separate full-wave solver, written by Codex for an earlier review and not part of GRIM, for four finned vehicles: 99.2 to 100% of all looks are within 3 dB, and every look within 30 dB of the strongest one. PO has 30 to 62%.
- Bare metal in full wave and ordinary runs of the PO Solver write the same files as before, to the last bit.
- Coatings that absorb next to nothing stay unsure if their reactance is negative or large. The guide says so for the negative ones.

## Checked

| What | Result |
| --- | --- |
| All tests on Linux | 129 of 129 files |
| All tests on Windows | 129 of 129 files |
| Random use of the whole window | 4,082 actions on Linux and 3,562 on Windows, no error |
| The compiled parts, built again from their source with Zig 0.13.0 | the same bytes |
| Bare metal in full wave with step 1 and with step 2: example rocket, a box, a turned box | all 24 entries the same to the last bit |
| Ordinary runs before and now | the same nine files to the last bit |
| The equations of the guide, worked out again on paper, and the C code | right |
| The same coating on both blocks or on the whole body | within 0.43 dB, the difference of their triangles |
| "Coat only a part" with a second mesh, against the same face as a block | the same field; a part that lies beside the skin or is missing is refused as in PO |
| Units: meters, inches, feet, millimeters | within 0.25 dB for looks within 20 dB of the strongest, 0.86 dB 33 dB below it |
| Two balls apart, one of them coated | the coating is on the right one |
| Files: from 0 ohm up, one row, too short, a negative resistance, words in a row, no header | solved right, or refused with the same words as in PO |
| Strips along the edge of a plate and square patches, 2 to 40 mm wide, with triangles of 22 mm | they keep their area; within 2.6 dB of triangles half as large, for looks within 30 dB of the strongest |
| Names and signs of VV, HH and VH: a coated body without symmetry, rolled about the line of sight | the fields mix as they must, within 0.2% of the strongest |
| The solver's process ended early, at ten moments; GRIM itself ended; **Cancel** at four moments (Windows) | ends at once, no file and no process is left |
| The tab: names of results, the texts beside **Solve**, too little memory, a file that doesn't cover the frequency | right |
| "Use these settings", the file opened again, "Show in Plotting", "Use as the body in Assembly" | right; Assembly now calls the body "Body (full wave)" |
| The new tests on Python 3.13 | 20 of 20 |

## Against known answers

Share of single looks within 1 and 3 dB, all looks from nose to tail at elevations 0, 10, 20 and 30 degrees, nulls too.

| Bodies | Coatings | Frequencies | Looks | Within 1 dB | Within 3 dB |
| --- | --- | --- | --- | --- | --- |
| Ball, 0.2 m wide, against its exact series | magnetic, 1000 ohm, 5000+5000j, 0.05+0.2j, 0.5+188j, 5-150j ohm | 0.5 to 3 GHz | 33,304 | 100% | 100%, most 0.37 dB |
| Eight round bodies coated all over, against GHOST | magnetic, dielectric, 100 ohm, 377 ohm | 0.75 to 3 GHz | 101,360 | 97.1% | 99.4% |
| Seven of them with a coating on one part | magnetic, 377 ohm | 0.75 to 3 GHz | 89,776 | 94.3% | 99.4% |
| Four of them with two coatings that meet | magnetic beside dielectric, 377 beside 100 ohm | 0.75 to 3 GHz | 24,616 | 97.7% | 99.7% |
| Can, cone and both disks, coated all over | 60+170j, 30-60j, 0.5+188j ohm | 0.75 to 3 GHz | 47,784 | 95.1% | 99.8% |
| The same, near the resonance of the example's dielectric coating | 99+232j, 311-11j, 235-54j ohm | 1.5 GHz | 17,376 | 98.7% | 99.9% |
| The same, next to no loss | 5-150j ohm | 0.75 to 3 GHz | 15,928 | 59.7% | 91.3% |
| | 5+400j, 20+800j ohm | 1.5 GHz | 11,584 | 62.8% | 92.5% |

The round bodies: can, disks 36 and 2 mm thick, lens with a knife edge, cone with a sharp rim, deep duct, thin tube, pointed body. A ball with 377 ohm returns next to nothing (its exact level is about 70 dB below the metal ball's); what GRIM gives instead is less than 0.1% of the metal ball's field.

"Magnetic" and "dielectric" are the example coatings of the PO Solver, 6.7+59.7j and 0+20.2j ohm at 1 GHz, 59+169j and 1.4+65j ohm at 3 GHz.

**Weakest with a usual coating:** thin plates whose faces are coated and whose rim is bare. On a disk 2 mm thick 90.7 to 100% of the looks are within 3 dB; the largest difference among strong looks is 5.2 dB, 16 dB below the strongest one. The magnetic current of the coating has to die out within about the plate's thickness of the rim, and one triangle there is many times larger. And thin knife edges with a resistive coating: on the lens with 100 ohm at 1 GHz 79% of the VV looks are within 3 dB, though all within 20 dB of the strongest one are within 1.4 dB. Both are a matter of the size of the triangles: with finer ones the differences from GHOST shrink, and Codex's solver on GRIM's own triangles is as far off.

## Four finned vehicles

At 1 GHz, against a separate full-wave solver that Codex wrote for an earlier review and that is not part of GRIM, on finer triangles of its own. 724 looks from nose to tail at elevations 0, 10, 20 and 30 degrees, VV and HH.

| Vehicle | Coating | Within 1 / 3 dB | Largest | Average within 30 degrees of the nose, VV / HH | PO within 3 dB | PO, average near the nose |
| --- | --- | --- | --- | --- | --- | --- |
| Rocket with canards and tail fins | magnetic all over | 95.0 / 99.4% | 13.7 dB | +0.43 / +0.35 dB | 32% | -2.5 / -2.7 dB |
|  | magnetic on all fins and wings | 98.0 / 99.7% | 5.9 dB | +0.12 / +0.10 dB | 38% | -2.7 / -3.7 dB |
|  | dielectric on the body, magnetic on fins | 97.0 / 99.8% | 4.5 dB | +0.20 / +0.16 dB | 36% | -2.8 / -3.6 dB |
|  | 377 ohm all over | 97.8 / 99.4% | 8.1 dB | +0.07 / +0.07 dB | 62% | -1.4 / -1.4 dB |
| Rocket with four tail fins | magnetic all over | 94.5 / 99.2% | 24.5 dB | -0.10 / -0.13 dB | 32% | -14.9 / -14.8 dB |
|  | magnetic on all fins and wings | 95.2 / 99.9% | 6.0 dB | -0.19 / -0.19 dB | 34% | -13.3 / -14.5 dB |
|  | magnetic on the body | 92.8 / 99.3% | 11.6 dB | -0.28 / -0.28 dB | 36% | -11.6 / -14.1 dB |
|  | dielectric all over | 95.9 / 99.7% | 11.2 dB | -0.09 / -0.08 dB | 33% | -14.2 / -15.7 dB |
| Rocket with wings and tail fins | magnetic all over | 94.6 / 99.5% | 7.7 dB | +0.11 / +0.09 dB | 32% | -11.5 / -8.1 dB |
|  | magnetic on all fins and wings | 94.3 / 99.5% | 16.3 dB | +0.05 / +0.06 dB | 30% | -10.4 / -8.2 dB |
|  | dielectric on the body, magnetic on fins | 93.4 / 99.7% | 7.4 dB | +0.09 / +0.11 dB | 31% | -11.1 / -8.5 dB |
| Cruise missile with one straight wing | magnetic all over | 97.0 / 100.0% | 2.8 dB | +0.14 / +0.02 dB | 38% | -3.2 / -4.1 dB |
|  | magnetic on all fins and wings | 96.4 / 99.7% | 15.6 dB | +0.11 / +0.00 dB | 37% | -2.9 / -4.3 dB |
|  | magnetic on the body | 95.2 / 99.4% | 6.1 dB | +0.14 / -0.06 dB | 42% | -0.4 / -2.7 dB |

Every look that is more than 3 dB off lies at least 32 dB below the strongest one. The largest differences are single looks in deep nulls. The two references for each case, with sides of 0.16 and 0.2 wavelengths, agree within 3 dB at 99.0 to 100% of the looks, no better than GRIM agrees with them.

![Level and difference over azimuth for the rocket with canards](canards_fins.png)

**Are the triangles fine enough?** Their sides are 0.11 wavelengths where a body needs few of them, and grow to 0.22 where it needs many. The rocket with four tail fins, solved again by GRIM with finer ones:

| Frequency, coating | Sides, as the tab takes them and finer | Within 3 dB, VV / HH | Looks within 30 dB of the strongest one |
| --- | --- | --- | --- |
| 1 GHz, magnetic on the fins | 0.110 and 0.090 wavelengths | 100 / 100% | every look, weak ones too, within 1.9 dB |
| 3 GHz, bare | 0.220 and 0.150 | 99.4 / 96.7% | all within 1.1 dB |
| 3 GHz, magnetic on the fins | 0.203 and 0.150 | 96.5 / 98.1% | all within 1.0 dB |

A thin coated plate by itself needs the finer ones: 2 to 8 mm thick and 0.15 by 0.1 m wide, at 3 GHz with the magnetic coating, 74 to 96% of its VV looks and 91 to 100% of its HH looks are within 3 dB with sides of 0.22 wavelengths, and 95 to 100% with 0.11. GRIM takes 0.11 for so small a part.

## False resonances

Coated skin has them, too: at single frequencies the field inside the closed body has a second solution. These frequencies were calculated for GRIM's own triangles, and the bodies were solved exactly there, with and without GRIM's remedy, a loss on the inner side of the coating. Looks more than 3 dB off, and the largest difference within 30 dB of the peak:

| Body and coating | Frequency | Without the remedy | As submitted | Against |
| --- | --- | --- | --- | --- |
| Ball, 0.05-188j ohm | 1,981.64 MHz | none, 0.7 dB | none, 0.0 dB | exact series |
| | 1,980.63 MHz | none, 0.9 dB | none, 0.0 dB | exact series |
| Can, front half with 0.02+20j ohm | 1,243.49 MHz | 1.2%, 4.1 dB | 0.3%, 2.0 dB | GHOST |
| Can, lids with 0.02+20j ohm | 1,175.93 MHz | none, 1.2 dB | none, 1.2 dB | GHOST |
| Can, side with 0.0005+100j ohm | 1,016.79 MHz | none, 1.6 dB | none, 1.6 dB | GHOST |
| Can, front half with 0.0005-188j ohm | 1,003.84 MHz | 41.5%, 36.8 dB | 38.3%, 28.1 dB | GHOST |

In the last one GRIM is wrong, but not by a false resonance: a coating without any loss and with a negative reactance guides slow waves that go back and forth between its ends, with true, very narrow resonances that no mesh gets right. This is the limit that the guide names.

## Codex's check of this submission

Codex checked step 2 for itself, on Linux without the tab: a ball against its exact series and a disk 36 mm thick with square rims against GHOST, both all over with `dielectric_100mil.csv`, at 41 frequencies from 1 to 2 GHz ([B2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8253345842), [B6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8253356264), [report](https://github.com/14cole/20261028_GRIM/blob/cdb6b2c2a85fbb3bd6859901468cdc3abd6223b2/review-full-wave/B2-dielectric.md)), and then the disk every 1 MHz from 1.44 to 1.46 GHz, where one of its levels is weakest ([B2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8253752158), [C3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8253758463)). **It found no fault.**

| What it found | My check |
| --- | --- |
| Ball: all 14,842 looks within 0.05 dB | As in my own runs, see above |
| Disk: 99.63% of 14,842 looks within 3 dB. The 55 others lie at least 34 dB below the peak, between 1.25 and 1.45 GHz. **At 1, 1.5 and 2 GHz there are none** | Repeated at four elevations: 98.2% of 8,688 looks from 1.25 to 1.5 GHz within 3 dB, 92 to 95% of one polarization at 1.25, 1.325 and 1.35 GHz. The worst one is 11.9 dB off, 54 dB below the peak. All within 20 dB of the peak are within 0.5 dB |
| The worst miss, 15.7 dB at 52 dB below the peak, shrinks to 2.2 dB with sides less than half as long | The same as on the other bodies here: a matter of the size of the triangles |
| Every 1 MHz around the weakest level: 1% of 7,602 looks are off, all in HH and at least 40 dB below the peak. The weakest level lies at 1.449 to 1.450 GHz instead of 1.445 to 1.446. Three of GRIM's meshes, for three lists of frequencies, agree there within 2 dB and are off together | The same shift of 0.3% here. With sides of 0.07 wavelengths it lies near 1.4475 GHz, and with 0.05 no look from 1.44 to 1.445 GHz is off ([`disk_null.py`](disk_null.py)). It isn't the round rim that is cut into straight pieces: GRIM's triangles keep the volume of the disk within 0.03% |
| The loss on the inner side of the coating is needed: on a ball with 0.01-188j ohm 222 of 362 looks were off without it, none with it. On the disk it makes no difference, 37 misses either way | See "False resonances" |
| Single precision moves no look by more than 0.003 dB | |
| The other remedy, no field at points inside the body, helps coated bodies too, but not with every weight that was right for bare metal | GRIM doesn't use it |

It proposes the disk at 1.45 GHz as a test for later changes to the triangles.

It also checked the window and the compiled parts of both steps ([D1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8254230160), [D1.2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8258443895), [D3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8254139801)):

| What it found | My check |
| --- | --- |
| Eight runs in the window on Linux: the progress never goes back, **Cancel** lets the next run start 0.15 s later, and **Show in Plotting** and Assembly take the result. The memory told was more than the run took each time | The same on Windows and Linux |
| With a vehicle the time and memory of a full-wave run appear 6 to 7 s later than they could: the tab tries four ways of PO first. In a trial that tries full wave first they show after 1.3 to 2.6 s instead of 7.5 to 9.3 s, with the same numbers ([D1.1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8254614509)) | Right by the code. **Solve** doesn't have to wait for them, it can be pressed at once |
| If the mesh's file is replaced while the tab reads it and GRIM stays in front, the tab goes on showing the old body with its time and memory. **Solve** takes the new file | Right, and the same without **Full wave** and in much older versions (UPD-249). A file that is replaced after all has been read isn't noticed either. Coming back to GRIM's window or pressing **Solve** reads the new one, and every one of my 14 runs solved the file that was there ([`replaced_file.py`](replaced_file.py)). In a trial a few lines that look at the file once more when the reading ends cure it for a file that is replaced while it is read ([`saved_anew.diff`](saved_anew.diff)) |
| A patch for this ([D1.3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8259034440)). It looks at the file with every step of the window, and once a second when nothing goes on | It cures both cases, but the window waits for each look. With a drive that takes two seconds to answer, as a network drive that is far away or gone may, the window stands still all the time, and five changes of an entry take 20 s. With a drive that gives the file another number at each look the mesh is never read to the end and **Solve** never starts ([`odd_drives.py`](odd_drives.py) imitates both). `main` and my trial look once and have neither. **So take the trial's lines, not this patch** |
| A second patch ([D1.4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8259256782)) tries PO only when PO is chosen. The time and memory of **Full wave** show 6 to 8 s sooner, and the first change to PO takes as long. No level changes | Right, and it gains more on two of the vehicles here, triangulated as by CAD: they show after 4.1 and 3.0 s instead of 23.0 and 18.5 s, and 3.5 and 2.7 s after **Full wave** is checked instead of 22.7 and 18.4 s. PO's time then shows after 4.6 and 3.9 s, and going back takes no time ([`first_estimate.py`](first_estimate.py)). [`next_update.diff`](next_update.diff) joins it with my lines above and has a test for each. With it all 70 tests of the tab and the 20 of full wave pass |
| The libraries for Windows and Linux work on processors without AVX2, 18 of 18 runs on emulated ones, and built again from their source they are the same bytes | The same bytes, and the same fields without AVX2 |

## Between the usual frequencies

Codex's disk was off only between 1, 1.5 and 2 GHz, where tests usually are. So the other bodies were solved at other frequencies, too: ball, can, disk, lens, cone and duct at 1.15, 1.25, 1.35, 1.7, 2.3 and 2.6 GHz, the thin disk, the pointed body and the thin tube at 1.15, 1.35, 1.7 and 2.3 GHz. **They are as good there.**

| Coating all over | Looks | Within 1 / 3 dB | Lowest share within 3 dB for one body, frequency and polarization | Largest difference within 20 dB of the peak |
| --- | --- | --- | --- | --- |
| magnetic | 69,504 | 95.5 / 99.6% | 92.3%, lens at 1.15 GHz, VV | 2.5 dB |
| dielectric | 69,504 | 95.6 / 99.3% | 87.3%, lens at 2.3 GHz, VV | 1.9 dB |
| 377 ohm | 60,816 | 95.2 / 98.6% | 91.2%, pointed body at 2.3 GHz, HH | 2.2 dB |

The ball with 377 ohm isn't counted: by theory it returns nothing at all.

A whole vehicle, GRIM's own triangles against its own finer ones ([`band_vehicle.py`](band_vehicle.py)), 1,448 looks at each frequency:

| Vehicle and coating | Frequencies | Within 1 / 3 dB | Largest difference within 30 dB of the peak |
| --- | --- | --- | --- |
| Rocket with four tail fins, magnetic on the fins | 1.13, 1.27, 1.42, 1.6, 1.8 and 2.1 GHz, the finer ones with 2.1 to 2.9 times as many unknowns | 98.5 / 99.9% | 1.8 dB |
| Rocket with canards and tail fins, dielectric all over | 1.13, 1.42 and 1.8 GHz, 1.8 to 2.2 times as many | 96.8 / 99.6% | 1.4 dB |
| | 2.1 GHz, 1.7 times as many | 87.8 / 98.6% | 1.7 dB |

GRIM's triangles have sides of 0.11 wavelengths at 1.13 GHz and 0.18 at 2.1 GHz. That is why more looks move there.

## At the highest frequencies

A body that would need more than 12,000 triangle sides gets coarser triangles, up to sides of 0.22 wavelengths. The four finned vehicles, 84 to 100 in long, get the coarsest ones from 2.1 to 2.8 GHz on, the example rocket (60 in) from 3.5 GHz. The comparisons above hardly reach them. So two round bodies were solved there, too, bare and coated all over, against GHOST, 724 looks for VV and for HH each. **About 96% of the looks are within 3 dB there, instead of 99%:**

| Body | Coating | Frequency | VV within 1 / 3 dB | HH within 1 / 3 dB | Largest difference within 20 dB of the peak |
| --- | --- | --- | --- | --- | --- |
| Pointed body, 63 in long | bare | 3.5 GHz | 86.6 / 98.5% | 83.3 / 95.7% | 1.5 dB |
| | | 4 GHz | 81.9 / 97.7% | 75.6 / 95.7% | 1.0 dB |
| | | 5 GHz | 75.4 / 92.5% | 76.7 / 95.3% | 0.4 dB |
| | | 6 GHz | 83.8 / 95.9% | 80.7 / 95.9% | 0.4 dB |
| | dielectric | 3.5 GHz | 83.4 / 99.0% | 72.4 / 95.4% | 2.5 dB |
| | | 4 GHz | 71.5 / 95.0% | 68.8 / 93.2% | 2.5 dB |
| | magnetic | 3.5 GHz | 85.2 / 98.1% | 88.3 / 98.8% | 0.1 dB |
| | | 4 GHz | 78.6 / 91.6% | 86.3 / 93.9% | 0.3 dB |
| Can, 20 in long | bare | 5 GHz | 98.3 / 100% | 97.2 / 99.7% | 0.4 dB |
| | dielectric | 5 GHz | 74.9 / 96.1% | 79.8 / 96.7% | **3.6 dB** |
| | magnetic | 5 GHz | 99.2 / 100% | 97.8 / 99.7% | 0.1 dB |

- The pointed body drawn with 144 flat sides around instead of 72 gives nearly the same: bare 94.5 / 96.3% (VV / HH within 3 dB) at 5 GHz and 94.2 / 95.9% at 6 GHz, dielectric 95.7 / 95.9% and magnetic 94.8 / 97.1% at 4 GHz.
- The rocket with canards, dielectric all over, at 1.5 GHz with the coarsest triangles on purpose, against GRIM's own with sides of 0.11 wavelengths: 98.3 / 98.5% within 3 dB. The others lie at least 26 dB below the peak and are up to 4.9 dB off within 30 dB of it.
- **Finer triangles help, at a price.** The bare pointed body at 4 GHz has 97.5 to 98.2% of its looks within 3 dB with sides of 0.214 wavelengths, and 99.2 to 99.4% with 0.16. That takes 2.7 times the memory and 4.5 times the time. Over eight round bodies with eight coatings each, at 1.6 to 2.5 GHz with the size forced ([`two_sizes.py`](two_sizes.py)), 84.6% of the looks are within 3 dB with 0.27, 92.6% with 0.214 and 96.5% with 0.16, and of those within 30 dB of the peak 91.5, 96.8 and 99.2%. The tab itself takes 0.11 for bodies as small as these.
- **Tried without success:** solving with two sizes and taking out the error that both have in common. It helps the can with the dielectric coating at 5 GHz, where the field is 3.8% off instead of 9.3%. Over the 64 cases it makes things a little worse, 89.1 to 91.4% of the looks within 3 dB instead of 92.6%: the error that comes from how the triangles happen to lie is as large, and it grows.

## Time and memory

The example rocket in the tab at 1.5 GHz with 360 looks, on a Windows runner with four processor cores and 16 GB:

| Coating | Unknowns | Told | Took |
| --- | --- | --- | --- |
| None | 8,853 | 30 s, 1.2 GB | 28 s, 0.84 GB |
| All over | 17,706 | 80 s, 3.2 GB | 119 s, 2.80 GB |
| On the nose | 10,491 | 30 s, 1.4 GB | 37 s, 1.12 GB |
| Two, on the nose and the fins, 39% of the skin | 12,299 | 40 s, 1.9 GB | 51 s, 1.47 GB |

At 5 GHz the tab says that the coated rocket needs about 30 GB, that 15 GB are free, and that it fits up to about 4.2 GHz.

## What stays

- One impedance for a coating at every angle, as in PO.
- Coatings that absorb next to nothing and have a negative or a large positive reactance, such as 5-150j or 5+400j ohm: one look of ten or more is over 3 dB off, on single bodies up to four of ten. It is a matter of the size of the triangles: on the disk 36 mm thick with 5+400j ohm 64% of the HH looks were within 3 dB, with half the side 99%. The guide names the negative ones only. The tab gives no warning, as the owner wanted.
- Coated thin plates with a bare rim, as above.

For the next update of the tab, passed on to its session on 2026-12-31: a mesh that is replaced while GRIM stays in front, and **Full wave** tried before PO, which the owner has approved ([`next_update.diff`](next_update.diff) has both, see above). The guide could name coatings with next to no loss and a large positive reactance as well, and with **Full wave** the message for a material file that doesn't cover the frequency still says "The estimate needs ... GHz." The guide says that nearly every look comes within 3 dB. It could add that this is about 96% of them where the triangles are coarsest, from about 2.5 GHz on for a vehicle 84 to 100 in long.

## Scripts

Each says at its top how it is started. The first argument is the checkout of GRIM.

| Script | What it does |
| --- | --- |
| `coated_round.py` | the ball and the round bodies against their known answers |
| `coated_refs.py`, `coated_vehicles.py`, `azimuth_plot.py` | references for the finned vehicles, GRIM against them, the picture |
| `finer.py`, `finer_vehicle.py`, `band_vehicle.py`, `plate_faces.py`, `narrow_strips.py` (with `by_sides.py`) | the size of the triangles |
| `two_sizes.py` | what finer triangles gain on round bodies, and two sizes of them joined |
| `coated_resonance.py` | false resonances |
| `disk_null.py` | the disk near its weakest level |
| `odd_coatings.py` | unusual files, units, a coated part, two solids, 1 to 300 MHz, 1e-6 to 1e6 ohm |
| `cross_polarized.py` | VH and its sign |
| `in_window.py`, `part_in_window.py`, `on_windows.py` | the tab; all of it on Windows |
| `replaced_file.py`, `odd_drives.py` | what the tab shows when the mesh's file is replaced while GRIM stays in front, and with a slow drive |
| `first_estimate.py` | how soon the tab tells the time of a run |
| `on_pc.py` | two minutes in the tab, for the check on the owner's PC |
