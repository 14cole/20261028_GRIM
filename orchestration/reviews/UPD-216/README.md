# UPD-216, PO Solver: "Solve the round body with GHOST" takes all of a body that is drawn as several solids

`main` solves only the longest of the solids and leaves the rest to the estimate (fault 2 of the [second review](../../cross_review/results/second_round/po_solver.md)). The update takes them all. It went back to the session three times:

| Commit | Correction | Found by |
| --- | --- | --- |
| `0611442e` | Solids that share points at their joint were left out | my first check |
| `88f17571` | Thin layers, many fins, ring wings and noses wider than the tube: refused, or the run stopped | my second check, with [a trial](layers_and_fins_trial.py) |
| `2ef97cb7`, `4392375c` | Fins that are one solid with the tube turned into a disc around the whole body; the smaller points below | the [fifth review](../../cross_review/results/fifth_round/po_solids.md) and [Codex](../../cross_review/results/codex_second_round/README.md) (R11) |

**Result on 2026-12-30: right.** In `main` since that day, together with UPD-212, 232, 235 and 240.

## The last correction, checked with new bodies

"Before" is 88f17571 with the other open updates, "now" the same with 2ef97cb7 and 4392375c. Every outline is compared with the one that the mesh was made from.

| | Before | Now |
| --- | --- | --- |
| Random rockets, fins one solid with the tube ([`t6.py`](../../cross_review/results/fifth_round/scripts/po_solids/t6.py) `split`) | 91 of 251 wrong | 0 of 301 |
| The same, everything one solid (`t6.py whole`) | 38 of 400 wrong | 0 of 400 |
| Codex's 1,720 finned bodies ([`round_survey.py`](../../cross_review/results/codex_second_round/scripts/round_survey.py)) | 31 of the first 500 wrong | 0 wrong, 0 not found |
| Random rockets of several solids ([`random_solids.py`](random_solids.py), two seeds) | 115 of 115 right | 120 of 120 |
| Random rockets like those from CAD, with couplers, bands, sleeves and fins (`gen.py`, `genc.py`) | 58 of 59 right | 69 of 69 |
| The same with longer inner parts | 86 of 87 right | 84 of 84 |
| Bands with sloped faces that reach into the tube ([`sloped_bands.py`](sloped_bands.py)) | 31 of 35 right, 2 refused | 43 of 43 |
| Rockets turned in space, seed 105 of `gen.py` and 320 of `genc.py` | refused | right |

Levels at 1.5 GHz, looks within 3 dB in VV / HH:

| | Before | Now |
| --- | --- | --- |
| Nose and tube with a conduit 15 mm high and 60 mm wide (`t18.py 1.5 15 60`), against the same body as one solid | 62 / 49% | 100 / 98% |
| Skirt that is one solid with its fins (`t19.py`), against the same parts as solids of their own | 80 / 56% | 98 / 98% |
| Four rockets with sloped bands, against GHOST's exact solution of the true outline | the run can stop | 100 / 100%, 0.0 dB off |

As before, all right: steps, layers, ring wings, coated noses, bodies beside the origin of the mesh, open pipes and flat strips. The search takes the same time (4 s for 82,000 triangles in six solids) and memory. The session's tests pass on Python 3.11 and 3.13.

## What stays

- **Parts that go around more than half of the body count as a full ring.** [`one_surface.py`](one_surface.py) draws 180 rockets as one closed surface with fairings, strakes, conduits and fins. Where the parts cover less than half of the directions, 157 of 158 outlines are right. The other one is 0.8 mm too wide along a conduit 2.6 mm high. Above half, 14 of 22 follow the fairing instead of the body.
- Refused: a plate 5 mm or more off the wall of an open tube, a hub behind a plate, a nose that stands off the tube.
- Coarse spheres (32 sides or fewer) turned away from the axes of the mesh are often not found, as in `main` (measured by the session).
- Layers thinner than 0.1% of the length are left to the estimate, as in `main`.

## Start

    python -W ignore one_surface.py CHECKOUT SEED COUNT
    python -W ignore sloped_bands.py CHECKOUT SEED SECONDS [levels GHZ]
    python -W ignore search_time.py CHECKOUT [TRIANGLES ...]
    python -W ignore random_solids.py CHECKOUT SEED COUNT [SECONDS]
    python -W ignore other_solids.py CHECKOUT
    python -W ignore step_down.py CHECKOUT
