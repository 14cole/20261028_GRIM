# UPD-267, PO Solver: a small part beside a long edge no longer weakens the whole edge

PO Solver session, commits `faee3ed3`, `ece6f97e` and `48894be7` ([first](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8234846911) and [second submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8237086631)). Reviewed on 2026-12-30. It corrects the fault on [this page](../PO_any_solids/README.md): GRIM judged each side of a triangle at its middle only, and CAD draws the long straight edge of a wing or plate as one side.

**Result: right.** It corrects two faults of `main` with long straight edges. A small part beside the middle of such an edge weakened all of it. Another solid over the middle of a rounded one took it away; I found that while reviewing the first version, and the third commit cures it.

## What the update does

| Plate 300 x 1000 mm, small part at the middle of the span | The front edge counts: `main` | with UPD-267 | Levels over 3 dB off, `main`, VV / HH | with UPD-267 |
| --- | --- | --- | --- | --- |
| Post 5 mm behind the edge, 1 GHz | 0.50 | 0.99 | 10 / 37%, up to 9 / 5 dB | none, at most 0.2 dB |
| the same, 3 GHz | 0.00 | 0.97 | 10 / 18%, 14 / 5 dB | none, 0.9 dB |
| Post 12 mm behind it, 1 GHz | 0.26 | 0.98 | 14 / 40%, 15 / 5 dB | none, 0.3 dB |
| Pocket 10 mm deep, 5 mm behind it, 1 GHz | 0.46 | 0.99 | 6 / 14%, 6 / 3 dB | none, 0.0 dB |
| Half-round edge, plate 6 mm thick, post 2 mm behind it, 1.5 GHz | 0.00 | 1.00 | 12 / 55%, 14 / 12 dB | none, 0.4 dB |
| the same, 3 GHz | 0.00 | 1.01 | 6 / 46%, 10 / 10 dB | none, 0.9 dB |

"Off" compares the plate as drawn with the same plate with one more corner on that edge ([`post_on_edge.py`](../PO_any_solids/post_on_edge.py)). Against a full-wave solution (a solver that I wrote for these reviews, not part of GRIM), sharp plate at 1 GHz:

| | Looks within 3 dB in HH, `main` | with UPD-267 | in VV |
| --- | --- | --- | --- |
| Post 5 mm behind the edge | 41%, typically 3.5 dB off | 66%, 1.3 dB | 7 and 12%, typically 8 to 9 dB off |
| Post 12 mm behind it | 35%, 3.6 dB | 66%, 1.2 dB | 6 and 11%, 9 dB |

VV near the plane of so thin a plate is what PO alone can't do, with or without this update.

## The second fault: another solid covers the middle of a rounded edge

If a solid of its own covered the middle of a long ROUNDED edge, the whole edge was missing. The usual case is one straight wing that is drawn as one solid from tip to tip through a fuselage. This was in `main` since UPD-235, and my reviews of that update and of the first fault had missed it: my random vehicles never had such a wing. Sharp edges were not concerned.

Fuselage 150 mm in diameter and 1.7 m long, wing 1200 x 250 x 12 mm with a half-round front edge, bare metal, PO alone, elevations 0, 10 and 20, against the same wing with a corner on each strip at both sides of the fuselage ([`wing_through_body.py`](wing_through_body.py)):

| | The front edge counts | 1 GHz | 2 GHz | 3 GHz |
| --- | --- | --- | --- | --- |
| `main` and the first version, VV | 0.00 instead of 1.01 | 13 of 273 looks over 3 dB off, up to 12 dB | 9 of 258, 10 dB | 10 of 235, 13 dB |
| `main` and the first version, HH | | 47 of 273, 31 dB | 37 of 265, 13 dB | 22 of 245, 12 dB |
| UPD-267 complete, VV | 1.01 | none, at most 1.4 dB | none, 1.9 dB | 3 of 236, 4.2 dB |
| UPD-267 complete, HH | | none, 1.1 dB | none, 2.1 dB | 2 of 244, 3.4 dB |

The same wing with a coating (113 + 38j ohm):

| | The front edge counts | 1 GHz | 2 GHz | 3 GHz |
| --- | --- | --- | --- | --- |
| `main` and the first version, VV | 0.00 instead of 1.01 | 34 of 267, 12 dB | 4 of 232, 5 dB | 9 of 218, 11 dB |
| `main` and the first version, HH | | 56 of 271, 21 dB | 45 of 260, 12 dB | 23 of 229, 12 dB |
| UPD-267 complete, VV | 1.01 | none, 1.7 dB | none, 2.9 dB | 2 of 215, 4.5 dB |
| UPD-267 complete, HH | | none, 1.0 dB | none, 2.8 dB | none, 2.0 dB |

A pod over the middle of a half-round front edge does the same (plate 6 mm thick, 1.5 GHz, [`covered_middle.py`](covered_middle.py)): the edge counts 0.00 instead of 0.98, and up to 15 of 61 looks are over 3 dB off, by up to 15 dB. With the complete update the edge counts in full, one look of 244 is over 3 dB off (3.5 dB).

