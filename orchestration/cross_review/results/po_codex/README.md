# Codex's review of the PO Solver, with UPD-212 and 216

**Everything these reviews found wrong in GRIM is corrected in `main`.** The three faults with bodies of several solids, [a flare that doesn't begin flush with the tube](#the-flare-an-edge-where-there-is-none), [a steep nose cone with a small gap at the joint](#steep-corners-at-a-joint-half-an-edge-or-none) and [a nose cone or boat tail that goes into the tube](#solids-that-go-into-each-other-no-edge-at-a-corner), are corrected since [UPD-263 and UPD-265](../../../reviews/UPD-263/README.md).

The reviews: the first one below, [the extended one](#the-extended-investigation-44-also-on-91c53fe8), [the follow-up](#the-follow-up-f1-to-f8-comment), [the fourth](#the-fourth-review-r1-to-r7-comment-on-c7edff98), [the fifth](#the-fifth-review-r1-to-r8-comment-on-c7edff98), [the sixth](#the-sixth-review-r1-to-r10-comment-on-596312f7) [the seventh](#the-seventh-review-r1-to-r6-comment-on-41aabfea-the-po-solver-now-in-main), and further down the eighth to the [nineteenth](#the-nineteenth-review-r1-to-r7-comment).

2026-12-29, on 91c53fe8: Codex's report in three comments on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81): [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8197472775), [2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8197475200), [3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8197477644).
The orchestrator session ran the scripts from it on the same version, and measured P2, P4 and P9 with [scripts of its own](scripts/). **No number of the surface or edge part is wrong.** Five small faults are left, sentences for the guide, and a known limit.

| | Finding | Measured here | What happens |
|---|---|---|---|
| P1 | A result written by a script with `units='m'` opens as inches | "Use these settings" leaves the box on inches: -46.79 instead of +17.02 dBsm, and Assembly gets no units. GRIM's own window writes the full names, so only results of scripts are concerned. As old as `main` | To be fixed: the full name in the record, and no old choice kept silently for an unknown name |
| P5 | A coating of exactly 0 ohm is not metal | It is raised to 0.038 ohm. Over a flat plate VV then reads 9.8, 13.0, 13.4 and 3.4 dB lower than bare metal at 0, 0.001, 0.01 and 0.1 degrees, 42 to 54 dB below the peak | Corrected in [UPD-240](../../../reviews/UPD-240/README.md): exactly 0 is metal |
| P6 | The marked run goes to Assembly although the plot leaves it out at the chosen frequency | Confirmed, against the guide (`PO_SOLVER.md`, line 59). As old as `main` | Corrected in UPD-240: the button follows what is drawn |
| P7 | One look with 100,000 frequencies on a coated body asks for 18.8 GB | Confirmed; 1.9 GB for 10,001 frequencies | Corrected in UPD-240: at most 500 frequencies at once |
| P3 | Two copies of GRIM that finish the same new file in the same moment: one result is lost, both say saved | Confirmed, very rare | Only if it is simple |
| P2 | Two meshes of the same body give different levels | It comes from the bounces, see below | A sentence in the guide |
| P4 | A frequency solved alone and in a sweep gives different levels | It comes from the bounces, see below | A sentence in the guide |
| P9 | A thin strip with round ends reads far too high in VV near its plane | Confirmed against GHOST's exact 2-D solution, see below | A case for the trial with thin wings that the owner has approved |
| P14 | The largest piece sizes in the guide are targets, not bounds | Right (`PO_SOLVER_METHOD.md`, lines 172 to 175 and 306 to 308) | A sentence in the guide |
| P8, P10, P12, P13 | Small radii in wavelengths; a look 1.5 micrometers off a plane; Cancel at 99%; a difference of 0.0002 | Known limits, or without effect | Nothing |
| P11 | The phase integral in C would make a run 1.4 to 2.2 times faster | Measured by the PO Solver session on whole runs: 1.7 times for spheres, 1.24 times for the example rocket | Approved by the owner on 2026-12-29; the PO Solver session builds it after the open corrections |

## P2 and P4: what the bounces add depends a little on the mesh

`po_same.py`, the example rocket given in another way, 180 azimuths at elevations 0, 10 and 20. Share of looks that move by more than 3 dB:

| Same rocket, but | 3 GHz, down to 30 dB below the peak | 3 GHz, 30 to 40 dB below | 5 GHz, down to 30 dB below | 5 GHz, 30 to 40 dB below |
|---|---|---|---|---|
| moved | 0% | 0% | 0% | 0% |
| turned by 33 degrees | 0% | 2% | 0% | 3% |
| every triangle cut in four | 2% | 7% | 5% | 8% |
| solved together with twice the frequency | 0% | 0% | 0% | 2% |
| triangles in another order | 0% | 0% | 0% | 0% |

In the middle they move by 0.02 to 0.5 dB. Without bounces, at 5 GHz, hardly any look within 40 dB of the peak moves by more than 3 dB when the rocket is moved, turned or cut in four (3.6 dB at most), and with a second frequency nothing changes at all.
So flat faces need no finer triangles for the surface and edge part, as the guide says; the rays between the parts are samples.

**Would finer samples help?** `po_tubes.py`, against tubes 4 times finer that also split twice as early:

| Example rocket as drawn | Tubes | Time | 3 GHz, elevation 10: median, over 3 dB | 5 GHz, elevation 0: median, over 3 dB |
|---|---|---|---|---|
| as in GRIM | 14,432 | 8 s | 0.16 dB, 0% | 0.51 dB, 3% |
| 2 times finer | 36,600 | 12 to 13 s | 0.12 dB, 0% | 0.43 dB, 4% |
| split twice as early | 14,432 | 8 to 9 s | 0.14 dB, 0% | 0.31 dB, 4% |
| 4 times finer | 103,872 | 29 to 30 s | 0.03 dB, 0% | 0.04 dB, 0% |

Looks down to 30 dB below the peak; from 30 to 40 dB below it, 3% and 15% are over 3 dB as in GRIM. Only the finest one settles, at about 4 times the time, and with every triangle cut in four up to 3% are still over 3 dB. Not worth it: the sampling stays.

## P9: a thin strip with round ends

[`strip_ends.py`](../../../reviews/PO_thin_edges/strip_ends.py): metal, 300 mm deep, 2 mm thick, half-round ends in 3 to 64 steps, less GHOST's exact 2-D solution, with the edge rule of UPD-212.

| | 1 GHz | 3 GHz | 10 GHz |
|---|---|---|---|
| VV, 0.25 to 1 degree off its plane | 50.8 | 32.5 | 14.8 dB too high |
| VV, 10 degrees off | 18.3 | 9.0 | -2 dB |
| VV, 15 degrees off | 11 | 1.5 | -2 dB |
| HH, at most | 0.3 | 0.8 | 1.8 dB off |

The level itself is low there: -55.7, -37.2 and -17.5 dB in its plane. In `main` HH is 27, 18 and 9 dB too low from 8 steps on. Exactly in the plane VV also depends on the number of steps, which the guide says already.
This is the return with the field across a thin part. The owner has approved a [trial of a remedy](../../../reviews/PO_thin_edges/README.md) on a finned rocket.

## The extended investigation ([4/4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8201169078)), also on 91c53fe8

| | Finding | Measured here | What happens |
|---|---|---|---|
| P-OPS11 | With the edge rule the tab refuses a mesh with a low step: "The mesh cannot be used. could not broadcast ..." | Confirmed, the most serious one: a 2 m rocket with a band 1 or 5 mm high was refused, a run itself worked. `main` was never concerned. The PO Solver session has corrected it already (`84794b75`): [`low_step_in_tab.py`](../../../reviews/UPD-212/low_step_in_tab.py) finds all four heights accepted | Corrected; goes in with UPD-235 |
| P-OPS2 | Blocks named "fin", "fin" and "fin (16)" end up with one name twice | Confirmed: read as "fin (16)", "fin (26)", "fin (16)", and a coating for one lands on both without a word | Corrected in [UPD-250](../../../reviews/UPD-250/README.md) |
| P-OPS1 | A shell triangle on half of a brick's side takes the whole side away | Confirmed, 6 to 12 dB too low, but GRIM warns of the hole. A shell on a whole side, or two on its halves, is right | Only if it is simple |
| P-OPS4 | "Assembly" also passes on a mesh that has changed under the same name since the run | Confirmed. Assembly says it with the build: "The body response was estimated from another mesh ..." | Nothing |
| P-OPS3, 6, 7 | P1, P3 and P6 above | | As above |
| P-OPS5, 8, 9, 10 | A file of the same size with its old time put back; savings of a few seconds and less in the background | Not repeated | Nothing |
| A5 | A coated run cut into slices of frequency moves weak VH by up to 24 dB, unless the slices group the band as before | Not repeated | A hint for the correction of P7 |

**Accuracy against full wave.** Codex wrote a full-wave solver of its own and solved small metal bodies, 0.64 m long: plain, with four fins (swept or straight), with two wings, with a recess in the side or a hollow rear. The orchestrator's own solver ([`mom.py`](../fifth_round/scripts/po/mom.py)), written before and independently, gives the same levels: 0.00 dB apart on the same triangles, and with a coarser mesh 0.1 dB in the middle and 1.9 dB at most at 3 GHz, where its levels had settled.
Neither solver is part of GRIM. [`family.py`](scripts/family.py) with the present candidate, VV and HH, 18 azimuths at 4 elevations, five bodies:

| | 1 GHz (2 wavelengths long) | 3 GHz (6 wavelengths) |
|---|---|---|
| PO alone, looks within 3 dB | 37% | 55% |
| with "Solve the round body with GHOST" | 47% | 64% |
| four fins -> two wings: looks that change by more than 3 dB, and how many of them PO moves the other way | 74, 31 of them; with the check box 15 | 76, 21; with the check box 16 |
| only the fins' shape changes: same | too few | 61, 8; with the check box 3 |

So these bodies are as far off as the longer rockets of earlier checks (42 and 46%). **What is new: when two designs are compared, PO can get the direction of a change wrong**, in about one look in five when wings take the place of fins, even with the check box, and seldom when only the fins' shape changes. That is a limit of the method.

## The cause of P2: bounces on flat fins with shallow bevels

[Found by the PO Solver session](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8202919313). The bounces treated a flat face beside a shallow crease, below 10 degrees, as part of a curved skin. The example rocket's fins are flat plates whose front and rear are beveled by 7 to 11 degrees, so their bounces went the wrong way. Since [UPD-256](../../../reviews/UPD-256/README.md) flat faces stay flat.

I checked it with a calculation of my own, not part of GRIM: the double reflection between two beveled metal fins at a right angle, in closed form ([`two_fins.py`](scripts/two_fins.py)). 300 mm chord and span, looks within 40 dB of the peak, VV; HH is nearly the same.

| Elevation 15 degrees | Before, middle of the errors | Before, over 3 dB | Since UPD-256 |
|---|---|---|---|
| 3 GHz, bevel 6.8 degrees | 2.1 dB | 9% | 0.04 dB, 0% |
| 5 GHz, bevel 6.8 degrees | **6.5 dB** | **97%** | 0.04 dB, 0% |
| 5 GHz, bevel 4 degrees | 9.8 dB | 100% | 0.06 dB, 0% |
| 5 GHz, bevel 9.5 degrees | 2.9 dB | 43% | 0.04 dB, 0% |
| 5 GHz, bevel 0.8 degrees | 17.5 dB | 100% | the same: the change counts creases from 1 degree on |

- **Curved skin stays right** ([`smooth_same.py`](scripts/smooth_same.py), [`two_wings.py`](scripts/two_wings.py)). Tubes, cones, flares and spheres keep their normals exactly. 4 of 12 regular ogives change by up to 6 degrees, on at most 6% of their triangles. Thin airfoils with evenly spaced points don't, but the error of the return between two airfoil fins stays the same within 0.06 dB in the middle.
- **It makes the result steadier, not closer to full wave.** The session: with another mesh of the same rocket 2, 5 and 10% of the looks move by more than 3 dB at 3, 5 and 10 GHz, before 12, 17 and 30%. Against full wave about as many looks as before are within 3 dB. Codex found the same: 156 instead of 152 of 280 looks off.

## The follow-up, F1 to F8 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8202425751))

| | Finding | Judgment |
|---|---|---|
| F1, F3 | Example rocket at 1 GHz, elevation 0, against Codex's own full wave: PO misses 3 dB on 489 of 718 samples, with "Solve the round body with GHOST" on 418 | A limit of PO |
| F5 | A run with several frequencies gives other bounces at the lower ones, because the highest decides how finely the ray tubes split | Confirmed with [`one_or_many.py`](scripts/one_or_many.py): the example rocket at 1, 3 and 5 GHz, alone or together with 10 GHz: 0, 1 and 3 of 160 levels move by more than 3 dB, at most 5.9 dB. Corrected in [UPD-257](../../../reviews/UPD-257/README.md) |
| F6 | The same rocket turned, moved or cut into other triangles: 21 to 89 of 378 samples move by more than 3 dB, mostly weak ones and nulls of VH | The bounces, see above |
| F7 | Exactly 0 ohm; one impedance for all angles; coarse impedance tables | The first is corrected in UPD-240, the second a limit of the input. GRIM reads a coating's file in straight lines between its rows: up to 0.05 dB off for rows 0.1 GHz apart, 0.3 dB for 0.25 GHz, 1.3 dB for 0.5 GHz, 4.9 dB for 1 GHz ([`knots.py`](scripts/knots.py)). A sentence for the guide |
| F2, F4, F8 | Its reference solver, faster full-wave runs, a script to compare | Nothing for GRIM |

What Codex found later stands on [the page of its second round](../codex_second_round/README.md). Its fourth and fifth PO reviews came after that:

## The fourth review, R1 to R7 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207474637), on c7edff98)

| | Finding | Judgment |
|---|---|---|
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207235178), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207317272) | Touching solids: a further frequency in the run changes which joints count as edges, and how finely an edge is cut. Single looks of its test bodies move by up to 6.3 dB | Confirmed with its two remedies and with my own bodies ([`several_in_one.py`](../../../reviews/UPD-235/several_in_one.py)): 21 of 153 changed. The session corrected both in its own way (5adcd264): now 0 of 74 |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207160368) | A step just below or just above a tenth of a wavelength: 1 micrometer more moves the return by up to 12 dB, and full wave by nothing | A limit of the rule, in one solid too. A soft limit takes the jump away but brings no more looks within 3 dB: measured on 107 random rockets, see [How much of an edge is a low step?](../../../reviews/UPD-261/README.md#how-much-of-an-edge-is-a-low-step) |
| R2, R4, R6, R7 | Its own solver that couples GHOST's round body with thin fins agrees with full wave within 0.5 dB on bodies 40 to 60 mm long at 3 and 5 GHz | An experiment outside GRIM, nothing to take over now |

## The fifth review, R1 to R8 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8210048264), on c7edff98)

Two faults, both confirmed on `main` with [`slot_and_lip.py`](scripts/slot_and_lip.py). Both are corrected in [UPD-261](../../../reviews/UPD-261/README.md), in `main` since 2026-12-30. The PO Solver session has [judged the other findings](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8211179756) in the same way as I do.

| | Finding | Judgment |
|---|---|---|
| [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209877609) | A ray that gets through a slot at one height counts as free at every greater height, so another frequency in the run changes the result | **A fault.** With a 2 mm slot 30 of 144 levels differ at 3.4 GHz, one by 7.2 dB, 60 dB below the peak. With each height looked at by itself, none. That is the remedy |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209750764) | A layer thinner than the gaps between the places where GRIM looks for the other solid isn't found, and neither is a step just below the limit | **A fault.** A rim 7.4 mm above a layer 1 mm thick, at 2.8 GHz: it counts as an edge over all of its 130 mm, and not at all if the same body is one solid. 5 of 144 levels are more than 3 dB apart, half of them more than 0.8 dB. Remedy: rays along the face; one isn't enough, see R2 of the sixth review |
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209775714) | A step 1 micrometer higher moves the return by 15 dB, and full wave by nothing | The price of a rule with a limit, as in R3 of the fourth review |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209826400) | On small bodies with fins, "Solve the round body with GHOST" brings 333 levels within 3 dB and takes 366 out | A limit of PO. About half of the looks miss 3 dB on such bodies |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209804463), [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209940423), [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209835058), [R8](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8209994989) | Its own solver for thin fins on GHOST's round body | An experiment outside GRIM, nothing to take over now |

