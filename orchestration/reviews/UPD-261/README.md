# UPD-261: thin parts at joints between solids, and slots in a wall before an edge

PO Solver session, commit `ca779e92`, on top of [UPD-258](../UPD-258/README.md). Reviewed on 2026-12-30. The two faults are R3 and R5 of [Codex's fifth PO Solver review](../../cross_review/results/po_codex/README.md) (R2 and R1 of its sixth), which I had repeated and passed on.

**Result: right.** Where a thin part touches another solid, such as the wall of a nozzle on a rocket's rear face, the edge above it now counts exactly as in the same body drawn as one solid. And an edge behind a wall with a slot returns the same whatever other frequencies the run has.

## Checked

| What | Result |
| --- | --- |
| The change, read completely | no fault found |
| [`slot_and_lip.py`](../../cross_review/results/po_codex/scripts/slot_and_lip.py) `slot`: five bodies with two steps behind a wall, with and without a slot, at four pairs of frequencies: one of them alone and with the other | 0 of 144 levels differ in all 20 cases. Before, up to 30 |
| The same script, `lip`: nine shelves 0.65 to 45 mm deep under a rim | the rim counts over the same length as in one solid in all nine, and no level is more than 3 dB apart |
| [`joint_search.py`](../../cross_review/results/po_codex/scripts/joint_search.py): 100 random blocks with a shelf (touching, standing off a little or too far, with a deeper shelf that touches), 25 of each kind | the rim counts wrongly in none. Before, in 28, 31, 0 and 6 of 120 of each kind |
| A rocket with a thin-walled nozzle, two touching solids against one ([`nozzle.py`](nozzle.py), four cases, 1,440 levels) | 3 levels more than 3 dB apart, at most 4.7 dB. Before, 163, at most 16.6 dB |
| All 46 comparison checks of the PO Solver from the earlier reviews | the same results as before, but for three random rockets: two now count the rear rim as the one solid does, one no longer does (below) |
| 30 bodies that must not change ([`same_elsewhere.py`](../PO_rim/same_elsewhere.py)), the example rocket among them | the same to rounding |
| 85 random bodies at one frequency, before and now ([`alone_or_together.py`](../UPD-257/alone_or_together.py) `same`) | 80 the same to the last digit. In five, all of plates with a curved body across them, single edges end up to a few millimeters elsewhere; no level within 30 dB of the peak changes by more than 0.3 dB |
| Time to find the edges of a 3 m rocket of four solids with 112,320 triangles ([`search_time.py`](search_time.py)), CPU seconds at 3, 1, 0.3 and 0.1 GHz | 1.2, 4.3, 4.5 and 13.7 instead of 1.6, 4.7, 4.9 and 5.6. The memory is the same |
| The complete Linux and Windows runs, 124 test files each; the tests of the solver with Python 3.13 | all passed |

The nozzle against GHOST's exact solution, PO alone. The two solids now follow the one solid; on average that is a little nearer to the exact answer, but not in every case:

VV and HH are named about the body's axis here: VV is the field in the plane of the axis and the look. For a body that lies flat in the tab, seen at elevation 0, that is HH, and the two change places.

| Wall, step from the rim, frequency | Average 0 to 30 degrees off the nose, VV / HH: before | now | Looks within 3 dB, VV / HH: before | now |
| --- | --- | --- | --- | --- |
| 0.65 mm, 8.7 mm, 4 GHz | -5.0 / -4.2 dB | -7.5 / -6.2 dB | 51 / 55% | 54 / 53% |
| 1 mm, 8.83 mm, 3.4 GHz | -10.9 / -11.6 | -9.0 / -13.0 | 46 / 40% | 54 / 42% |
| 2 mm, 8.8 mm, 3 GHz | -1.2 / -3.7 | -3.5 / -5.0 | 66 / 50% | 63 / 47% |
| 1.5 mm, 7.4 mm, 2.8 GHz | +6.2 / +4.7 | +2.1 / +1.4 | 52 / 61% | 58 / 69% |

## What stays: a very thin ring just before the rim

The one random rocket that changed for the worse has a ring 0.28 mm thick on a body 1.41 m long. The ring ends 0.47 mm before the rear rim, and the rim then counts half. **`main` has the same weakness, only at slightly other distances** ([`thin_ring_at_rim.py`](thin_ring_at_rim.py), the same table before and now). It is the known limit of layers thinner than about 0.025% of the body's length ([UPD-235](../UPD-235/README.md)). Rings of 0.5 mm are right at every distance.

**[UPD-263](../UPD-263/README.md) corrects this**, with two more faults of the joints that this review had missed. I found them while I checked Codex's seventh review on 2026-12-30 ([page](../../cross_review/results/po_codex/README.md#one-trial-for-all-three)).

## How much of an edge is a low step?

A step in the skin lower than about a tenth of a wavelength is no edge for GRIM. The PO Solver session found on one slim rocket that steps of 0.06 to 0.1 wavelengths then read too low near the nose, and asked whether the edge should fade in between 0.03 and 0.07 wavelengths instead. **My answer: leave the rule as it is.** The edge would help near the nose of a slim round body and do as much harm elsewhere, and near the nose of a round body the check box already solves the step exactly.

**Whole rockets.** 107 random slim rockets with one step of 0.01 to 0.1 wavelengths, nearly half of them with a pointed tail, 1.5 to 6 GHz, all bounces, against GHOST's exact solution ([`low_steps_laws.py`](low_steps_laws.py)). Looks within 3 dB by angle off the nose, VV and HH together; in brackets how far the average of these angles is off, where that is more than 1 dB:

| Rule for the step's edge | 0 to 30 | 30 to 80 | 100 to 150 | 150 to 180 | All |
| --- | --- | --- | --- | --- | --- |
| **As it is** | 30.8% (6.5 dB) | 64.7% | 63.6% | 58.2% (3.0 dB) | **55.2%** |
| Fades in from 0.03 to 0.07 wavelengths | 32.4% (5.1 dB) | 63.7% | 61.9% | 58.3% (2.5 dB) | 55.2% |
| Fades in from 0.05 to 0.1 | 31.2% (5.9 dB) | 63.6% | 63.4% | 58.0% (2.8 dB) | 55.1% |
| In proportion to the height, whole from 0.08 on | 32.7% (5.0 dB) | 63.0% | 62.1% | 58.6% (2.4 dB) | 55.2% |
| Always a whole edge | 32.6% (4.4 dB) | 61.6% | 60.1% | 58.0% (2.1 dB) | 54.5% |
| The same rockets without the step | 34.1% (6.8 dB) | 65.7% | 61.9% | 64.0% (3.6 dB) | 57.8% |

The fade that the session proposed changes the last column by +0.1 points, with an uncertainty of 0.3 ([`gain_by_rocket.py`](gain_by_rocket.py)). The last row tells how little is left to win: even a perfect rule for the step would bring about two or three points. 151 other rockets, all with a flat rear face, tell the same ([`low_steps_many.py`](low_steps_many.py)): 66.2% as it is, 65.7% in proportion, 63.8% with whole edges.

**A step alone.** Moving the step to eight places separates its own return from that of the rest of the body ([`step_alone.py`](step_alone.py) for a ring on a slim body, [`step_on_plate.py`](step_on_plate.py) for flat skin). Error of the field against the exact one (1 = as large as the return itself) for a step of 0.05 wavelengths, thinner behind it, with the field across / along the step ([`rules_on_one_step.py`](rules_on_one_step.py)):

| Skin | Angle from the skin | No edge | Fades in | Whole edge |
| --- | --- | --- | --- | --- |
| Slim round body | 0 to 30 degrees | 0.86 / 0.97 | 0.72 / 0.72 | 0.89 / 0.92 |
| | 30 to 80 | 0.28 / 0.43 | 0.27 / 0.54 | 0.44 / 0.85 |
| Flat | 0 to 30 | 0.78 / 6.27 | 1.02 / 4.91 | 1.46 / 4.20 |
| | 30 to 80 | 0.23 / 0.36 | 0.30 / 0.46 | 0.48 / 0.69 |

These angles look at the step from the side where its wall is hidden; from the other side the edge changes the stronger return little. Near flat skin the return with the field across the step is 23 to 27 dB stronger than the other one, and any share of the edge makes it worse. So a rule that helps the nose of a slim body costs accuracy on wings and panels.

**A rule that also looks at the angle** (a larger share near the skin, only on the side from which the step's wall is hidden) did best on the 107 rockets: 56.3% instead of 55.2%, and 4.8 instead of 6.5 dB near the nose. On flat skin near the skin it is as bad as the others (1.21 instead of 0.78). Not worth a rule of its own.

**With the check box** "Solve the round body with GHOST" the step is part of the outline that GHOST solves. On 37 random rockets with a step of 0.03 to 0.1 wavelengths every look is then within 3 dB of the exact solution ([`with_check_box.py`](with_check_box.py)). With PO alone, 32% of the looks within 30 degrees of the nose are.

The jump at the limit (one micrometer more can move the return by 15 dB, Codex's R4) stays with it. Over frequency nothing jumps, because the share of an edge goes over from one wavelength to the next.

## Start

From any folder, with the environment of the tests: `python -W ignore SCRIPT CHECKOUT …`; each script tells its arguments in its first lines. `flare_range.py`, `flare_levels.py`, `corner_levels.py`, `box_on_ledge.py`, `angle_at_joint.py`, `play_at_corner.py`, `step_at_seam.py`, `stacked_prisms.py`, `ledges_random.py`, `corner_ledges_random.py`, `slanted_joints.py`, `slanted_rings.py`, `cone_gaps.py`, `cone_with_gap.py`, `thin_ring_levels.py`, `thin_rings_random.py`, `into_each_other.py` and `rockets_in_solids.py` belong to [Codex's seventh review](../../cross_review/results/po_codex/README.md) and what I found while I checked it. `low_steps_many.py` and `low_steps_laws.py` need a checkout with [`step_in_proportion.diff`](step_in_proportion.diff). `step_trial.py`, `best_fade.py` and `sectors.py` look at formulas in place of the edge, `feature_alone.py` at narrow gaps and ribs: for those no share of the edge fits, and they stay without edges as today.
