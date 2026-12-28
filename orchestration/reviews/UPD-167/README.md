# UPD-167: strict checks, library records and mesh registration removed

- **Version:** `0def5975`, from the Assembly session. The owner approved it, the session says, on the condition that no result changes.

**State: right, and merged into `main` as `63e52116`.**

## What is new

- **Gone from the Assembly tab:** the strict profile under **Placement tolerances** with its records for each response file, and the row on the body's page that registered a mesh. About 4,000 lines of code went with them.
- **Everything stays that decides whether a result can be computed:** missing channels or angles, the same feature twice, conventions that contradict each other. The warnings about features that no look sees, slanted looks and sampling stay, too.
- A saved vehicle that still has the strict settings opens as before. They no longer do anything.

## Checked

The code and its tests read in full, and two scripts: [same_builds.py](same_builds.py) and [strict_saved.py](strict_saved.py).

| | Result |
| --- | --- |
| 1,728 random vehicles built with the version before and with this one | every number, every refusal and every warning that is left is the same |
| Vehicles saved with the strict settings switched on | open, and build the same field |
| The two notes for the record that are gone | only told that a library record was missing, and that body and mesh share their axes |

## For later

A few styles in the themes and one name in GHOST's file reader are no longer used. They do no harm, and the files belong to all tabs.

## Tests

Tested together with UPD-164 to 170, as they are in `main` now. The figures stand on the page of [UPD-164 to 166](../UPD-166/README.md#tests).