**A third, tiny one, found while I checked UPD-257:** the partner of an edge across a step is the nearest one that the search has found. With a lower frequency in the run the search goes farther and can find a nearer one. At most 0.01 dB. Corrected with the two faults.

## The sixth review, R1 to R10 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213881194), on 596312f7)

No new fault. **But R2 corrects a remedy of mine:** one ray along the face, my answer to R3 of the fifth review, isn't enough.

| | Finding | Judgment |
|---|---|---|
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213518448) | A ray right outside the face passes under a solid that stands off by less than the play GRIM allows. Of 212 contacts the search in `main` misses 187, such a ray 95, and a ray with a check of the gap along its way none | **Right.** I checked it on 480 random blocks with shelves of another solid beside a rim, see below. The search in [UPD-261](../../../reviews/UPD-261/README.md) finds them all |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213464959) | With another frequency in the run, a body with a slot gives another level, by up to 5.3 dB at 33 dB below the peak | The fault of R5 above on new bodies, with the same remedy: each height by itself. Between two heights it corrects a run with one frequency too, by less than 3 dB in its cases. Not repeated on these bodies |
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213653329) | Turning body and radar together moves 41 of 840 levels by more than 3 dB, mirroring the body 12 | Sampling, not a fault, see below. All 31 wrong radii of its second review are right now |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213504035), [R10](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213643193) | The updates that are now UPD-256 to 258 | As in my reviews of [UPD-256](../../../reviews/UPD-256/README.md), [257](../../../reviews/UPD-257/README.md) and [258](../../../reviews/UPD-258/README.md): the second reflection is right, the sum is no closer to full wave, a frequency no longer depends on the others, and the compiled part changes no level. Coated bodies gain less time from it |
| [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213689767), [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213561715), [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213846449) | Its own solver, which couples thin fins with GHOST's round body | An experiment outside GRIM. It is within 0.5 dB of whole-body full wave on two bodies 240 mm long. On a rocket of 96 × 8 in it doesn't settle yet at 5 and 10 GHz |
| [R8](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213776700) | Which of two fins, their tips 1 to 3 mm apart, returns more? PO alone is right in 66% of the looks, with the check box in 60% | A limit of PO. The levels differ by less than 0.5 dB there |
| [R9](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213592720) | PO misses 3 dB in 2,887 of 5,768 looks at a measured metal almond | A limit of PO, half of the looks as on other bodies |

