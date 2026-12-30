# UPD-266: "Solve the round body with GHOST" takes solids that go into each other

PO Solver session, commits `c326435c` and `1a7da153`, on top of [UPD-265](../UPD-263/README.md). Reviewed on 2026-12-30. The two faults are those that I had found and passed on ([page](../UPD-216/README.md#found-on-2026-12-30-some-solids-drawn-through-each-other-are-refused)).

**Result: right.** A nose cone, a boat tail or a flare may now go into the tube as far as it likes. No number was wrong before, except for a flare that is a millimeter longer than its tube: there the outline followed the end of the tube.

## Before and now

| | Before | Now |
| --- | --- | --- |
| Nose cones, boat tails and flares that go 0 to 100 mm into a tube of 1.7 m, 121 cases ([`into_each_other.py`](../UPD-216/into_each_other.py)) | 25 refused | all found, each outline right |
| Flares, rings and sleeves with the tube through them, both rear faces in one plane, 64 cases ([`flush_at_rear.py`](../UPD-216/flush_at_rear.py)) | 16 refused | all found |
| A flare of 30 degrees that is 1 mm longer than the tube, 3 GHz ([`refused_in_tab.py`](../UPD-216/refused_in_tab.py)) | up to 2.9 dB off in VV and 2.3 dB in HH | 0.0 dB |
| 200 random rockets of two to four solids, up to 20 mm into each other ([`rockets_found.py`](../UPD-216/rockets_found.py), seed 1) | 13 refused, 2 up to 5.2 mm off | the same 2 off, none refused |
| 200 more, up to 60 mm into each other (seed 2) | 15 refused | 1 refused |

Whole runs in the tab at 3 GHz, against GHOST's exact solution: a boat tail of 20 degrees 12 mm inside, a cone of 60 degrees 8 mm inside, a flush flare and the longer flare are all 0.0 dB off.

## Checked

| What | Result |
| --- | --- |
| The change, read completely, with the two guides and the new test | no fault found. It is the remedy that I had tried, written shorter |
| The 21 wide checks of round bodies and of bodies of several solids in [`po_solver_all.py`](../../checks/po_solver_all.py), on a Windows computer, together with [UPD-264](../UPD-264/README.md) | all right. The 130 lines of levels are word for word those of the version before; 777 random bodies, none wrong or refused |
| All tests on Windows and on Linux, with UPD-263 to 265: 113 files, 14 checks of the running window; 4,288 random actions in all tabs on Windows | passed, no error |
| 6,095 random actions on Linux | no error |
| `test_assembly_round_body` (21 tests) on Python 3.11 and 3.13 | passed |
| The PO Solver's three test files on UPD-266 without UPD-264 | passed |

## What stays

- **An end 0.1 to 2 mm wider than the tube that goes into it:** 16 of 546 such boat tails and nose cones are still refused, and 1 of 600 random rockets. [Four more lines](../UPD-216/README.md#left-after-upd-266-an-end-a-little-wider-than-the-tube) find them all; they can go into the next change of this search.
- **Very fine skins with fins of a few large triangles** are refused, as before: from about 60,000 triangles on, or a fine nose on a coarse tube. The PO Solver session found this itself; its remedy comes as the next update.
- A sharp tip that stands 1 to 2 mm sideways comes out up to 5 mm short, as before.

## Start

The scripts stand in [`UPD-216`](../UPD-216/), the first lines of each say the rest:

    python -W ignore into_each_other.py CHECKOUT
    python -W ignore flush_at_rear.py CHECKOUT
    python -W ignore refused_in_tab.py CHECKOUT
    python -W ignore rockets_found.py CHECKOUT 1 200          (seven minutes)
    python -W ignore rockets_found.py CHECKOUT 2 200 MOST=60
