# UPD-272, PO Solver: looks in the plane of a wing, and rays beside the foot of a fin

PO Solver session, commit `46df0dfe`, on top of [UPD-271](../UPD-271/README.md), [submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8241445302). Reviewed on 2026-12-31.

**Result: right.** Both changes take a chance of rounding out of the results. At elevation 0, where most cuts are taken, single weak levels of a vehicle with a level wing no longer jump. The same body turned about its axis together with the radar returns the same. Neither brings results closer to full wave on average.

## What the update does

It is my two patches without a change in the program: [`half_each.diff`](../PO_level_looks/half_each.diff) and [`rounding.diff`](../../cross_review/results/po_codex/rounding.diff).

1. **Looks in the plane of a wing.** Both faces beside its front edge are equally near there. Rounding chose one of them, piece by piece, and GRIM asked only over that one whether a body or a pod hides the edge. Now each counts half: the mean of a look from just above the plane and one from just below. The session added looks from behind to the test.
2. **Rays beside the foot of a fin.** Triangles that touch a fin get more rays. Where one touches it at its farthest corner only, two equal distances are compared, and the last digit decided. The limit is larger by a billionth now. Found by Codex ([R6 of its thirteenth review](../../cross_review/results/po_codex/README.md)).

## Looks in the plane of a wing

[`level_looks.py`](../PO_level_looks/level_looks.py): random vehicles with a level wing and up to three pods, elevation 0 against the mean of the fields a thousandth of a degree above and below. A real body returns the same at all three. Levels within 30 dB of the peak, 1 and 3 GHz:

| | Before | | Now | |
| --- | --- | --- | --- | --- |
| | more than 1 dB off | more than 3 dB off | more than 1 dB off | more than 3 dB off |
| Seed 1, 24 vehicles, about 4,800 levels | 52 | 10 | 11 | 2 |
| Seed 2, 40 vehicles, about 8,000 levels | 65 | 10 | 20 | 1 |
| Seed 3, 40 vehicles, about 7,800 levels | 40 | 2 | 15 | 2 |
| Seed 4, 30 vehicles, about 6,100 levels, new | 44 | 1 | 12 | 0 |

**Nothing else changes.** [`same_fields.py`](same_fields.py) runs a script of the earlier reviews on both versions and compares every field that the PO Solver returns:

| Bodies | Runs | Looks | In the plane of a face, of these changed | Other looks changed |
| --- | --- | --- | --- | --- |
| Tubes with a wing and pods ([`strips_random.py`](../UPD-267/strips_random.py), new seed) | 20 | 2,440 | 495 of 1,286, up to 4.1 dB | 0 |
| Solids stacked on each other with rings and coatings ([`rings_and_coatings.py`](../UPD-235/rings_and_coatings.py), new seed) | 52 | 9,360 | 0 of 222 | 0 |
| A rocket with low steps ([`low_steps_many.py`](../UPD-261/low_steps_many.py), new seed) | 3 | 165 | 0 of 9 | 0 |

## Turned with the radar

| Most that a level changes | 3 GHz | 5 GHz | 10 GHz |
| --- | --- | --- | --- |
| Codex's drawing A, 96 x 8 inches with four fins, turned by 7 degrees, `main` | 0.25 dB | 0.44 dB | 1.3 dB |
| the same now | 0.000000003 dB | 0.000000002 dB | 0.000000001 dB |
| 32 random finned rockets, before | 0.65 dB | 0.94 dB | 0.80 dB |
| the same now | 0.51 dB | 0.94 dB | 0.83 dB |
| the same rockets, every piece with rays of its own, before | 0.51 dB | 0.94 dB | 0.48 dB |
| the same now | 0.51 dB | 0.94 dB | 0.48 dB |

These random rockets don't show the second change: with rays of their own, every line of both runs is the same. Codex's drawing does, because triangles of its tube touch the fins at their farthest corners.

What is left in random rockets has two other causes, both known and small. Bodies of more than 20,000 pieces share their shadow rays by a grid along the axes of the mesh, which doesn't turn with the body. And of two equally long sides of a triangle rounding chooses the one that is halved. I tried a rule for that in [the review of Codex's finding](../../cross_review/results/po_codex/README.md): turned rockets then agree, but no level comes nearer to the truth, and all bodies would change by some tenths of a dB. Not worth it.

## Checked

| What | Result |
| --- | --- |
| The change, read completely, with its tests and the guide | right; byte for byte my patches |
| Both new tests on `main` | fail there, as they should |
| All tests on Windows, together with UPD-271: 113 test files, 14 checks of the running window; 4,540 random actions | passed, no error |
| The same on Linux: 127 of 127 files; 4,662 random actions | passed, no error |
| `test_assembly_mesh` on Python 3.13 | 101 tests pass |
| Looks and turned rockets again on Windows | as here |

**What stays:** a pod whose top lies exactly in the plane of the wing's lower face, and which sticks out behind the wing. The ray itself runs in a face there. The two levels of seed 1 and the two of seed 3 are such cases.

## Start

```
python same_fields.py CHECKOUT OUT.pkl SCRIPT [ARGS ...]     SCRIPT relative to orchestration/reviews
python same_fields.py compare OLD.pkl NEW.pkl [show]
```