**R2: how many of 480 random blocks get a wrong rim** ([`joint_search.py`](scripts/joint_search.py), three seeds, 120 blocks of each kind):

| Beside the rim, another solid | Before UPD-261 | One ray | Two rays | Codex's ray and strip |
| --- | --- | --- | --- | --- |
| touches the face | 28 | 0 | 0 | 0 |
| stands off by less than the play | 31 | 86 | 0 | 0 |
| the same, and a deeper one touches | 6 | 48 | 0 | 0 |
| stands off by more than the play | 0 | 0 | 0 | 0 |

The second ray runs as far off the face as the play reaches. Then the gap has to be measured right behind the place it hits. The play is a thousandth of the body's length, so this is about solids that almost touch.

**R4: how far are GRIM's rays from much finer ones?** Case 1057 at 5 GHz (161° around, 13° up, VV) runs to the same level in all poses once the rays are finer: mirrored it is 5.50 dB lower as sampled now, and 0.05, 0.41 and 0.03 dB lower with 2, 4 and 8 times finer rays ([`turned_and_mirrored.py`](scripts/turned_and_mirrored.py)). To see how common this is, I compared fifteen of its finned bodies at 5 GHz (4,320 levels) and nine at 10 GHz (2,592) with six times finer rays ([`sampling.py`](scripts/sampling.py), all bounces, azimuth every 5°, elevation 0 and 20°). Share of the levels that are more than 3 dB off, by depth below the peak, and in brackets the median error:

| | CPU time | 0 to 10 dB | 10 to 20 dB | 20 to 30 dB | 30 to 40 dB | 40 to 60 dB |
| --- | --- | --- | --- | --- | --- | --- |
| 5 GHz, as in GRIM | 75 s | 0 (0.09 dB) | 0.5% (0.11) | 0.6% (0.29) | 4.6% (0.60) | 27.7% (1.65) |
| bounced rays twice as fine | 144 s | 0 (0.06) | 0 (0.07) | 0.4% (0.21) | 2.0% (0.44) | 19.4% (1.42) |
| all rays twice as fine | 175 s | 0 (0.05) | 0 (0.06) | 0.4% (0.15) | 1.8% (0.35) | 12.6% (0.99) |
| 10 GHz, as in GRIM | 43 s | 0 (0.06) | 0 (0.12) | 1.2% (0.28) | 9.0% (0.76) | 33.3% (1.85) |
| bounced rays twice as fine | 82 s | 0 (0.05) | 0 (0.11) | 0.4% (0.24) | 5.2% (0.63) | 26.6% (1.63) |
| all rays twice as fine | 103 s | 0 (0.05) | 0 (0.07) | 0 (0.20) | 3.8% (0.48) | 20.0% (1.23) |

Within 30 dB of the peak 0.6% of all levels are more than 3 dB off. Rays twice as fine double the run time and move weak levels only, so GRIM should stay as it is.

## The seventh review, R1 to R6 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218331683), on 41aabfea)

**Corrected since then:** [UPD-263 and UPD-265](../../../reviews/UPD-263/README.md) correct everything below that concerns joints of solids. "`main`" in this section is the version before them.

**[UPD-261](../../../reviews/UPD-261/README.md) and [262](../../../reviews/UPD-262/README.md) hold. R2 and R3 are right, but matter little.** While checking R2 I found **two faults of `main` that matter more**: a flare drawn as a solid of its own that begins a little inside the tube's rear edge gets an edge that isn't one, and a steep nose cone drawn as a solid of its own loses its edge if there is a small gap at the joint. Both are gaps in UPD-235's rule for joints, and older versions are no better there. Codex hadn't seen them, and my review of UPD-235 missed them.

| | Finding | Judgment |
|---|---|---|
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218016678) | Very thin parts at a joint are still missed, or taken for the wrong part, in 111 of 198 new cases | **Right.** It takes a part thinner than about a 16,000th of the body's length (0.15 mm on 2.5 m), or a thin one that begins within a 4,000th of it (0.6 mm) of the edge. Its remedy works, with additions, see below |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218117544) | GRIM splits a ray tube by the bend of two of its three sides, so a body and its mirror image can differ | **Right in principle.** The remedy costs no time and helps weak levels only, see below |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8217915310) | With other frequencies in the run nothing shifts anymore: all 354 old cases are gone, none of 12,960 new ones appeared. Only a coating of exactly 0 ohm at one frequency still moves the others, by up to 0.044 dB | Nothing to do. Those 0.044 dB lie 51 dB below the peak |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218297346) | Its three changes together pass 11 of its 15 tests. Five of GRIM's own tests fail in its run | The changes don't disturb each other. The five fail only when an earlier test has left GHOST's processes open, which the program that starts the tests must allow. With `python -m unittest`, as in the runs here, they pass |
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8217808300), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8218284096) | Its own solver for thin fins on GHOST's round body, now for a rocket of 96 × 8 in. PO misses 3 dB in 152 of 224 looks at 3 GHz and in 172 at 5 GHz, with "Solve the round body with GHOST" in 140 and 108 | A limit of PO. The solver is an experiment outside GRIM |

### The flare: an edge where there is none

A ledge lower than about 0.07 to 0.1 wavelengths is no edge for GRIM. Between two touching solids that needs the skin behind the ledge. `main` looks for it only within 60 degrees of the direction halfway between the ledge and the wall before it. Skin that leans outward over the ledge by more than 15 degrees isn't found, and the ledge counts as a whole edge.

On a tube of 2 m at 3 GHz ([`flare_range.py`](../../../reviews/UPD-261/flare_range.py)) that concerns these half angles of the flare:

