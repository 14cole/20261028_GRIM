# Codex's review of the PO Solver, with UPD-212 and 216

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

## The sixth review, R1 to R10 ([comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8213881194), on 596312f7, the PO Solver now in `main`)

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

## Start

`OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -W ignore scripts/po_same.py CHECKOUT GHZ` (some minutes), `scripts/po_tubes.py CHECKOUT GHZ ELEVATION` (five minutes).
`scripts/two_fins.py CHECKOUT GHZ ELEVATION [BEVEL_DEG]`, `scripts/smooth_same.py CHECKOUT SEED`, `scripts/two_wings.py CHECKOUT GHZ ELEVATION TWIST`, `scripts/one_or_many.py CHECKOUT [coated]`, `scripts/knots.py CHECKOUT`.
`strip_ends.py CHECKOUT` needs the folder of [`lib.py`](../fourth_round/scripts/po/lib.py), the checkout and its `tools/GHOST` on `PYTHONPATH`.
`scripts/joint_search.py CHECKOUT SEED COUNT [strip=FOLDER_OF_R2]`, `scripts/turned_and_mirrored.py CHECKOUT CODEX_R11 CASE GHZ [finer=K] [bounces=N,…]`, `scripts/sampling.py CHECKOUT CODEX_R11 OUT.npz GHZ CASE…` (background), `scripts/sampling.py show OUT.npz…`.
