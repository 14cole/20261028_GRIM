# UPD-235: the joint between two touching solids is no edge

PO Solver session, commits `96ae5cdd` and `84794b75`, on top of UPD-212, 216 and 232. Reviewed on 2026-12-29. It goes into `main` together with them.

**Result: better than before in every kind of body tried, and right for most.** A nose on a tube, a nose with a shoulder in a bored tube, and fins as solids of their own now read like the same body drawn as one solid. A few rims of rings and thin layers are still counted twice, half or not at all; they were passed on to the session (below). One case is worse than before: a small step at the rear corner loses its whole edge (point 1).

Here "within 3 dB" always compares the body of touching solids with the same outline drawn as one solid, PO alone. That says whether the joints do harm, not how far PO is from the exact answer.

| Body | | Before | With UPD-235 |
|---|---|---|---|
| Two touching solids, average within 30 degrees of the nose, VV / HH ([`po_joint_rims.py`](../../cross_review/results/second_round/scripts/po_joint_rims.py)) | 1.5, 3, 6 GHz | +2.8 / +4.0, +3.4 / +5.2, +3.9 / +5.8 dB | 0.0 dB |
| Nose with a shoulder in a bored tube, same | 1.5, 3, 6 GHz | +2.3 / +2.1, +2.9 / +3.3, +3.5 / +5.0 dB | 0.0 dB |
| Random rockets with fins on the tube ([`finned_solids.py`](finned_solids.py)) | 1.5, 4 GHz | 90, 91% of looks within 3 dB, nose average up to 3.7 dB off | 99.9, 99.7%, at most 0.2 dB off |
| Same, fins that go into the tube | 1.5, 4 GHz | 94, 92% | 99.7, 98.8% |
| Random rockets with rings, metal ([`rings_and_coatings.py`](rings_and_coatings.py), seed 3, 71 rockets) | 1.5, 4 GHz | 72, 76%, worst rocket 41, 50%, nose average up to 10.6, 9.4 dB off | 96, 93%, worst 61, 65%, up to 8.1, 5.8 dB off |
| Same, with coatings on some of the solids (seed 4, 60 rockets) | 1.5, 4 GHz | 75, 77%, worst 19, 11%, up to 19.1, 14.8 dB off | 84, 86%, worst 40, 42%, up to 12.2, 13.4 dB off |
| Two boxes with a gap, one beside the other, 310 cases ([`apart.py`](apart.py)) | | | 0 wrong |

Against GHOST's exact solution of a tube with a thin ring ([`one_ring.py`](one_ring.py)): where the assembly and the one solid differ, on a coated tube with a metal ring, the assembly is the nearer one. At 1.5 GHz, ring 2 mm high, average within 30 degrees of the nose: exact -32.8 / -39.3 dBsm, one solid -23.9 / -26.2, assembly -39.4 / -39.9.

## Passed on

[`edges_random.py`](edges_random.py) compares only the edges that count, on random rockets with rings. At 1.5 GHz 14 of 103 rockets have a rim more or less than the one solid, and 11 of 18 with a ring wall below 0.03% of the length. [`rockets_in_db.py`](rockets_in_db.py) says what that means in levels (seed 21, rockets by number).

1. **A small step at the rear corner made of two solids loses its rear edge.** A motor case that stands 2 to 15 mm out of the tube, or a ring that ends 2 to 15 mm in front of the rear face, step up to 15 mm high, 1.5 GHz ([`rear_notch.py`](rear_notch.py)): one solid counts one rear edge, the assembly none. Motor case: nose average 10.4 to 12.0 dB too low in VV and 9.0 to 11.0 in HH, 65 to 68% of looks within 3 dB. Ring: up to 13 dB too low. At 4 GHz the same up to 5 mm, by up to 9.7 dB. Before the update these bodies were at most 4.3 dB off, so here it is worse than before. At 0.5 mm and less, and from 30 mm on, it is right.
   Cause: both corners lie closer together than what counts as one edge. Each of the two solids finds the other one's skin going on parallel to its own (`turn` = 0 in `Joints._beyond`) and takes its own corner for a step that is none. [`notch_trial.py`](notch_trial.py) looks whether the skin that goes on ends within the same distance at an edge of its own, and then counts the pair as one edge, half from each side. With it all 42 cases are right at 1.5 GHz, and at 4 GHz four are left with a quarter too much. Together with the change for coincident faces below, the first 26 rockets of seed 3 have 97 and 96% of looks within 3 dB, the worst 82 and 79%. It is a hint too: in `edges_random.py` it gives a few rims half an edge that one solid doesn't have (seed 21, rockets 11, 24, 26, 27, 28). Following the bends over the joint, as the rule for one solid does along its own skin, would cover both.
2. **Coincident faces.** A low ring that touches a tube exactly, whose own ends touch the next solids exactly too, which is how CAD draws them: in some of these rockets both rims of the ring count as whole edges, in one (104) the rear rim of the rocket is lost. Rocket 105 at 1.5 GHz: 65% of looks within 3 dB, nose average +3.3 / +4.4 dB. Before the update it was 51% and +5.4 / +5.5 dB.
   Cause: all four rays of `Joints._covered` end where two faces lie in the same place, and `occluder.nearest` may report the one that is seen from the front. [`ties_trial.py`](ties_trial.py) asks at such a place whether a closed solid ends there, seen from behind. With it rocket 105 has 98% and -0.2 / -0.2 dB, rocket 15 goes from 89 to 99%, 97 from 91 to 98%. It is a hint and no finished change: it loses a rim in rockets 47 and 54.
3. **Layers about as thin as `_LEVEL`** (0.025% of the body, 0.5 mm on 2 m) that end flush with the rear face or with a wider section: half of the tube's rim is left, or half a rim too much. [`thin_layers.py`](thin_layers.py), 1.5 GHz, nose average: 0.1 to 0.2 mm: 4.2 to 4.6 dB too low, 0.4 to 0.5 mm: 2.8 to 3.1 dB too high, from 0.7 mm on right. Before the update those were wrong too, by -11 to +6 dB.
4. **A ring that ends flush with a step down** to a narrower section, ring and step together lower than a tenth of a wavelength (86, 104, 110): its rear rim counts fully, because only one neighboring solid is looked at. Rocket 86: 72% within 3 dB, nose average +4.2 / +3.6 dB. Before: 38%, +8.4 / +6.2 dB.
5. Smaller, and not of this update: in **one** solid a low step between two coatings counts as a whole edge. For the 2 mm metal ring on a 377-ohm tube above that is 9 to 13 dB too much. The assembly is right there, so its way of looking at the step could serve for one solid too.

What is left in other rockets with rings comes from the skin, not from the edges: triangles that a ring covers in part, as before the update.

## Start

Every script takes a checkout first and needs no `PYTHONPATH`: `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -W ignore SCRIPT CHECKOUT ...`; the first lines of each say the rest.