| The flare begins | Wrong for half angles of |
|---|---|
| 1, 2 or 4 mm inside the tube's edge | 16 to 30, 16 to 35 or 16 to 50 degrees |
| 1 to 6 mm outside of it | 35 degrees and more |
| flush, or off by less than a 4,000th of the body's length | none |

**In dB, two solids against one** ([`corner_levels.py`](../../../reviews/UPD-261/corner_levels.py), flare of 20 degrees that begins 2 mm inside, PO alone, 1 and 3 GHz, elevation 0, 10 and 20 degrees). Levels more than 3 dB apart, and the largest difference, by depth below the peak:

| | 0 to 10 dB | 10 to 20 dB | 20 to 30 dB | 30 to 40 dB |
|---|---|---|---|---|
| `main` | 0 of 234, 0.5 dB | 0 of 846, 1.8 dB | 44 of 1,813, 4.3 dB | 233 of 1,266, **20.9 dB** |
| Trial | 0, 0.0 dB | 0, 0.2 dB | 0, 1.0 dB | 0, 1.2 dB |

Two thirds of them lie within 60 degrees of the nose.

**Against GHOST's exact solution** ([`flare_levels.py`](../../../reviews/UPD-261/flare_levels.py), the same body, elevation 0), looks within 3 dB for one solid / two solids in `main` / two solids in the trial:

| | 0 to 30 degrees off the nose | 30 to 60 | 60 to 120 | 120 to 180 |
|---|---|---|---|---|
| 1 GHz, VV | 34 / 15 / 36% | 92 / 85 / 92% | 75 / 69 / 76% | 80 / 80 / 82% |
| 1 GHz, HH | 48 / 54 / 48% | 59 / 50 / 59% | 70 / 77 / 70% | 85 / 79 / 85% |
| 3 GHz, VV | 36 / 29 / 33% | 88 / 70 / 88% | 92 / 86 / 91% | 91 / 90 / 92% |
| 3 GHz, HH | 33 / 28 / 30% | 93 / 87 / 93% | 92 / 86 / 92% | 98 / 82 / 98% |

So the one solid is the one that is right, and in 13 of 16 sectors it is nearer to the exact solution. For the two solids the version before UPD-235 gives the same percentages as `main`: that update left such a flare as it was.

**In older versions:** start the flare flush with the tube's edge, or draw both as one solid, or check "Solve the round body with GHOST", which is then right within 0.1 dB for this body ([`box_on_ledge.py`](../../../reviews/UPD-261/box_on_ledge.py)). Nose cones of 20 and 40 degrees with such a ledge at their base are right in `main` too.

### Steep corners at a joint: half an edge, or none

Where the outside turns by 32 to 59 degrees right at the joint of two solids, `main` can lose part of the edge or all of it. The check whether the other face goes on flush takes skin that turns away by up to 60 degrees for flush. That is UPD-235's rule too.

**A nose cone of 32 to 59 degrees per side, drawn as a solid of its own with a gap in front of the tube.** On a rocket 2 m long and 0.2 m across ([`cone_gaps.py`](../../../reviews/UPD-261/cone_gaps.py)):

| Mesh | Touching | Gap up to 1.1 mm | 1.3 mm | 1.5 mm | 1.7 to 2 mm |
|---|---|---|---|---|---|
| 24 or 36 sides | right | right | right | right | right |
| 48 sides | right | right | right | right | no edge |
| 72 or 120 sides | right | right | no edge | no edge | no edge |
| 180 sides | right | right up to 0.9 mm | no edge | no edge | no edge |
| A cone with a flat front, drawn in one row of triangles | right | half the edge | half | half | half |

2 mm, a 1,000th of the length, is the largest gap that counts as closed. Beyond it both rims count, as they should.

In dB with a gap of 1.8 mm (cones of 34, 45 and 58 degrees, 72 sides, PO alone, 1 and 3 GHz, VV and HH, elevation 0), against one solid with the same outside ([`cone_with_gap.py`](../../../reviews/UPD-261/cone_with_gap.py)). Levels more than 3 dB apart, and the largest difference, by depth below the peak:

| | 0 to 10 dB | 10 to 20 dB | 20 to 30 dB | 30 to 40 dB |
|---|---|---|---|---|
| Before UPD-235 | 0 of 109, 0.6 dB | 0 of 815, 3.0 dB | 318 of 1,905, 20.5 dB | 431 of 1,268, 26.4 dB |
| `main` | 0, 0.2 dB | 0, 2.5 dB | 66, 15.6 dB | 108, **26.7 dB** |
| Trial | 0, 0.0 dB | 0, 0.1 dB | 0, 2.3 dB | 2, 7.4 dB |

So UPD-235 has helped such cones: before it both rims counted at any gap. What it lacks is the last step.

**Random round bodies** of two or three solids, cut straight or at a slant ([`slanted_rings.py`](../../../reviews/UPD-261/slanted_rings.py), seeds 1 and 2): where the outside turns by more than 31 degrees, `main` loses more than a tenth of the edge at 33 of 52 joints with a gap or a small sideways offset, and at none of the 31 that touch. In the trial 2 of the 52 differ, both because the one solid itself leaves out a part.

**Flat skin**, as at the foot of a pyramid nose on a square body: half the edge, also where the solids touch ([`angle_at_joint.py`](../../../reviews/UPD-261/angle_at_joint.py), [`play_at_corner.py`](../../../reviews/UPD-261/play_at_corner.py)). In dB that is small: of 5,716 levels of two such bodies one is 3.6 dB off and all others at most 1.8 dB.

**In older versions:** let the solids touch, or draw them as one, or check "Solve the round body with GHOST". For the cone of 45 degrees with a gap of 1.8 mm the result is then within 2.1 dB of the exact solution without the gap, at every look within 40 dB of the peak ([`box_on_ledge.py`](../../../reviews/UPD-261/box_on_ledge.py)).

### Solids that go into each other: no edge at a corner

A nose cone or a boat tail, drawn as a solid of its own, whose end lies a little inside the tube instead of touching it: `main` counts no edge at the joint, although the outside turns there by 15 to 60 degrees. UPD-235's rule leaves out a joint if the skin goes on over it, as that of a pipe does. Here it goes on too, but inside the tube, where the outside doesn't see it.

I found it with random rockets drawn as several solids ([`rockets_in_solids.py`](../../../reviews/UPD-261/rockets_in_solids.py)), not in Codex's review. On a body 1.8 m long and 0.2 m across, 3 GHz ([`into_each_other.py`](../../../reviews/UPD-261/into_each_other.py)):

| | Half of the edge is gone from | All of it from |
|---|---|---|
| Nose cone of 60 degrees per side | 0.1 mm | 0.3 mm |
| Nose cone or boat tail of 45 degrees | 0.1 mm | 0.5 mm |
| Nose cone or boat tail of 30 degrees | 0.5 mm | 0.8 mm |
| Boat tail of 20 degrees | | 0.5 mm |
| Nose cone of 15 degrees | | 0.8 mm |

The deeper one solid goes into the other, the higher is the step that is left between the two rims. From about a tenth of a wavelength on, that step counts as an edge by itself, and the joint is right again: at 3 GHz from 12 to 20 mm for a cone of 45 degrees, from 40 mm for one of 15 degrees.

In dB, PO alone, 1 and 3 GHz, VV and HH, elevation 0: nose cones of 15 to 60 degrees and boat tails of 10 to 45 degrees, 1, 5, 10 and 20 mm inside. Levels more than 3 dB from GHOST's exact solution, for the same outside drawn as one solid / as two:

| Depth below the peak | 0 to 10 dB | 10 to 20 dB | 20 to 30 dB | 30 to 40 dB | All, within 3 dB |
|---|---|---|---|---|---|
| `main` | 24 / 24 of 670 | 1,274 / 1,305 of 5,558 | 2,510 / 2,509 of 9,673 | 1,765 / 1,904 of 6,231 | 74.8 / 74.1% |
| Trial | 24 / 24 | 1,274 / 1,247 | 2,510 / 2,521 | 1,765 / 1,833 | 74.8 / 74.6% |
| Two solids less one, at most: `main` / trial | 0.3 / 0.1 dB | 4.0 / 3.9 dB | 18.5 / 17.1 dB | **31.6** / 21.3 dB | |

