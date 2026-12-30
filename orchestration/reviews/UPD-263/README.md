# UPD-263 and UPD-265: edges at the joints of touching solids, and of solids that go into each other

PO Solver session, commits `1790bfb6` (UPD-263) and `153e3a44` (UPD-265), on top of [UPD-262](../UPD-262/README.md). Reviewed together on 2026-12-30. The faults are those that I had found and passed on while checking Codex's seventh PO Solver review ([page](../../cross_review/results/po_codex/README.md#the-flare-an-edge-where-there-is-none)): a flare, steep corners, very thin parts, and solids whose ends go into each other. They are about PO alone. With **Solve the round body with GHOST** checked, the round body was right before too.

**Result: right.** At all these joints a body drawn as several solids now counts the edges of the same body drawn as one, and near them it is as near to GHOST's exact solution as that one.

## The four faults, before and now

Bodies of 1.8 to 2 m, two solids against one with the same outside, levels within 40 dB of the peak:

| | Before | Now |
| --- | --- | --- |
| Flare of 20 degrees per side that begins 2 mm inside the tube's rear edge, 1 and 3 GHz ([`corner_levels.py`](../UPD-261/corner_levels.py)) | 278 of 4,183 levels more than 3 dB apart, most 20.9 dB | 0, most 1.2 dB |
| Nose cone of 34 / 45 / 58 degrees per side with a gap of 1.8 mm, 1 and 3 GHz ([`cone_with_gap.py`](../UPD-261/cone_with_gap.py)) | 39 / 58 / 77 levels more than 3 dB apart, most 18.9 / 11.8 / 26.7 dB | 1 / 0 / 1, most 4.2 / 3.0 / 7.4 dB |
| Nose cones of 15 to 60 and boat tails of 10 to 45 degrees whose end goes 1 to 20 mm into the tube, 1 and 3 GHz ([`into_each_other.py`](../UPD-261/into_each_other.py)) | the whole edge lost at every depth; 337 of 22,132 levels more than 3 dB apart, most 31.6 dB | the whole edge counts at every depth from 0 to 20 mm; 196 levels, most 21.3 dB |
| Skin that turns outward by 32 to 59 degrees right at a joint, a chamfered block on a block ([`angle_at_joint.py`](../UPD-261/angle_at_joint.py)) | half of the edge counts, up to 3.6 dB | the whole edge, 0.0 dB |
| A layer 0.2 mm thick that ends flush with the rear face, 1.5 GHz ([`thin_layers.py`](../UPD-235/thin_layers.py)) | 4.2 to 4.5 dB low near the nose | at most 0.1 dB |

What is left in the third row is no fault of the several solids. There the one solid shares the edge between the two rims by a rule of its own, and neither is nearer to the exact solution: 74.8% of the levels within 3 dB as one solid, 74.6% as two (74.1% before).

**In GRIM's tab**, 3 GHz, against GHOST's exact solution, looks within 3 dB, VV / HH, check box off ([`box_on_ledge.py`](../UPD-261/box_on_ledge.py)): the flare 76 / 73% before and 84 / 79% now, the cone of 45 degrees with its gap 91 / 91% and 94 / 93%. With the check box on both had 100% before and now.

## Checked

