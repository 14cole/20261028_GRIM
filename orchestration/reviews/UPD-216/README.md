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

## Found on 2026-12-30: some solids drawn through each other are refused

**Corrected in [UPD-266](../UPD-266/README.md).** My review had bodies whose solids touch, stand apart or lie inside each other, but none whose solids go into each other by a few millimeters at a joint. GRIM (`main` b0a1b1e3 and fa0b7e5e) then refuses some of them: "The round parts of this mesh lie apart: the longest is 1.7 of 1.753 meters long. Draw them so that they touch." No number is wrong. The board had named the check box as a way around the faults at joints, without this restriction.

A tube 1.7 m long and 0.2 m across, the other solid 0 to 100 mm inside ([`into_each_other.py`](into_each_other.py)):

| | Found in `main` | Refused in `main` |
| --- | --- | --- |
| Nose cones of 15, 30 and 45 degrees per side | every depth | |
| Nose cone of 60 degrees | up to 3 mm, and 100 mm | 5 to 40 mm |
| Boat tail of 10 degrees | up to 8 mm | 12 to 100 mm |
| Boat tail of 20 degrees | up to 5 mm | 8 to 100 mm |
| Boat tail of 30 degrees | up to 3 mm, and 100 mm | 5 to 40 mm |
| Boat tail of 45 degrees | up to 2 mm, and 40 and 100 mm | 3 to 20 mm |
| Flares of 15, 30 and 45 degrees | every depth but one | 45 degrees, 40 mm: both rear faces lie in one plane |

Also refused: a flare of 10 to 60 degrees drawn as a full solid with the tube through it and both rear faces exactly in one plane, if the file holds double precision (Exodus; an STL file's rounding happens to help), and a sleeve 5 mm high and 0.3 m long drawn that way in any file ([`flush_at_rear.py`](flush_at_rear.py)). **Drawn as in CAD, as a hollow flare, ring or sleeve around the tube, every one of these is found.**

If such a flare is 1 mm longer than the tube, `main` follows the end of the tube instead of the flare's: up to 2.9 dB in VV and 2.3 dB in HH off GHOST's exact solution at 3 GHz ([`refused_in_tab.py`](refused_in_tab.py)).

**Cause**, both in `_meeting` of `round_body.py`:

1. The way along one outline "meets" the end ring of the other solid, which lies within the play of the first one's skin, although the other outline only goes on inside of the first solid from there.
2. For the outline that was left last, the play is half of the largest distance between the two. Where two faces lie on each other all the way this is rounding noise (1e-17), and the way hops between the two solids along the common plane until it gives up.

**A remedy that I tried**, [`overlap_trial.diff`](overlap_trial.diff), 24 lines more in `round_body.py`: another outline is not met where it goes on inside of the present solid, and the play never falls below 2e-6 of the length.

| | `main` | Trial |
| --- | --- | --- |
| The table above, 121 cases | 25 refused | all found |
| Flares, rings and sleeves flush at the rear, 64 cases | 16 refused | all found |
| 200 random rockets of two to four solids that touch, stand apart, sit sideways or go up to 20 mm into each other ([`rockets_found.py`](rockets_found.py), seed 1) | 13 refused | all found; in both versions two sharp tips that stand 1 to 2 mm sideways come out 2.5 and 5.2 mm short |
| Whole runs of the tab at 3 GHz: boat tail of 20 degrees 12 mm inside, cone of 60 degrees 8 mm inside, flush flare | two refused | 0.0 dB off the exact solution |
| The flare 1 mm longer than the tube | up to 2.9 dB off | 0.0 dB |
| Every check of round bodies and of bodies of several solids in [`po_solver_all.py`](../../checks/po_solver_all.py), 24 of them | | none worse; in the six random ones no body is wrong |

### Left after UPD-266: an end a little wider than the tube

Of 400 random rockets UPD-266 still refuses one: a boat tail whose base stands 0.2 mm out around the tube and goes 0.7 mm into it. The way along the boat tail meets the tube first where it goes down into it, which is no joint, and finds nothing behind it.
[`wider_end.py`](wider_end.py): a boat tail of 23 degrees on a tube of 1.35 m, its base 1 mm narrower to 2 mm wider than the tube, 0 to 12 mm inside, 91 cases. [`wider_end.diff`](wider_end.diff), four lines behind the first crossing in `_meeting`: a crossing where the other solid goes on inside of the present one is passed over, up to the next one.

| | `main` | UPD-266 | With the four lines |
| --- | --- | --- | --- |
| The 91 cases | 18 refused | 5 refused | all found |
| Five other settings: boat tails of 8, 12 and 45 degrees, nose cones of 30 and 60 degrees, 455 cases | not run | 11 refused | all found |
| [`into_each_other.py`](into_each_other.py), [`flush_at_rear.py`](flush_at_rear.py) | 25 and 16 refused | all found | all found |
| The 400 rockets of [`rockets_found.py`](rockets_found.py), seeds 1 and 2 | 28 refused, 2 off | 1 refused, 2 off | the same 2 off, none refused |
| 200 more, seed 3 | not run | none refused, 2 off | none refused, the same 2 off |

Nowhere is an outline wrong because of it. It can wait for the next change of this search.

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
    python -W ignore into_each_other.py CHECKOUT [SIDES=72] [ROWS=9]
    python -W ignore flush_at_rear.py CHECKOUT
    python -W ignore rockets_found.py CHECKOUT SEED COUNT
    python -W ignore refused_in_tab.py CHECKOUT [GHZ=3]
    python -W ignore wider_end.py CHECKOUT [LENGTH=1.35] [RADIUS=88] [LEAN=23] [SIDES=48] [front]