It costs most with steep cones: 60 degrees, 1 or 5 mm inside, 77% of the levels within 3 dB as one solid, 74 and 71% as two, and 76 and 75% with the trial. (The trial and the one solid still differ in single weak levels. The one solid shares the edge between the two rims by a rule of its own; both ways are equally good, see below.)

**60 random rockets** of two to four solids that touch, have a gap, go into each other or sit a little sideways, 43,121 levels within 40 dB of the peak at 1 and 3 GHz: within 3 dB of the exact solution are 74.2% as one solid, and as several 73.6% with `main`, 73.7% with the trial below, 74.0% with this remedy added.

**A steep cone that is cut off, with a blunter tip of its own on top**, has the same fault if the tip's base is a little wider or narrower than the cut. Cones of 35 to 60 degrees per side with tips of 60 to 80 degrees, the base 0.1 to 1 mm wider or narrower ([`blunt_tip.py`](../../../reviews/UPD-261/blunt_tip.py)), 45 joints: `main` loses the edge or half of it in 35, the session's commit `1790bfb6` in 25, and with the remedy below 4 are left. If both are equally wide, all are right. Blunt caps on a tube are right in every version. It costs little: in 16 such bodies at 1 and 3 GHz the two solids and the one solid are at most 0.5 dB apart within 20 dB of the peak, and at most 5 of about 700 levels per body are more than 3 dB apart.

**The remedy tried** ([`into_trial.diff`](into_trial.diff), on top of `joints_trial.diff`): such a skin counts as going on only if no solid holds it there. The joint is then one whole edge at every depth from 0 to 40 mm, and flares keep none. It changes corners only. For the seam between two coatings see [UPD-235's page](../../../reviews/UPD-235/README.md#what-stays).

**A nose cone or boat tail with a shoulder that plugs into a hollow tube**, the usual form in CAD, is right in `main`: 108 joints with walls of 1 to 10 mm, cones of 8 to 60 degrees, a loose or a tight fit and a gap of 0 or 1 mm all count the edge of the one solid ([`plugged_nose.py`](../../../reviews/UPD-261/plugged_nose.py)). Only with a gap of 1.7 mm do cones and tails of 45 degrees and more lose it, which is the fault above.

**In older versions** the same three ways help: let the rims of the solids meet, draw them as one solid, or check "Solve the round body with GHOST". GRIM refuses that check box for some boat tails and steep cones that go more than about 3 mm into the tube ([details](../../../reviews/UPD-216/README.md#found-on-2026-12-30-some-solids-drawn-through-each-other-are-refused)).

### Very thin parts (R2)

A sleeve 0.6 mm thick on a rocket of 3 m, 2 GHz ([`thin_ring_levels.py`](../../../reviews/UPD-261/thin_ring_levels.py)). Levels of 362 that are more than 3 dB from the one solid, and the largest difference:

| The sleeve ends before the tube's rear edge by | 0 | 0.3 mm | 0.6 mm | 0.8 mm | 1.2 mm | 1.8 mm |
|---|---|---|---|---|---|---|
| `main` | 0, 0.3 dB | 15, 10.0 dB | 98, 18.1 dB | 98, 16.4 dB | 1, 3.1 dB | 1, 4.7 dB |
| Trial | 0, 0.3 dB | 0, 1.8 dB | 0, 0.4 dB | 0, 2.2 dB | 1, 3.1 dB | 1, 4.7 dB |

This is the weakness that [UPD-261's page](../../../reviews/UPD-261/README.md#what-stays-a-very-thin-ring-just-before-the-rim) names as one that stays. It doesn't have to.

### One trial for all three

[`joints_trial.diff`](joints_trial.diff) changes `joints.py` only. It holds Codex's four changes for thin parts, and:

1. If no skin is found behind a ledge in the usual direction, a second look along the ledge finds skin that leans over it.
2. Flush is only what faces the same way within 30 degrees. This one line alone corrects the steep corners.
3. Across a step an edge pairs only with one that turns the skin, not with the inner edge of a thin ring.
4. An edge counts half only if another solid has the other half. If none has any, it counts whole, and if one has it all, not at all.
5. No edge is made with skin that a solid covers as well.

| Check | `main` | Trial |
|---|---|---|
| Random stacks of flat-sided solids, sides of joints that differ from the one solid ([`stacked_prisms.py`](../../../reviews/UPD-261/stacked_prisms.py), seeds 1 to 3) | 28 of 553 | 0 |
| The same with joints cut at a slant of up to 60 degrees ([`slanted_joints.py`](../../../reviews/UPD-261/slanted_joints.py), seeds 1 and 2) | 15 of 692 | 0 |
| Random round bodies, stretches of rings at joints ([`slanted_rings.py`](../../../reviews/UPD-261/slanted_rings.py), seeds 1 and 2) | 33 of 185 | 2 |
| Random ledges under skin that leans over them by 15 to 51 degrees ([`ledges_random.py`](../../../reviews/UPD-261/ledges_random.py), seeds 1 and 2) | 43 of 78 | 6 |
| Random rockets with steps and rings, other edges than the one solid ([`edges_random.py`](../../../reviews/UPD-235/edges_random.py), seeds 21 and 22) | 26 of 599 | 17 |
| Thin shelves beside a rim ([`joint_search.py`](scripts/joint_search.py) with `thin`, seeds 5 and 7) | 69 of 400 | 0 |
| Thin rings near the rear edge, edge off by more than a fifth ([`thin_rings_random.py`](../../../reviews/UPD-261/thin_rings_random.py), seeds 1 and 2) | 31 of 400 | 4 |
| A layer of 0.2 mm on 2 m, flush with the rear face ([`thin_layers.py`](../../../reviews/UPD-235/thin_layers.py)) | -4.4 dB | 0.0 dB |
| All 35 checks of joints and of bodies of several solids in [`po_solver_all.py`](../../../checks/po_solver_all.py) | | none worse |
| Time to find the edges of a rocket of four solids with 112,320 triangles, 0.3 and 0.1 GHz ([`search_time.py`](../../../reviews/UPD-261/search_time.py)) | 4.2 and 11.4 s | 4.2 and 11.2 s |
| `test_assembly_mesh` and `test_assembly_round_body` | | 107 pass |

The six ledges that are left are corners that turn by 11 to 26 degrees. There the one solid shares the edge between ledge and corner by a rule of its own. Compared on 54 random rockets with GHOST's exact solution, both ways are equally good ([`corner_ledges_random.py`](../../../reviews/UPD-261/corner_ledges_random.py)): looks within 3 dB for one / two solids 42 / 43, 82 / 83, 86 / 86 and 60 / 60% in VV by the four sectors above, and 35 / 32, 62 / 60, 91 / 91 and 91 / 89% in HH.

[`into_trial.diff`](into_trial.diff) goes on top of it and corrects the corners of solids that go into each other:

| Check | `main` | Both trials |
|---|---|---|
| Nose cones of 15 to 60 degrees and boat tails of 20 to 45 degrees that go 0.1 to 40 mm into a tube, 1.8 m long, 3 GHz ([`into_each_other.py`](../../../reviews/UPD-261/into_each_other.py)) | the edge is gone from 0.3 to 0.8 mm on, until the step between the rims is about a tenth of a wavelength high | the whole edge at every depth |
| Boat tail of 10 degrees and flares of 15 to 45 degrees, the same depths | no edge, as it should be | the same |
| 60 random rockets with joints of every kind against GHOST's exact solution, 1 and 3 GHz, 43,121 levels ([`rockets_in_solids.py`](../../../reviews/UPD-261/rockets_in_solids.py), seed 1), within 3 dB | 73.6%, drawn as one solid 74.2% | 74.0% |
| 32 checks of joints and of bodies of several solids in [`po_solver_all.py`](../../../checks/po_solver_all.py) | | none worse |

The eight of these random rockets that differ most from the one solid within 20 dB of the peak all do so at 1 GHz, 14 to 19 dB below the peak, where PO itself has a deep minimum: the one solid is 8 to 38 dB off the exact solution there as well.

### The third side of a ray tube (R3)

[`third_side.diff`](third_side.diff), measured with [`third_side.py`](scripts/third_side.py) on Codex's finned bodies with all bounces: fifteen at 5 GHz, seven at 10 GHz. Levels more than 3 dB off:

| | Within 30 dB of the peak | 30 to 40 dB below | 40 to 60 dB below | CPU time |
|---|---|---|---|---|
| 5 GHz, against four times finer rays, two sides → three | 16 → 15 of 2,530 | 59 → 52 of 1,426 | 102 → 100 of 356 | 67.7 → 69.6 s |
| 10 GHz | 2 → 1 of 685 | 64 → 63 of 735 | 155 → 153 of 568 | 35.4 → 35.7 s |

A body and its mirror image differ by more than 3 dB in 32 → 19 of 1,801 levels that lie 30 to 60 dB below the peak at 5 GHz, and in 80 → 45 of 1,313 at 10 GHz. Nearer to the peak none does, before or after. Turning body and radar together changes as much as before. So it is a small gain at no cost.

### Also looked at

A joint counts as closed up to a gap of a thousandth of the body's length, at every frequency. I wondered whether that limit should grow with the wavelength. It shouldn't: for a groove around a round body, 0.3 or 0.6 wavelengths deep and 0.02 to 0.4 wide, counting its edges is nearer to the exact solution than leaving them out ([`feature_alone.py`](../../../reviews/UPD-261/feature_alone.py)).

## The eighth review, R1 to R8 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230699944), on 1790bfb6 and 153e3a44, which are UPD-263 and 265)

**It confirms both updates, and nothing in it asks for another change in GRIM.** The other parts measure limits of PO, most of them against a coupled solver that Codex built outside GRIM.

| | Finding | Judgment |
|---|---|---|
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230219396) | All 111 thin contacts are right with UPD-263, and all 72 slanted joints with UPD-265. A cone that goes 3 mm into a small tube is 11 levels of 288 worse with UPD-265 than before it | Keep both. That one cone is [the one solid's own rule for low steps](../../../reviews/UPD-263/README.md#codexs-check-of-the-same-two-commits) |
| [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230290961) | GHOST's round bodies with real layers agree with the exact series for spheres within 0.089 dB, in 12 cases. The same coating as one impedance, worked out for a flat stack, is more than 3 dB off in 4 of the 12, up to 7.3 dB, on a sphere of 18 mm radius | It supports [UPD-264](../../../reviews/UPD-264/README.md). An impedance for a flat stack is known to fail on small radii: draw the layers there |
| R5, second part | Solids with coated disks 0.3 to 0.9 mm thick between them against the same outside as one mesh: 167 of 1,296 levels more than 3 dB apart | The limit for thin disks with a coating of their own that UPD-263 names. Codex's trial gains four levels against the exact solution and loses ten, so it isn't worth building |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230241963) | Trials that make a body and its turned or mirrored self give the same clear 51 and 15 of 66 differences, all at least 30 dB below the peak, and bring others | Not worth it |
| [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230657868) | Which of two similar designs returns more? Four spans of the same fins on a body of 240 mm at 3 GHz: of 1,525 single looks that its reference can decide, PO has 78% right and "Solve the round body with GHOST" 84%. A large predicted change is no surer: of 64 changes of 3 dB or more PO has 36 right | A limit of PO, and worth knowing before a design is chosen by single looks. Averages over 30 degrees are little better: 84 and 91% |
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230483549), [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230408795), [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230545760), [R8](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8230492702) | A solver that joins GHOST's round body to a mesh of the fins and the skin around them, so that currents flow from one to the other. On a second rocket of 96 × 8 in at 5 GHz it is within 3 dB of its own finest mesh in all 348 looks that settle; PO misses 138, with the check box 104. It takes 23 CPU seconds and 603 MiB instead of 5.9 seconds and 199 MiB. At 10 GHz its oblique looks don't settle, even with 3.7 GB | An experiment outside GRIM, for metal and, at full size, for four equal fins. Its finest mesh shares its assumptions, so the absolute error isn't known. Building it into GRIM would be something new, so that is the owner's decision |

## The ninth review, R1 to R6 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231807885), on 153e3a44, which is UPD-265)

**It is about Codex's own solver outside GRIM, the one of R2 to R4 above, and asks for no change in GRIM.** What it adds: that solver now agrees with a second one that shares no code with it.

| | Finding | Judgment |
|---|---|---|
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231292673), [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231497966), refined [here](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231383468) and [here](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231670465) | Two rockets of 96 × 8 in with four fins, bare metal, 3 and 5 GHz, elevations -60, 0 and 60. The second solver is a full-wave solution of the whole skin with four-sided panels; its own meshes agree within 0.5 dB in 1,692 of 1,728 looks. Against it PO alone is more than 3 dB off in 796 of these looks, with "Solve the round body with GHOST" in 632, the solver that joins GHOST's round body to the fins in none | The question that the eighth review left open, whether that solver only agrees with itself, is answered for these two bodies. Codex wrote both, both assume perfect metal, and nothing was measured |
| [Its check](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231170075) | The second solver is within 0.022 dB of the exact answer for a sphere | A sound reference |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231387772) | Taking the round body alone from GHOST in addition helps one look and harms others | Not worth it |
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231339215), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231642883), [its follow-up](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231777391) | At 10 GHz neither solver settles for looks from 60 degrees above or below: other meshes of the same body differ by 4 to 27 dB | No reference there yet, for PO either. From the side all agree within 0.5 dB, and there PO is within 3 dB too |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8231722463) | Which of the two rockets returns more? At 5 GHz, of 408 single looks that the reference can decide, PO has 296 right, the check box 304, the joined solver 404 | It confirms the limit that R7 of the eighth review named |