| What | Result |
| --- | --- |
| Both changes, read completely, with guide and tests | no fault found |
| [`cone_gaps.py`](../UPD-261/cone_gaps.py): cones of 34, 45 and 58 degrees, 24 to 180 sides, gaps of 0 to 1.99 mm | the whole edge in every case |
| [`flare_range.py`](../UPD-261/flare_range.py): flares of 10 to 60 degrees that begin 4 mm inside to 4 mm outside | no edge in any, as in one solid |
| [`plugged_nose.py`](../UPD-261/plugged_nose.py): nose cones and boat tails with a shoulder in a hollow tube, the usual form in CAD | 0 of 108 wrong. They were right before too |
| [`blunt_tip.py`](../UPD-261/blunt_tip.py): a steep cone that is cut off, with a blunter tip of its own, 45 joints | 4 off. Before, 35 |
| [`joint_search.py`](../../cross_review/results/po_codex/scripts/joint_search.py): 1,000 random blocks with thin and usual shelves | none wrong. Of 400 thin ones, 69 were wrong before |
| [`stacked_prisms.py`](../UPD-261/stacked_prisms.py): 320 stacks of prisms with random corners | 0 of 737 sides wrong. Before, 28 of 553 in the first three seeds |
| [`slanted_joints.py`](../UPD-261/slanted_joints.py) and [`slanted_rings.py`](../UPD-261/slanted_rings.py), seeds 1 to 3: joints cut on a slant | 2 of 1,034 sides wrong (26 before) and 3 of 273 rings (33 of 185 before in the first two seeds) |
| [`thin_rings_random.py`](../UPD-261/thin_rings_random.py): 600 thin rings and sleeves near a rear rim | 6 off by more than a twentieth of the edge, 2 by more than a fifth |
| [`thin_ring_levels.py`](../UPD-261/thin_ring_levels.py): a 0.6 mm sleeve that ends 0 to 1.8 mm before the rim, 3 GHz | at most 4 of 362 levels more than 3 dB apart, most 5.4 dB; as near to the exact solution as one solid |
| [`rockets_in_solids.py`](../UPD-261/rockets_in_solids.py): 120 random rockets of two to four solids that touch, have a gap, go into each other or sit sideways, 86,280 levels at 1 and 3 GHz | within 3 dB of the exact solution, seed 1: 74.0% as several solids, 74.2% as one; before, 73.6%. Seed 2: 69.9% and 69.6%; before, 69.2%. In seed 2, 363 of the 36,506 levels within 30 dB of the peak are more than 3 dB from those of one solid; before, 953 |
| The wide checks of the PO Solver from the earlier reviews with joints, on random rockets with fins, rings and coatings, body by body | nothing newly wrong; 9 of the 20 listed edge cases with bare metal are gone |
| The 23 wide checks of round bodies and of bodies of several solids with the check box | the same as before |
| The 13 wide checks of single edges, low steps and roundings | 11 word for word as before; one got a body less into its fixed time; in the last, one look of a finned rocket at its deepest minimum (−42.7 dBsm) changes by 0.16 dB when the body is drawn 40 times as large and solved at the same size in wavelengths. That comes from rounding at creases of 10 degrees, right at the limit for an edge |
| 40 of these stacks with coordinates in single precision and with 5 or 6 digits, as files hold them ([`rounded.py`](rounded.py)) | 0 of 80 sides wrong each |
| Time to find the edges of a 3 m rocket of four solids with 112,320 triangles ([`search_time.py`](../UPD-261/search_time.py)) | 11.5 CPU seconds at 0.1 GHz, 472 MiB, as before |
| All tests on Windows, both updates together: 110 files, 14 checks of the running window, and 3,841 random actions in all tabs | passed, no error |
| Tests on Linux: all 124 files with UPD-263 alone; with both, the six files that use this code | passed |
| `test_assembly_mesh` (94 tests) and `test_assembly_round_body` (20) on Python 3.13 | passed |

## One layout that gets worse

The session says so itself: **a ring of 1 to 2 mm with a coating of its own that ends right at the joint between two parts of a tube with different coatings.** Before, a seam counted there between the two coatings of the tube, although the ring hides one of them. Now none counts, as at a ring that ends anywhere else on a tube.

A rocket body of 2 m, metal, 100 + 50j and 377 ohm in all 36 mixes, the ring 0.1 m long, against GHOST's exact solution ([`ring_at_joint.py`](ring_at_joint.py), compared with [`compare_rings.py`](compare_rings.py)). Looks within 3 dB:

