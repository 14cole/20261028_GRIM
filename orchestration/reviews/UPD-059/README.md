# UPD-059: "Estimate from mesh" for a body with a coating on a part of its skin

Commit `5257def2` on the Assembly branch, on top of the six updates of `../UPD-057_058`. The coated part is given as a second mesh.

State: **all five points are corrected in `db054051`**, and the smaller ones too. It waits for the points of the PO Solver tab (`../UPD-063`), because all ten Assembly updates are merged together.

| On `db054051` | Result |
|---|---|
| `area_cases.py` | All right: pieces drawn the other way, coarse areas, fins of 1.5 mm and ducts with a thin wall. What lies off the skin is named with its square meters |
| `part_coated.py` | 24 prisms: largest error 0.7 dB, middle one 0.1 dB; on Windows 0.8 and 0.1 dB |
| `nose_on.py` | No jump at exactly 0 degrees any more. Levels exactly along a face went down by 3 to 6 dB, to those beside it |
| `coated_nose.py` | With a coated nose and bare metal behind it still up to 8.7 dB too high in VV within 4 degrees of the nose, HH within 1.4 dB. The tab, the result and the guide say "too high" now |

The check of the window (`area_window.py`) drove the old dialog. Its place is taken by `../UPD-063/tab_use.py CHECKOUT area`.

The rest of this page is the review of `5257def2`. An independent review found cases in which the wrong triangles are coated, some of them without a word. I confirmed each point with a check of my own, on `5257def2` and on the newer `fce2e157`.

## What had to change

| | What happens | Seen with | Tried in `tried_fixes.diff` |
|---|---|---|---|
| 1 | **A piece of the coated area that is drawn the other way stays bare, and nothing is said.** One direction is chosen for the whole area. Mirrored CAD parts often face inward, so this is the likely case for a wing or a hull with two sides | `area_cases.py`: two sides of a box are meant, 39.5 % of the skin, and 19.7 % get coated. In the independent review such a side read 27 instead of 13 dBsm | Each piece finds its own direction |
| 2 | **A part of the area that does not lie on the skin is left out, and nothing is said**, as long as another part does | `area_cases.py`: one of the two sides exported 8 or 30 mm off the skin | A warning with the square meters |
| 3 | **An area mesh that is coarser than the body's leaves the middle of its facets bare.** Only the sag of the body's facets counts, not that of the area's | `area_cases.py`: round hull of 120 sides, area of 24 sides: 33 % instead of 83 %. A warning appears here. The independent review also has cases without one, up to 15 dB too high | The area's own sag counts too |
| 4 | **Walls thinner than about a thousandth of the body length go wrong**: the point lies nearer to the back side | `area_cases.py`: one side of a 1.5 mm fin on a 2 m body is refused in 9 of 20 directions, the inside of a duct with a 4 mm wall always | The nearest triangle on either side that faces alike |
| 5 | **The look at the coated area cannot be stopped.** Every change of the mesh, the area or the units starts another one | `area_window.py`: with 200,000 triangles 13 of them run at once, they go on for 41 s after the window is closed, and the window stands still for up to 1.7 s | |

With the patch `area_cases.py` is right in all cases, `part_coated.py` gives the same levels as before, and the Assembly tests pass, but for one line: `test_finds_the_coated_area_on_the_skin`, "as a thin solid", counts the drawn area twice, because its layer consists of two open sheets. The right triangles are coated there.

Smaller:

- **Exactly nose-on the level jumps** where straight sides lie along the look (`nose_on.py`): a cylinder with a pointed nose reads 3.7 dB more at 0 than at 0.02 degrees in bare metal and 5.6 to 6.2 dB more with a coated nose. The exact level is the same at both. Only the one look is off. In part this is older than the coated area: an edge at the far end of a
  side that lies along the look counts fully there. A look moved by a hundredth of a degree would do.
- **With a coated nose and bare metal behind it the estimate reads too high near the nose**, and the window says "too low" (`coated_nose.py`): 6 to 12 dB too high in VV within 4 degrees for wedges, HH within 1.4 dB. Coated all over it is right within 1 dB, in one case 4. The guide's "within about 4 dB" holds for round bodies.
- A new export of the area under the same name does not change the share that the window shows (`area_window.py`).
- Up to 5 % too much or too little is not mentioned. The square meters could always stand beside the share.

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
