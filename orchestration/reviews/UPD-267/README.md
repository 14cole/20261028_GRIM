# UPD-267, PO Solver: a small part beside a long edge no longer weakens the whole edge

PO Solver session, commits `faee3ed3` and `ece6f97e`. In review since 2026-12-30. It corrects the fault on [this page](../PO_any_solids/README.md): GRIM judged each side of a triangle at its middle only, and CAD draws the long straight edge of a wing or plate as one side.

**Result so far: right, but not complete.** The update cures the fault it was written for. While I read it I found a second one of the same kind, which it leaves as it is. One line cures that too; it went to the session at 21:35 UTC.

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

If a solid of its own covers the middle of a long ROUNDED edge, the whole edge is missing. The usual case is one straight wing that is drawn as one solid from tip to tip through a fuselage. It is in `main` since UPD-235, and my reviews of that update and of the first fault had missed it: my random vehicles never had such a wing. Sharp edges are not concerned.

Fuselage 150 mm in diameter and 1.7 m long, wing 1200 x 250 x 12 mm with a half-round front edge, bare metal, PO alone, elevations 0, 10 and 20, against the same wing with a corner on each strip at both sides of the fuselage ([`wing_through_body.py`](wing_through_body.py)):

| | The front edge counts | 1 GHz | 2 GHz | 3 GHz |
| --- | --- | --- | --- | --- |
| `main` and UPD-267, VV | 0.00 instead of 1.01 | 13 of 273 looks over 3 dB off, up to 12 dB | 9 of 258, 10 dB | 10 of 235, 13 dB |
| `main` and UPD-267, HH | | 47 of 273, 31 dB | 37 of 265, 13 dB | 22 of 245, 12 dB |
| with the line below, VV | 1.01 | none, at most 1.4 dB | none, 1.9 dB | 3 of 236, 4.2 dB |
| with the line below, HH | | none, 1.1 dB | none, 2.1 dB | 2 of 244, 3.4 dB |

A complete run in the tab at 1 GHz shows the same. "Solve the round body with GHOST" doesn't help, because the wings stay with PO: with it 31 of 539 looks in VV and 56 of 543 in HH are over 3 dB off, by up to 16 and 15 dB. With the line none is, at most 2.4 dB.

**The line,** in `_pieces_flat` of `small_roundings.py`, behind `some = bends[middle[bends] == bends]` ([patch](covered_middle.diff)):

```python
        beside[np.setdiff1d(middle[bends], some)] = True
```

A covered middle says nothing about the edge. So the nearest piece that isn't covered speaks for the side, as where something stands beside the middle.

**Until it is corrected:** draw each half of the wing as a solid of its own that ends inside the fuselage. Measured on the same body in `main`, with halves that begin 0, 30 and 70 mm beside the middle of the fuselage: the edge counts in full, at 1 GHz no look is over 3 dB off, and at 3 GHz 2 to 7 of 480 are. Or give the wing more corners along the span: with 20 rows of triangles the edge counts in full, with 10 rows not quite.

## Checked so far

| What | Result |
| --- | --- |
| The change, read completely, with the guide and the four new tests | no fault besides the one above |
| All tests on Windows: 113 test files, 14 checks of the running window; 3,463 random actions | passed, no error |
| `test_assembly_mesh` (98 tests) with the line above | passed |

## Start

```
python wing_through_body.py CHECKOUT [GHZ=1,2,3] [SPAN=1200] [THICK=12] [SHARP] [COATED] [HALVES=MM] [ROWS=N]
python covered_middle.py CHECKOUT [GHZ=1.5] [ROUND=3] [levels]
python strips_random.py CHECKOUT SEED COUNT [GHZ=1,3] [coated] [show]
```