**Forty random vehicles** ([`strips_random.py`](strips_random.py), seed 1): a tube with a nose, one straight wing through it at any height, up to three pods on, under or around the wing's edges, every part a solid of its own. Levels within 30 dB of the peak that are more than 3 dB from the same vehicle with 90 corners along the span:

| | VV, 1 GHz | HH, 1 GHz | VV, 3 GHz | HH, 3 GHz | Vehicles whose edges are more than 0.1 off |
| --- | --- | --- | --- | --- | --- |
| `main` | 326 of 4,511 | 445 of 4,505 | 68 of 3,264 | 132 of 3,190 | 35 of 40 |
| the first version | 227 | 434 | 59 | 131 | 24 |
| UPD-267 complete | 8 | 17 | 3 | 8 | 1 |

Forty other vehicles (seed 2) show the same: bare, 1,042 of about 15,900 levels more than 3 dB off before and 21 now; coated, 922 of about 15,400 before and 14 now.

A complete run in the tab at 1 GHz shows it too. "Solve the round body with GHOST" doesn't help, because the wings stay with PO: with it 31 of 539 looks in VV and 56 of 543 in HH are over 3 dB off, by up to 16 and 15 dB. With the complete update none is, at most 2.4 dB.

**The third commit** is one line in `_pieces_flat` of `small_roundings.py`, behind `some = bends[middle[bends] == bends]`, with a test and a sentence in the guide:

```python
        beside[np.setdiff1d(middle[bends], some)] = True
```

A covered middle says nothing about the edge. So the nearest piece that isn't covered speaks for the side, as where something stands beside the middle.

**In older versions:** draw each half of the wing as a solid of its own that ends inside the fuselage. Measured on the same body in `main`, with halves that begin 0, 30 and 70 mm beside the middle of the fuselage: the edge counts in full, at 1 GHz no look is over 3 dB off, and at 3 GHz 2 to 7 of 480 are. Or give the wing more corners along the span: with 20 rows of triangles the edge counts in full, with 10 rows not quite.

## Checked

| What | Result |
| --- | --- |
| The change, read completely, with the guide and the five new tests | right |
| All tests on Windows: 113 test files, 14 checks of the running window; 4,396 random actions | passed, no error |
| The same on Linux: 127 files | passed |
| `test_assembly_mesh` (99 tests) on Python 3.13 too | passed |
| 58 random bodies of other kinds, with bounces ([`alone_or_together.py`](../UPD-257/alone_or_together.py)) | the same numbers as `main` |
| All 54 checks of the PO Solver from earlier reviews ([`po_solver_all.py`](../../checks/po_solver_all.py)) | all ended by themselves, with the numbers of `main` but for two small changes: a coated fin by at most 0.2 dB, and a small rounded block (4 x 1.5 x 0.6 in), where the share of levels within 3 dB of the sharp block moves by up to 5 percentage points, down at 1.5 and 6 GHz and up at 10 GHz, and the mean by at most 0.1 dB. Checks that end after a fixed time listed other numbers of bodies; the same bodies read the same |
| 140 more random vehicles, drawn as one solid and as several ([`any_solids.py`](../PO_any_solids/any_solids.py), seeds 5 and 6) | 25 of about 98,800 levels more than 3 dB apart, `main` 81. In the worst vehicle, with a pod, 50 of 792 levels became none |
| Bodies without such edges, tubes, noses and balls ([`no_edge.py`](../PO_any_solids/no_edge.py)) | the same as `main` |
| A post on the long strips of a tube with a cone and a tail ([`post_on_strips.py`](../PO_any_solids/post_on_strips.py)) | no level over 3 dB off, `main` none either |
| Time to find the edges ([`long_time.py`](../PO_any_solids/long_time.py)) | tube of 360 strips 0.54 -> 0.65 s, with four fins 0.95 -> 1.61 s, others hundredths; memory the same |

## What stays

- **A few vehicles keep single levels that are 3 to 9 dB off,** most of them 20 dB or more below the peak. `main` has them too: number 39 above keeps 16 such levels, up to 6.5 dB, `main` 17, up to 8.6 dB. Its wing has a front 19 mm deep, drawn in only 6 steps. GRIM then finds a further weak edge behind the front, from the way in which it averages the bend of the skin over neighboring triangles. More steps in the rounding help.
- **Looks exactly in the plane of the wing, at elevation 0:** where a fuselage or a pod hides the edge from one side of the wing only, rounding decides piece by piece which side counts. This makes weak levels jump, by up to 20 dB in number 28 above. `main` does the same. It is a fault of its own, on [this page](../PO_level_looks/README.md).

## Start

```
python wing_through_body.py CHECKOUT [GHZ=1,2,3] [SPAN=1200] [THICK=12] [SHARP] [COATED] [HALVES=MM] [ROWS=N]
python covered_middle.py CHECKOUT [GHZ=1.5] [ROUND=3] [levels]
python strips_random.py CHECKOUT SEED COUNT [GHZ=1,3] [coated] [show] [ONLY=NUMBER,...]
```