| | 0 to 60 degrees off the nose: before / now / one solid | All looks: before / now / one solid |
| --- | --- | --- |
| 1.5 GHz, ring 2.14 mm | 33.5 / 30.1 / 38.4% | 58.3 / 56.7 / 58.8% |
| 1.5 GHz, ring 0.8 mm | 33.1 / 29.7 / 38.7% | 58.1 / 56.5 / 59.2% |
| 4 GHz, ring 2.14 mm | 41.3 / 40.0 / 43.2% | 63.9 / 63.5 / 64.3% |
| 4 GHz, ring 0.8 mm | 44.0 / 43.7 / 42.2% | 65.8 / 65.7 / 64.1% |

Near the nose 25 of the 144 cases get better, by up to 29 points, 83 worse, by up to 23, and 36 stay the same. That is a small loss in a rare layout against errors of up to 27 dB in common ones, so it does not hold up the update. Such a body drawn as one solid counts the seam between the ring and the next coating.

## What stays

- **"Solve the round body with GHOST" still refuses some solids that are drawn through each other** ([page](../UPD-216/README.md)): no wrong number, only a refusal. The session has the remedy and says it is its next update.
- **A long straight edge with something small right beside its middle**, on a body drawn as one solid ([page](../PO_any_solids/README.md)). Another fault, passed on.
- **A cone that is cut off, with a blunter tip of its own that is wider than the cut by more than 1 to 2 mm** on a body of 1.7 m: no edge counts there, before as now. In dB it costs almost nothing. With tips up to 8 mm too wide on cones of 30 to 45 degrees, 6 of 11,292 levels lie more than 3 dB from those of one solid with the same lip, and both are within 3 dB of the exact solution equally often ([`blunt_tip.py`](../UPD-261/blunt_tip.py) with `step levels`).
- **An end that goes into the tube and is wider than it**, by more than 0.025% of the body's length and so little that its skin crosses the tube's rim: no edge counts there, before as now. Codex measured two such bodies: as two solids 123 and 92 of 288 levels are more than 3 dB from GHOST's exact solution, as one solid 130 and 86.
- A low ledge right beside a joint: the one solid counts only a part of its edge, by the rule for low steps, and the several solids all of it. In 540 random ledges of 0.6 to 40 mm on bodies of 2 m, 140 differ by more than a tenth of the edge for this reason ([`ledges_random.py`](../UPD-261/ledges_random.py)). In 7 more the one solid joins the step into a bend of 3 to 8 degrees, which returns next to nothing, and the several solids count no edge: the same in effect. Of the first 360 ledges 150 differed before, now 95.
- Several thin rings close together, as on [UPD-235's page](../UPD-235/README.md#what-stays).

## Codex's check of the same two commits

Codex reviewed them as well ([report](https://github.com/14cole/20261028_GRIM/tree/c68a6d448298deee677fb09fdf3b391ed16d3431/PO_REVIEW_8/R1), comment 8230219396), with bodies of its own, and would keep the correction:

- Thin contacts: all 111 wrong ones are right. Levels more than 3 dB from those of one solid: 284 of 1,728 before, 179 now.
- 72 slanted joints: 22 lacked a part of the edge before UPD-263, 15 with it, none with UPD-265.
- Eight round bodies of 0.3 to 0.4 m at 2.4 and 3.6 GHz, 2,304 levels against GHOST's exact solution: 634 more than 3 dB off before, 609 with UPD-263, 620 with UPD-265, and 624 as one solid.

The 11 levels between the last two updates come from one body, a cone of 53 degrees that goes 3.2 mm into a tube of 74 mm: 51 of 288 levels off before, 62 now, 57 as one solid. That is the difference explained above. The one solid counts 59% of that edge, by its rule for low steps, and the two solids all of it. My 32 bodies with ends that go into the tube turn out the other way (74.1% within 3 dB before, 74.6% now), so I see no reason to give a restored edge less weight.

## Results to repeat

Runs with **PO alone** of bodies drawn as several solids, if a flare begins a little inside or outside the tube's edge, a steep nose cone stands off by a small gap, or an end goes into the next solid; and coatings of about 0.2 mm drawn as solids. Runs with the check box on, and bodies drawn as one solid, don't change.