The time it takes, per frequency and beside PO's 3 to 6 CPU seconds: 17 to 35 seconds and 300 to 400 MiB more for the coarser of its two meshes. For metal, four equal fins and up to 5 GHz it is the first way seen so far that keeps finned rockets within 3 dB. Whether GRIM gets something like it is the owner's decision.

## The tenth review, R1 to R7 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233967045))

**Again about Codex's own solver outside GRIM, the one of the eighth and ninth reviews. It asks for no change in GRIM.**

| | Finding | What it means |
|---|---|---|
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233724149) | A faster way to join the round body and the fins: 281 to 180 CPU seconds for four runs at 3 and 5 GHz, every level the same to 1e-8 dB | Should the owner want such a solver in GRIM, about a third less time |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233699336) | At 5 GHz the finer of its two meshes is within 2.9 dB of each of six solutions of the whole skin, also in the looks left out before. The coarser one is 3.5 to 4.1 dB low in one weak VV look, 21 dB below the peak | The coarser mesh is not quite within 3 dB everywhere |
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233607447) | What is left between the two solvers comes from the change that the fins make, not from the bare body. Taking the bare body from GHOST instead brings no look within 3 dB, and turns the order of the two designs around in one close look | Two designs that differ by a few tenths of a dB in one look can't be put in order, by any of these solvers |
| [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233889675) | A third design of the four fins on the same rocket, 3 and 5 GHz. Of 860 looks that the solutions of the whole skin settle, PO misses 3 dB in 304, "Solve the round body with GHOST" in 264, the joined solver in none | The third design with the same outcome |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233926944) | Which of two designs returns more, on two new pairs? Of 1,664 single looks PO has 1,152 right, the check box 1,224, the joined solver 1,656. PO is more than 3 dB off in the size of the change in 808 of them, the check box in 668, the joined solver in none. If it answers only where its two meshes agree and the change is at least 0.5 dB, all its answers are right, 1,292 of the 1,664 looks | The strongest point for such a solver: it can compare designs look by look |
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233739826), [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8233860747) | At 10 GHz neither solver settles for looks from 60 degrees above or below. With twice as many triangles across the fins, 136 of 288 looks still move by more than 3 dB if only the triangles' diagonals are turned, and the solutions of the whole skin differ by 4 to 27 dB | No reference there yet, as in the ninth review |

Over the three designs, at 3 and 5 GHz: of 2,552 looks that the solutions of the whole skin settle, PO is more than 3 dB off in 1,100, "Solve the round body with GHOST" in 896, the finer mesh of the joined solver in none. All of it is one rocket of bare metal, 96 x 8 in, with four equal fins, and no measurement is among the references.

