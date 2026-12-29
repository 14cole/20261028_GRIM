# UPD-235: the joint between two touching solids is no edge

PO Solver session, commits `96ae5cdd` and `84794b75`, on top of UPD-212, 216 and 232. Reviewed on 2026-12-29. It goes into `main` together with them.

**Result: better than before in every kind of body tried, and right for most.** A nose on a tube, a nose with a shoulder in a bored tube, and fins as solids of their own now read like the same body drawn as one solid. A few rims of rings and thin layers are still counted twice, half or not at all; they were passed on to the session (below).

Here "within 3 dB" always compares the body of touching solids with the same outline drawn as one solid, PO alone. That says whether the joints do harm, not how far PO is from the exact answer.

| Body | | Before | With UPD-235 |
|---|---|---|---|
| Two touching solids, average within 30 degrees of the nose, VV / HH ([`po_joint_rims.py`](../../cross_review/results/second_round/scripts/po_joint_rims.py)) | 1.5, 3, 6 GHz | +2.8 / +4.0, +3.4 / +5.2, +3.9 / +5.8 dB | 0.0 dB |
| Nose with a shoulder in a bored tube, same | 1.5, 3, 6 GHz | +2.3 / +2.1, +2.9 / +3.3, +3.5 / +5.0 dB | 0.0 dB |
| Random rockets with fins on the tube ([`finned_solids.py`](finned_solids.py)) | 1.5, 4 GHz | 90, 91% of looks within 3 dB, nose average up to 3.7 dB off | 99.9, 99.7%, at most 0.2 dB off |
| Same, fins that go into the tube | 1.5, 4 GHz | 94, 92% | 99.7, 98.8% |
| Two boxes with a gap, one beside the other, 310 cases ([`apart.py`](apart.py)) | | | 0 wrong |

Against GHOST's exact solution of a tube with a thin ring ([`one_ring.py`](one_ring.py)): where the assembly and the one solid differ, on a coated tube with a metal ring, the assembly is the nearer one. At 1.5 GHz, ring 2 mm high, average within 30 degrees of the nose: exact -32.8 / -39.3 dBsm, one solid -23.9 / -26.2, assembly -39.4 / -39.9.

## Passed on

[`edges_random.py`](edges_random.py) compares only the edges that count, on random rockets with rings. At 1.5 GHz 14 of 103 rockets have a rim more or less than the one solid, and 11 of 18 with a ring wall below 0.03% of the length. [`rockets_in_db.py`](rockets_in_db.py) says what that means in levels (seed 21, rockets by number).

1. **Coincident faces.** A low ring that touches a tube exactly, whose own ends touch the next solids exactly too, which is how CAD draws them: in some of these rockets both rims of the ring count as whole edges, in one (104) the rear rim of the rocket is lost. Rocket 105 at 1.5 GHz: 65% of looks within 3 dB, nose average +3.3 / +4.4 dB. Before the update it was 51% and +5.4 / +5.5 dB.
   Cause: all four rays of `Joints._covered` end where two faces lie in the same place, and `occluder.nearest` may report the one that is seen from the front. [`ties_trial.py`](ties_trial.py) asks at such a place whether a closed solid ends there, seen from behind. With it rocket 105 has 98% and -0.2 / -0.2 dB, rocket 15 goes from 89 to 99%, 97 from 91 to 98%. It is a hint and no finished change: it loses a rim in rockets 47 and 54.
2. **Layers about as thin as `_LEVEL`** (0.025% of the body, 0.5 mm on 2 m) that end flush with the rear face or with a wider section: half of the tube's rim is left, or half a rim too much. [`thin_layers.py`](thin_layers.py), 1.5 GHz, nose average: 0.1 to 0.2 mm: 4.2 to 4.6 dB too low, 0.4 to 0.5 mm: 2.8 to 3.1 dB too high, from 0.7 mm on right. Before the update those were wrong too, by -11 to +6 dB.
3. **A ring that ends flush with a step down** to a narrower section, ring and step together lower than a tenth of a wavelength (86, 104, 110): its rear rim counts fully, because only one neighboring solid is looked at. Rocket 86: 72% within 3 dB, nose average +4.2 / +3.6 dB. Before: 38%, +8.4 / +6.2 dB.
4. Smaller, and not of this update: in **one** solid a low step between two coatings counts as a whole edge. For the 2 mm metal ring on a 377-ohm tube above that is 9 to 13 dB too much. The assembly is right there, so its way of looking at the step could serve for one solid too.

What is left in other rockets with rings comes from the skin, not from the edges: triangles that a ring covers in part, as before the update.

## Start

Every script takes a checkout first and needs no `PYTHONPATH`: `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -W ignore SCRIPT CHECKOUT ...`; the first lines of each say the rest.
