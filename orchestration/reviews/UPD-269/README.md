# UPD-269, PO Solver: a boat tail or nose cone a little wider than the tube it goes into is found

PO Solver session, commit `26fb41d7`, [submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8238556510). Reviewed on 2026-12-30 and 31, in `main` since 2026-12-31.

**Result: right.** It takes over [four lines of mine](../UPD-216/wider_end.diff) unchanged, adds a test, and corrects three sentences of the method guide.

If the wide end of a boat tail or nose cone is 0.1 to 2 mm wider than the tube and goes a few millimeters into it, "Solve the round body with GHOST" sometimes said that the round parts lie apart. The search follows the outline of the end to the place where it meets the tube, and stopped where the end goes down into the tube. It now passes over that place. Only bodies that were refused before change.

## Checked

| What | Result |
| --- | --- |
| The change, read completely, with its test and the guide | right |
| Ends 1 mm narrower to 2 mm wider than the tube, 0 to 12 mm inside, slopes of 10, 23, 40 and 60 degrees, front and rear ([`wider_end.py`](../UPD-216/wider_end.py)) | 727 of 728 right, none wrong. One is still refused: a boat tail of 60 degrees that is 0.3 mm wider and goes 0.3 mm into the tube. `main` before refuses 5 of the 91 boat tails of 23 degrees and 2 of the 91 of 60 degrees |
| Solids that go into each other ([`into_each_other.py`](../UPD-216/into_each_other.py)) and that end flush ([`flush_at_rear.py`](../UPD-216/flush_at_rear.py)); rockets of the usual kinds ([`rockets_found.py`](../UPD-216/rockets_found.py), 12); large fins on very fine skins ([`fine_skin_large_fins.py`](../UPD-216/fine_skin_large_fins.py), 6) | all right |
| `test_assembly_round_body` on Python 3.13 | 23 tests pass |
| All tests on Windows, together with [UPD-268](../UPD-268/README.md): 113 test files, 14 checks of the running window; 4,300 random actions | passed, no error |

## The guide

Three sentences on round bodies named VV and HH after the axis of the body: the fillet of 0.38 wavelengths, the table for a nose with a shoulder, and the wave that runs along the skin. In the tab VV is vertical, along z. For a body that lies along x or y, the field in the plane of its axis is HH at elevation 0. The guide now says so in all three places.

## Start

```
python ../UPD-216/wider_end.py CHECKOUT [LENGTH=1.35] [RADIUS=88] [LEAN=23] [SIDES=48] [front]
```
