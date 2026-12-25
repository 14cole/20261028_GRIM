# UPD-059: "Estimate from mesh" for a body with a coating on a part of its skin

Commit `5257def2` on the Assembly branch, on top of the six updates of `../UPD-057_058`. The coated part is given as a second mesh.

State: under review. The own comparison with exact solutions is right, and Windows passes everything (below). The independent review is running.

## Own comparison with exact solutions

Both scripts take the checkout as their first argument, and both use bodies and impedances that the submission did not use.

- `part_coated.py` (one and a half minutes): 24 long prisms against GHOST's 2-D solution. The coated sides are drawn by lot, and in most bodies one coating ends in the middle of a side. The mesh of the coated area always has other triangles than the body, is drawn from either side, and sometimes lies a hair off the skin.
- `part_coated_round.py` (four minutes): 18 round bodies against GHOST's exact solver for them, so that the line where the coating ends runs around curved skin.

| | Largest error of the average level | Middle one |
|---|---|---|
| Prisms with outer corners only | 0.21 dB | 0.03 dB |
| Prisms with inner corners (step, channel, groove, wing on a body) | 0.83 dB | 0.30 dB |
| Round bodies, seen from 30 to 150 degrees off the nose | 1.2 dB | |
| Round bodies, within 30 degrees of nose and tail | 1.8 dB | |

The right triangles were coated in all 42 cases. A perfectly matched coating (377 ohm) leaves less than a fiftieth of what bare metal returns in some directions. There the estimate can be off by up to 8.5 dB, because only small effects remain. The script marks these with `~`.

## On its way through the suite

`../UPD-057_058/estimate_in_use.py` now also follows a partly coated body: saved, cropped, thinned, raised, turned and added in Datasets, then built into a vehicle. The mark and the label ("bare metal, coated as in absorber.csv on the area of front.stl") are kept everywhere.

## On Windows

Run 51701243516 tested `main` with the seven Assembly updates: 57 of 57 test files, GHOST's 322 tests from its own folder, 13,419 actions by lot without an error, `part_coated.py` with the same levels as on Linux, `estimate_in_use.py` and `../UPD-053/freddy_to_estimate.py` right. `../UPD-057_058/dialog_use.py` stopped there because it read a name that the update had changed. It is corrected, and on Linux it shows the same as before the update.
