# UPD-235, PO Solver: the joint between two touching solids is no edge

Commits 96ae5cdd and 84794b75, corrected by 5adcd264 and 47475c63 (they stand on [UPD-240](../UPD-240/README.md)). Reviewed on 2026-12-29 and 2026-12-30. In `main` since 2026-12-30, together with UPD-212, 216, 232 and 240.

**Result: right.** A body of touching solids now reads like the same body drawn as one solid, but for a few rims of very thin or crowded rings. The first version could lose the rear edge of a rocket with a small step there; that is corrected.

"Within 3 dB" always compares the touching solids with the same outline drawn as one solid, PO alone. It says whether the joints do harm, not how far PO is from the exact answer. "Without" is `main` with UPD-212, 216 and 232.

| Body | GHz | Without | First version | Now |
|---|---|---|---|---|
| Two touching solids, average within 30 degrees of the nose, field in the plane of the axis / across it (for a body that lies flat: HH / VV at elevation 0) ([`po_joint_rims.py`](../../cross_review/results/second_round/scripts/po_joint_rims.py)) | 1.5, 3, 6 | +2.8 / +4.0, +3.4 / +5.2, +3.9 / +5.8 dB | 0.0 dB | 0.0 dB |
| Random rockets with fins on the tube or into it ([`finned_solids.py`](finned_solids.py)), looks within 3 dB | 1.5, 4 | 90 to 94% | 97 to 100% | 99 to 100%, 96 to 98% |
| Random rockets with rings, metal ([`rings_and_coatings.py`](rings_and_coatings.py), seed 5), looks within 3 dB | 1.5, 4 | | 93.2, 90.6%, worst rocket 60, 61% | 97.3, 91.5%, worst 74, 61% |
| the same, average near the nose, most off | 1.5, 4 | | 6.4, 3.6 dB | 1.6, 2.1 dB |
| the same with coatings (seed 6), looks within 3 dB | 1.5, 4 | | 79.0, 80.4% | 80.2, 80.5% |
| A small step at the rear corner made of two solids ([`rear_notch.py`](rear_notch.py)), another rear edge than in one solid | 1.5, 4 | | 24 and 8 of 42 | 0 of 42 |
| Only the edges ([`edges_random.py`](edges_random.py), seed 21): rockets with another rim than the one solid | 1.5, 4 | | 41 of 209, 38 of 269 | 10 of 158, 6 of 214 |
| Layers 0.5 mm thick, flush with the rear face ([`thin_layers.py`](thin_layers.py)) | 1.5 | -11 to +6 dB | +3 dB | 0.0 dB |
| Two to six boxes that touch at random, one solid against several ([`stacked_boxes.py`](stacked_boxes.py), 59 bodies) | 1.5, 4 | 4 GHz: 92%, worst 71% | | 100.0, 99.8%, worst 99, 98% |
| Two boxes with a gap, one beside the other ([`apart.py`](apart.py)) | 1.5 | | 0 wrong | 0 wrong |

**One frequency no longer changes another.** In the first version the edges of all frequencies of a run hung together, so adding a frequency changed the rims of 21 of 153 bodies. Now 0 of 74 ([`several_in_one.py`](several_in_one.py)).

The tab's example rocket does not change at all, with 1,440 looks at 1.5, 3 and 5 GHz, and takes 25.2 instead of 24.3 s ([`example_rocket.py`](example_rocket.py)).

## What this review missed

Found on 2026-12-30, while I checked Codex's seventh review ([page](../../cross_review/results/po_codex/README.md#the-flare-an-edge-where-there-is-none)):