## The eleventh review, R1 to R6 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236237117))

**About the references at 10 GHz, which the eighth to tenth reviews had left open. It asks for no change in GRIM, and it confirms GHOST's solver for round bodies.** All of it is the bare metal rocket hull, 96 x 8 in, without fins.

| | Finding | What it means |
|---|---|---|
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236014769) | Codex wrote another solver for smooth round bodies, with another equation (that of the magnetic field) and none of GHOST's code. At 10 GHz it agrees with GHOST within 0.023 dB and 0.36 degrees once its corners are refined, at 3 and 5 GHz within 0.033 dB, and with the exact answer for two spheres within 0.000002 dB | An independent confirmation of GHOST's round-body solver, and so of what "Solve the round body with GHOST" puts in the place of PO |
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236133772) | GHOST's own two equations differ by at most 0.12 dB in the weakest look, 65 dB below the peak. The 50.7 degrees of phase between GHOST and the solver of the whole skin stay the same with either | That difference comes from the flat panels of the other solver, not from GHOST |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8235995583), [follow-up](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236145736), [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236125074), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236116042) | The solver of the whole skin, with flat panels, needs 789 rings along the hull before all of its 1,296 levels are within 3 dB of GHOST's, and one weak level still moves by 1.3 dB from 789 to 922 rings (177,000 unknowns). Most of the error sits in a single order of the current around the hull. More accurate integration alone doesn't help | A reference of this kind has to be refined much further along the body than the eighth to tenth reviews did |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236204127) | Jumps of several dB within 1 MHz, which the coarse meshes show near 10 GHz, are absent in both smooth solutions | They are numerical, not a resonance of the rocket |

At 10 GHz the three smooth calculations now agree within 0.15 dB and 0.44 degrees in all six different looks, so the bare hull is settled there. With fins the slanted looks at 10 GHz stay open.

## The twelfth review, R1 to R9 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236941828))

**The rocket with four fins at 10 GHz, which the eighth to tenth reviews had left open. It asks for no change in GRIM.** Codex's solver of the whole skin now runs with up to 182,000 unknowns, and six variations of its mesh and its integration test how firm its answers are.

| | Finding | What it means |
|---|---|---|
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236567256) | The same solver with its matrices on disk: 1.1 instead of 6.8 GB of memory, the same levels to 3e-8 dB | Larger meshes fit |
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236643345), [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236728593), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236677557), [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236800391), [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236755576), [R9](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236879925) | Of 288 levels from 60 degrees above and below, 260 stay within 0.5 dB when the front of the body is refined, 240 with the rear, 188 with the integration, 152 with the fins. What the fins alone add can move by up to 14 dB while the whole moves by 1 dB. The weakest look of the bare body moves by 4 to 6 dB with one integration order | The reference itself is firm in about half of the slanted looks at 10 GHz, and straight from the side in all |
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236670538), [R8](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236869259) | Against the 296 levels that are firm, PO alone misses 3 dB in 76 and "Solve the round body with GHOST" in 56. In the six directions where the bare body and the part of the fins are firm as well, the check box brings no look within 3 dB of all six variations | At 10 GHz the check box helps a little on average, 81 instead of 74% of these levels within 3 dB. How well it does near the nose and the tail isn't settled there |

At 3 and 5 GHz the picture of the tenth review stands: there several solvers of different kinds agree.

## The thirteenth review, R1 to R10 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238222751))

**One small defect in GRIM, R6: rounding could decide how many rays start beside the foot of a fin. A line corrects it. The other nine parts are on Codex's own reference at 10 GHz and ask for no change.**

| | Finding | What it means |
|---|---|---|
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237955494) | Beside a joint GRIM sends more rays. Where a fin touches a triangle of the tube at that triangle's farthest corner only, two equal distances are compared, and the last digit decides. A rocket with four equal fins, turned by 7 degrees together with the radar, changes by 1.3 dB in one look at 10 GHz, and by 0.2 and 0.4 dB at most at 3 and 5 GHz | Right, and corrected in [UPD-272](../../../reviews/UPD-272/README.md): the same body has to give the same. It brings no accuracy; as many looks come within 3 dB as go out |
| [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238056537) | A second design of four fins on the same body at 10 GHz: of 396 levels that the reference settles, PO alone misses 3 dB in 126 and "Solve the round body with GHOST" in 108 | As in the reviews before: at 10 GHz the check box helps a little |
| [R8](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238134825) | Codex's solver that joins GHOST's round body to a full-wave mesh of the fins: 76 or 112 of these 396 are missed, depending only on the direction of the diagonals in the fins' mesh. One level moves by 16 dB. 375 CPU seconds, 4 GB | At 3 and 5 GHz it was right in every look of three designs; at 10 GHz it isn't ready |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237806752), [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237940750) | Finer fins, along the chord and through the thickness, move no level by over 3 dB | The reference is firm there |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237988640), [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237968679), [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238034565), [R9](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238107112), [R10](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238144227) | 28 kHz above 10 GHz the reference with flat facets jumps by up to 15 dB in a weak look of the bare body. Three calculations with a smooth body, two of them with GHOST's round-body operators, agree within about 0.1 dB | A limit of Codex's faceted reference, not of GRIM |

**How much R6 matters.** I turned Codex's drawing A by 7 degrees together with the radar, on `main` `31a7bc50`: the most that one of 432 levels changes is 0.25 dB at 3 GHz, 0.44 dB at 5 GHz and 1.3 dB at 10 GHz (-35.171 to -36.506 dBsm), as Codex found. With [the line](rounding.diff) it is below a billionth of a dB. My own random finned rockets show less of it. [`turned_joints.py`](scripts/turned_joints.py) turns them the same way and compares the levels within 30 dB of the peak:

| Rockets | Most that a level changes in `main` |
|---|---|
| 12 with fins as solids of their own, 3, 5 and 10 GHz | 0.39, 0.50 and 0.57 dB. Nearly all of it comes from the rays for shadows, which larger bodies share by a grid along the axes of the mesh |
| 3 of them, every piece with a ray of its own | 0.17 dB at 3 GHz, 0.04 dB at 10 GHz |
| 2 as one solid with their fins, every piece with a ray of its own | 0.06 dB at 3 GHz, 0.00003 dB at 10 GHz |

**The line** takes the reach of each piece larger by a billionth, both for the comparison and for the search for triangles nearby, which has the same tie. A play in the comparison alone, my first try, still gave different numbers of rays for some turns. The new test in the patch, `test_a_fin_that_touches_triangles_of_the_skin_at_a_corner`, fails on `main` and passes with it. It is in `main` since [UPD-272](../../../reviews/UPD-272/README.md).

**What is left in the last two rows** comes from halving. GRIM halves large triangles at their longest side, and a right triangle, half of any rectangle, then has two halves with two equally long sides each. Rounding chooses the one that is halved next. I tried a fixed rule for that too: turned rockets then read the same to a billionth of a dB. But the levels are no nearer to those of three times finer rays (0.18 dB off on average either way, seven rockets at 3 GHz), and all bodies would change by some tenths of a dB. Not worth it.

## The fourteenth review, R1 to R6 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239754132))

**It asks for no change in GRIM.** All six parts are on Codex's own reference solvers at 10 GHz, which are not part of GRIM. None of them has been compared with a measurement.

| | Finding | What it means |
|---|---|---|
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239723764) | The rocket of the reviews before, now with a conical nose, and its two designs of four fins. Of 432 levels each, PO alone misses 3 dB in 128 and 164, "Solve the round body with GHOST" in 128 and 130. Which design returns more, seen at a slant: PO alone is right in 132 of 184 looks, the check box in 136 | As in the reviews before: at 10 GHz the fins decide, and the check box does not change them |
| R4 again | The solver that joins GHOST's round body to a full-wave mesh of the fins is right in all 432 looks of one design and misses 80 of the other. Its two fin meshes agree on 144 of 184 differences between the designs, and in 12 of these both are wrong | That two meshes agree does not prove the answer. At 10 GHz this solver isn't ready |
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239646940) | Only the currents allowed on the fins make that difference between its meshes, not the shape of the surface | A step toward a remedy, in Codex's solver |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239486414), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239495079) | The jumps of the faceted reference just above 10 GHz disappear when a few conditions inside the body are added to its equations | They were a flaw of the reference, as I had judged in the thirteenth review |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239726278) | On the bare body with the conical nose GHOST's result, as the PO Solver uses it, is within 0.03 dB of a separate solver at 10 GHz | GHOST's round body is right there too |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8239708663) | With the conical nose instead of the ogive, the fin design that returns more at a look stays the same in all 148 looks that could be compared | Good to know for the choice of test bodies |

