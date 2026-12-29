# UPD-216, PO Solver: "Solve the round body with GHOST" takes all of a body that is drawn as several solids

Commits db234b34ec256f1929badc563c8cfc480c207679 and 0611442e2fda484ac4cb422ed112e49e0267c630. Fault 2 of the [second review of the PO Solver](../../cross_review/results/second_round/po_solver.md): `main` solves only the longest of the solids and leaves the rest to the estimate.

The first commit was sent back on 2026-12-29: solids that share points at their joint were still left out. This page is about both commits together.

## What is right

- [14 rockets of one to four solids](../../cross_review/results/second_round/scripts/po_assembled_outline.py) (joints that touch, overlap, have a shoulder with or without play, hollow bodies, separate fins, a payload inside): all found whole.
- [Their levels](../../cross_review/results/second_round/scripts/po_assembled_levels.py) at 1.5 GHz, azimuth 0 to 180 degrees: 0.0 dB off GHOST's exact solution of the whole body, every look within 3 dB. [With a coated nose](../../cross_review/results/second_round/scripts/po_assembled_coated.py): at most 0.7 dB off at a single look.
- [50 random rockets of one solid](../../cross_review/results/second_round/scripts/po_assembled_same.py): 48 the same as in `main` to the last digit. The other two hold triangles without a surface, and differ by at most 0.25 mm.
- The tests of the session pass on Python 3.11 and 3.13.

## What has to change

My own bodies, 1.6 m long and 0.1 m in radius unless said otherwise. Scripts: [other_solids.py](other_solids.py), [other_levels.py](other_levels.py) (levels against GHOST's exact solution), [step_down.py](step_down.py), [random_solids.py](random_solids.py).

| | Submitted | `main` |
| --- | --- | --- |
| 1. A layer or sleeve with a thickness of 0.1 to 0.2% of the body's length (2, 2.5 or 3 mm here, 0.1 to 0.2 in on a rocket of 100 in), also with fins on it | refused: "The round parts of this mesh lie apart: the longest is 1.6 of 1.6 m long. Draw them so that they touch." From 4 mm on it is right, thinner layers are left to the estimate | takes the body, leaves the layer to the estimate |
| 2. 12 or 16 fins in each of two rows (6 to 10 are right) | refused with the same text | right |
| 3. A ring wing on four struts | refused with the same text | takes the body, leaves the ring to the estimate |
| 4. A nose or stage 2 to 30 mm wider than the tube behind it | the outline has a fold of 0.3 to 0.4 mm at the step, and the run stops with GHOST's "unsupported segment intersection" | solves only 1.0 of 1.6 m |
| 5. Without the edge rule of UPD-212 (commit d2af2cfd), any body of several solids | the run stops: "'MeshBody' object has no attribute '_longest'" | solves only the longest solid |

**Random rockets** of two to five solids, with steps in radius, flat faces, gaps, shoulders with or without play, sleeves of 0.5 to 15 mm, tapered or flat rear and up to 8 fins:

| Seeds 3 and 4, 76 rockets | right | outline crosses or folds back | more than 0.3% of the length off | refused |
| --- | --- | --- | --- | --- |
| Submitted | 38 | 14 | 8 | 16 |
| With the trial below (69 of them in the same time) | 69 | 0 | 0 | 0 |

With seeds 1 and 2 as well the trial gets 136 of 136 right.

## Causes, and a trial that mends them

[layers_and_fins_trial.py](layers_and_fins_trial.py) writes it into `round_body.py` of a checkout with both commits.

1. `_meeting`: the outline left last counts again only once the way was 0.2% (`_PLAY`) away from it. A thinner layer never gets that far. Now half of the farthest distance is enough.
2. `left_around`: the edges and tips of the fins fill all 24 sectors and add up to more than 5%. Now 72 sectors, and each triangle counts in every direction that it covers.
3. Skin that is left is refused only if it also spans more than half of the body or reaches past its ends. A ring that lies apart around a short part of the body stays with the estimate, as fins do.
4. The way is compared with dots on the other outline. Along two faces that lie on each other the distance to the dots shrinks slowly, so the way went on past the corner, sometimes up to the axis. Now it is compared with the outline itself. What lies behind counts as passed: where a sleeve begins at a joint, three solids meet, and the way went around in circles.
5. The reader drops triangles that two solids share. What is left can run along one flat face and back along the other one. `_without_spikes` takes such ways out.
6. For fault 5: `self._longest = longest` in `MeshBody.__init__`, before `_split`. Then this update doesn't need UPD-212.

With the trial: all of `other_solids.py` right, and the three bodies in it that must be refused are; layers of 2 to 5 mm, sleeves, bands, nozzles, five solids and noses wider than the tube at 1.5 GHz 0.0 dB off and every look within 3 dB; the 14 rockets of the first list right, with a coated nose 0.0 dB off; the session's 14 tests pass. Rockets of one solid keep their outline: the same line within 1e-15, but without the points of no distance at the tip of irregular meshes. The search takes as long as before. The trial has not run through GRIM's complete tests.

## Not faults of this update

- Layers thinner than 0.1% of the length are left out of the body, and 72 to 76% of looks are within 3 dB, the same as in `main`. The estimate takes both ends of the layer for full edges. That belongs to the low steps of the edge rule, UPD-212.
- The joint between two solids still counts as an edge in the estimate alone, without the check box.
- **The axis of the body beside the origin of the mesh**, also in `main` and with one solid. The session reported it, and [beside_origin.py](beside_origin.py) confirms it for 24, 36 and 72 sides: with 0.15 to 0.3% of the body's length between them (2.4 to 4.8 mm on 1.6 m) no round body is found. With 0.02 to 0.12% it comes out 0.04 to 0.23% too short, and single looks at 1.5 GHz are up to 4.8 dB off, nearly all within 3 dB. On the origin, and from 0.4% on, it is right. The cause: `_straight` moves an axis within 0.2% onto the origin, and corners may lie only 0.1% off the axis. The fix waits for the owner's word, because it is a fault of its own.
- If two solids share the points at the rim of their joint but not its triangles, GRIM turns the inner side of the sleeve around, and then finds no round body. `main` does the same. Rare, and it never gives a wrong number.