- **A flare drawn as a solid of its own that begins a little inside the tube's rear edge gets a whole edge there, and the one solid none.** It takes a half angle of 16 degrees or more. PO alone is then up to 21 dB off in single weak looks, most of them within 60 degrees of the nose. The update left such a flare as it was; only the one solid has become right.
- **A nose cone of 32 to 59 degrees per side, drawn as a solid of its own with a small gap in front of the tube, loses its edge** ([page](../../cross_review/results/po_codex/README.md#steep-corners-at-a-joint-half-an-edge-or-none)). On a body of 2 m that takes a gap of 1.1 to 2 mm, depending on the mesh. Single looks are then up to 27 dB off, all of them more than 20 dB below the peak. Before this update such cones were off more often: 749 of the 4,097 levels compared by more than 3 dB, now 174.
- **A nose cone or boat tail, drawn as a solid of its own, whose end goes into the tube loses its edge completely** ([page](../../cross_review/results/po_codex/README.md#solids-that-go-into-each-other-no-edge-at-a-corner)). About a 4,000th of the body's length is enough. Single looks are then up to 32 dB off, those within 20 dB of the peak by at most 4 dB. Before this update such bodies were much further off: 65.5% of the levels compared were within 3 dB of GHOST's exact solution, now 74.1% (one solid: 74.8%).
- Where flat skin turns outward by as much right at a joint, only half of that edge counts, also without a gap. That is at most 3.6 dB in the two bodies measured.

My checks had used round bodies that touch, seams, and steps whose skin runs on straight. **[UPD-263 and UPD-265](../UPD-263/README.md) correct all four.**

## What stays

- A layer thinner than about 0.02% of the length (0.2 mm on 2 m) that ends flush with the rear face loses half of the rim: 4.4 dB too low near the nose. The same for a 0.5 mm layer whose hole is 0.3 mm wider than the tube. ([UPD-263](../UPD-263/README.md) corrects both, to within 0.1 dB.)
- Several thin rings close together: 74 to 84% of looks within 3 dB in the worst rockets.
- With coatings on some of the solids, single rockets are still 10 to 17 dB below the one solid near the nose, as before the update. Most of that is the next point.
- In **one** solid a low step between two coatings counts as a whole edge. For a 2 mm metal ring on a 377-ohm tube that is 9 to 13 dB too much, and the touching solids are the ones that are nearer to GHOST's exact solution ([`one_ring.py`](one_ring.py)).
- **The two ends of a ring or sleeve of another coating, drawn as a solid of its own, count as no seam.** That is right for short metal rings on absorber and costs a little on long sleeves. Share of levels within 3 dB of GHOST's exact solution, one ring or sleeve on a 2 m body, 1.5 and 4 GHz ([`rings_by_length.py`](rings_by_length.py)):

  | Length in wavelengths | 0.5 mm thick, 377 ohm: no seam / whole seam | 1.5 mm thick, 100 + 50j ohm: no seam / whole seam |
  |---|---|---|
  | Metal ring on a coated tube, up to 0.5 | 64 / 43% | 77 / 81% |
  | The same, 0.8 to 1.4 | 64 / 60% | 84 / 86% |
  | The same, 2 to 11 | 56 / 66% | 79 / 83% |
  | Coated ring on a metal tube, up to 0.5 | 60 / 64% | 69 / 68% |
  | The same, 0.8 to 1.4 | 69 / 77% | 76 / 75% |
  | The same, 2 to 11 | 66 / 73% | 78 / 76% |
  | All 24 cases of a column | 63 / 64% | 77 / 78% |

  Drawn as one solid the same bodies reach 58 and 69%. Neither way is better throughout, so I propose no change. A rule that counts the seam only from about two wavelengths of length on would gain 8 points for such sleeves with the strong absorber and 2 with the weak one.
- The same for two tubes of different coatings of which one goes into the other by more than about 0.3 mm of 1.8 m: the seam between them isn't counted. With a step of 1 to 3 mm between the tubes, 69 to 73% of the levels are within 3 dB, 75 to 76% if the tubes only touch ([`coated_into.py`](coated_into.py)).
- **PO alone gets no closer to the exact answer near the nose.** The session set 22 rockets against GHOST's exact solution: 9 dB off on average there, with one solid as well as with several. "Solve the round body with GHOST" brings the nose right.

## The way there

The first version was passed back with four points: the lost rear edge, coincident faces, layers about as thin as the limit, and a ring flush with a step down. [`notch_trial.py`](notch_trial.py) and [`ties_trial.py`](ties_trial.py) were my hints for the first two. The session solved all four in its own way. Codex found the order of the rims and the dependence on the other frequencies again ([R1 and R5](../../cross_review/results/po_codex/README.md)).

## Start

Every script takes a checkout first and needs no `PYTHONPATH`: `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -W ignore SCRIPT CHECKOUT ...`; the first lines of each say the rest. [`po_solver_all.py`](../../checks/po_solver_all.py) runs all checks of the PO Solver.