## The fifteenth review, R1 to R6 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241591295))

**It asks for no change in GRIM.** All six parts are on solvers that Codex built outside GRIM, at 10 GHz, on the metal rocket of the reviews before, 96 x 8 inches with four fins. None has been compared with a measurement.

| | Finding | What it means |
|---|---|---|
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241024351) | The body behind the fins as a cylinder that ends flat, in place of the taper: which of two fin designs returns more, seen at a slant, turns around in 80 of 152 looks. A cone in place of the ogive nose turns none around | Compare fin designs on the real rear of the vehicle |
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241137195) | On that cylinder the reference settles which design returns more in 240 slanted looks. PO alone and "Solve the round body with GHOST" are each right in 116 of them, about half | **At 10 GHz neither can rank two similar fin designs look by look on such a rocket.** Straight from the side both are right in all 100 looks |
| R4 again | The solver that joins GHOST's round body to a full-wave mesh of the fins is right in 220 of 240 with one fin mesh and in 144 with the other | It isn't ready at 10 GHz |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241308859), [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241566456) | Another set of currents on the fins cuts its misses from 208 to 24 of 432 levels on the taper, and raises them on the cylinder from 20 to 36 and from 16 to 76 | No set of currents is the better one yet. Counts for the trial with this solver that the owner has approved |
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241123331), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241347217) | Added conditions inside the body make the reference steadier: its jumps just above 10 GHz fall from 0.4 to 0.02 dB on the whole vehicle | The jumps of 15 dB, seen on the bare body alone, don't matter here |

## The sixteenth review, R1 to R6 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242490956))

**It asks for no change in GRIM.** Again Codex's own solvers at 10 GHz, with a third rear end: half the taper.

| | Finding | What it means |
|---|---|---|
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242375105) | Of 84 slanted looks in which four references agree which design returns more, PO alone and the check box agree with each other in all, and both are wrong in 28. In one of them design B returns 6.1 dB less, and both say 2.5 dB more. Single levels: PO alone misses 3 dB in 132 and 148 of 432, the check box in 164 and 136 | **That PO alone and the check box agree doesn't show that a comparison of two designs is right.** They share the fins' part |
| [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242369878) | Results for the half taper can't be read off between those for the taper and the cylinder. In one strong look that is 9.4 dB wrong | Solve the shape itself |
| [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242461930) | The joined solver, with 12 rows of currents along the span, ranks all 296 settled looks right; misses 28 or 24 of 864 levels, PO alone 280, the check box 300 | Promising again on this shape |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242108984), [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242222820), [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242384853) | Its currents at the fins' roots still change by 68% at the last refinement, and finer integration moves up to 284 of 432 levels by more than 3 dB if the rows are crowded at root and tip | Its results at 10 GHz aren't settled. Where the rows lie matters as much as their number |

## The seventeenth review, R1 to R7 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243335465))

**It asks for no change in GRIM.** Codex looks for the reason why its joined solver fails at 10 GHz on the first drawing (A).

| | Finding | What it means |
|---|---|---|
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243296704), [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243286998), [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243008089) | At 10 GHz one pattern of currents makes a large field inside the closed metal body, where there must be none. One look then reads 39 dB too strong, 1.5 dB below the peak. 100 kHz beside it that pattern is 156 times weaker, while the separate whole-vehicle solution moves by less than 0.5 dB | **A false resonance of the closed body, not a coarse mesh.** Every solver that uses the electric field equation alone has them |
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243296704) | Forcing that one pattern to zero helps at 10 GHz and hurts at both frequencies beside it: misses 136 → 176, 284 → 156, 160 → 168 of 432 | No remedy |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243029410), [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242815312), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243056937), [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243112293) | Finer integration of the triangles, exact integrals beside every shared edge, another order of the corners: none of the 3 dB verdicts changes | The integration is fine |

## The eighteenth review, R1 to R7 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244370427))

**It asks for no change in GRIM, but it holds the remedy for false resonances that a full-wave solver in GRIM would need.**

| | Finding | What it means |
|---|---|---|
| [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244053525), [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244293932) | The solver also has to make the electric field zero at 192 points inside the body. On two drawings at 9.9999, 10 and 10.0001 GHz the misses fall from 260 to 0 and from 240 to 0 of 1,296 with one set of currents along the span, from 184 to 0 and from 156 to 4 with the other. A few seconds more per frequency | **The false resonances are gone.** It needs no magnetic field equation, which is weak at sharp edges |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243546192), [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243564231) | The field inside agrees with exact spheres and with direct integration; solving in sectors agrees with the full system | The method is sound |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244323914) | Running three frequencies 0.1 MHz apart shows nothing after the remedy, also where single levels are still wrong | Not a test of accuracy |
| [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244335769), [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8243949531) | Which of two designs returns more: 288 of 296 settled looks right. In the others both sets of currents agree with each other and are wrong, by up to 2.1 dB | Agreement of two runs doesn't prove a small difference between designs |

## The nineteenth review, R1 to R7 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245509700))

**It asks for no change in GRIM. It is about Codex's own solver, with the zero field inside from the eighteenth review.**

| | Finding | What it means |
|---|---|---|
| [R2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245209057), [R4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245295697), [R7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245412265) | On a shorter rocket, 66 x 8 in with four fins, it is within 3 dB of the finest reference in all looks at 5 and 7 GHz. At 3 GHz 8 of 432 looks miss, two directions more than 37 dB below the peak, with or without the zero field inside | The zero field inside cures false resonances only, not other errors |
| [R1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245235896), [R3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245243334) | At 10 GHz every one of 864 looks is within 3 dB. Still each of the two sets of currents turns the order of two designs around in one direction. A finer reference leaves open an order that the eighteenth review had called wrong | Being within 3 dB in both runs doesn't tell which of two similar designs returns more |
| [R5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245451139) | A spread of more than 0.5 dB between four variants of the solver flags all eight misses, with 44 false alarms. Only two of them are distinct | Too few cases to rely on it |
| [R6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245480623) | At 5 GHz all 200 settled changes between designs come out in the right order, 50 of them distinct | Small changes are found where the levels are settled |

## Start

`OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -W ignore scripts/po_same.py CHECKOUT GHZ` (some minutes), `scripts/po_tubes.py CHECKOUT GHZ ELEVATION` (five minutes).
`scripts/two_fins.py CHECKOUT GHZ ELEVATION [BEVEL_DEG]`, `scripts/smooth_same.py CHECKOUT SEED`, `scripts/two_wings.py CHECKOUT GHZ ELEVATION TWIST`, `scripts/one_or_many.py CHECKOUT [coated]`, `scripts/knots.py CHECKOUT`.
`strip_ends.py CHECKOUT` needs the folder of [`lib.py`](../fourth_round/scripts/po/lib.py), the checkout and its `tools/GHOST` on `PYTHONPATH`.
`scripts/turned_joints.py CHECKOUT SEED COUNT [GHZ=3,5,10] [own] [CSG=FOLDER] [show]`, `scripts/joint_search.py CHECKOUT SEED COUNT [strip=FOLDER_OF_R2] [thin]`, `scripts/turned_and_mirrored.py CHECKOUT CODEX_R11 CASE GHZ [finer=K] [bounces=N,…]`, `scripts/sampling.py CHECKOUT CODEX_R11 OUT.npz GHZ CASE…` (background), `scripts/sampling.py show OUT.npz…`.
`scripts/third_side.py CHECKOUT CODEX_R11 OUT.npz GHZ CASE… [moved]` (background; the checkout needs [`third_side.diff`](third_side.diff)) and `scripts/third_side.py show OUT.npz…`. The scripts of the seventh review in [`UPD-261`](../../../reviews/UPD-261/) take a checkout first; the first lines of each say the rest.
