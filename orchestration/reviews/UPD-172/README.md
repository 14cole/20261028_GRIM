# UPD-172: a cleaner 3-D view

- **Version:** `31f0ebdf`, from the Assembly session. The owner chose it from four recommendations, the session says.

**State: right, and merged into `main` as `4ddf8628`.**

## What is new

- **Many points get smaller dots**, so that the body stays visible. Up to 60 points of a vehicle keep their size. From 300 points on, the dots are smallest.
- **The 3-D view has a label only when something needs a look:** "NOT ALL ON THE SURFACE" or "OUT OF DATE • INPUTS CHANGED". The labels that everything is fine are gone.
- **The title names the vehicle's file**, such as "Vehicle: rocket (not saved)". A very long name loses its middle, not its end.

No calculation is touched.

## Checked

The code and its tests read in full, and a script in GRIM's window: [clean_view.py](clean_view.py).

| | Result |
| --- | --- |
| 1 to 10,000 points on the body of a rocket | the size is right, and at most 29 percent of the body lies behind dots |
| Clicks on dots and on the body between them, with Windows set to 100, 125 and 150 percent | the right part is picked each time |
| Both labels, while files, entries and parts change | they come and go when they should |
| The title of a new, saved, changed and opened vehicle, with names of up to 150 letters, in every theme | right |
| More than 700 random steps | no error |

## Tests

The figures stand on the page of [UPD-171](../UPD-171/README.md#tests).
