# Fifth review, PO Solver: bodies of several solids (UPD-216)

**State on 2026-12-30: corrected** by 2ef97cb7 and 4392375c. None of 701 rockets like those of point 1 is wrong any more ([the review of UPD-216](../../../reviews/UPD-216/README.md)).

An independent reviewer looked at 88f17571 on `main` 5815287c. I repeated all four findings and both smaller ones, with 91c53fe8 and partly with UPD-232 on top.

**In short:** the search for the round body is not ready. If the fins are one solid with the tube, a third of random rockets come out with a disc or a sleeve around the whole body in place of the fins, without a word. A small change mends that, and also the 5 of 60 that are wrong in `main`.

The scripts are in [`scripts/po_solids/`](scripts/po_solids/). `run.sh CHECKOUT SCRIPT [ARGS]` starts them, with `TRIAL=choice` in front it uses the change below, in memory only.

## To be corrected before the merge

### 1. Fins or a conduit become a disc or a sleeve

| Mesh | UPD-216 | `main` |
| --- | --- | --- |
| Nose and tube, the fins one solid with the tube, 60 random rockets (`t6.py 0 60 95 split`) | 20 wrong | 5 wrong (its outline is the tube alone, so only the radius counts: `split radius`) |
| Everything one solid, 60 random rockets (`t6.py 0 60 95 whole`) | 9 wrong | 5 wrong |
| Rocket of one solid with a fin can of four shells, 85 degrees each and 5 mm thick (`t23.py 1.5 feet`) | radius 225 instead of 105 mm, the whole mesh taken out; -2.4 dBsm instead of -22.0 straight at the nose | -19.3 dBsm |
| 2 m rocket, conduit 1.2 m long, 40 mm wide, 20 mm high, one solid with the tube, 1.5 GHz (`t18.py 1.5 20 40`) | a sleeve with a radius of 120 instead of 100 mm; 0 to 10 degrees off the nose 11.1 / 7.3 dB too high (VV / HH), 56 / 44% of looks within 3 dB | 5.0 / 1.7 dB too high, 67 / 61% |

**Cause:** `find_round_body` takes the cut with the largest surface times (2 x shown - 1). `shown_by` counts a triangle in full once its three corners lie on the outline. In a cut along a fin the outline goes out to the fin's tip, and then the fin's sides count as round skin. With one solid, the parts of triangles that `shown_by` counts since 88f17571 add bumps of 3 to 11 mm at the roots of the fins.

**Change that mends it** ([`fixed.py`](scripts/po_solids/fixed.py), `choice`): every triangle counts with the part of it that lies on the outline, and in both choices of a cut only skin counts that a round body can have, so no sides of fins. New seeds from 60 on, my own runs:

| | without | with the change |
| --- | --- | --- |
| Fins one solid with the tube | 32 of 105 wrong | 0 of 41 |
| Everything one solid | 18 of 186 wrong | 0 of 70 |

The fin can comes out with 105 mm, the conduit with 100 mm. The reviewer ran `other_solids.py`, `step_down.py` and `random_solids.py` with it: as expected. The search takes about 2.5 times as long.

### 2. A flat part of its own lower than 0.1% of the length vanishes

A strip 1.5 m long, 20 mm wide and 1 to 2.9 mm high on a 3 m rocket is taken out of the estimate, and GHOST's outline doesn't have it either (`t21.py strip`). `main` keeps it, and 4 mm is right. Without a strip of 2.9 x 40 mm the level at broadside is 10.7 instead of 4.1 dBsm at 10 GHz (`t24.py 10 2.9 40`).

**Cause:** in `drawn_in` every solid within `_ON_THE_BODY` of the outline counts as round, even if it goes around only a small part.

### 3. A short skirt that is one solid with its fins counts twice

3 m rocket with a flared skirt 50 mm long and four fins (`t19.py 1.5 merged`, `apart`, then `compare`): 80 / 56% of looks within 3 dB at 1.5 GHz (`main` 74 / 70%), 52 / 41% at 3 GHz.

**Cause:** `drawn_in` accepts up to 5% of the skin on the outline that is not taken out. With 0.1% the reviewer gets 85 / 87%, but then a rocket whose four fins stand flush on the skin is not taken out at all (`t29.py`: 0 instead of 2,864 of 2,912 triangles). Not tried, and probably better: whether the triangles that are taken out show the outline by themselves, piece by piece.

### 4. Refused, though `main` gives an answer

- A thin band farther off the skin than it is thick, up to 0.2% of the length: gaps of 1.5 or 2 mm at a thickness of 1 mm, 3 mm at 2.5 mm (`t27.py`). `_touching` allows a play of 0.2%, `_meeting` only half of gap and thickness together.
- Two of the random rockets turned in space, seeds 105 of `gen.py` and 320 of `genc.py`, also with UPD-232 (`dbg5.py`). Without their fins, or not turned, the same rockets are taken. With the fins the fitted axis is 1e-5 off.

## Smaller

- An open tube with an engine face 5 or 20 mm off the wall, or a hub behind a plate, is refused with "the longest is 1.6 of 1.6 m long. Draw them so that they touch". The refusal is right, the text doesn't help (`t12.py`).
- Thin layers with a coating of their own, 1 and 1.5 mm on 1.6 m, are refused as "only with materials that go all the way around it", though they do. With long triangles that holds up to 5 mm (`t10.py`). `main` refuses them all.

## Limits, not worse than in `main` (the reviewer's results, not repeated)

- Ribs around more than half of the body become a full ring (`t13.py`).
- A sleeve with a larger gap stays with the estimate: 11 dB too low from 0 to 10 degrees off the nose (`t15.py`).
- Nose, tube and a tail section with fins on it: the joints still count as edges.

## Right (the reviewer's results, not repeated)

- 120 random bodies of one solid without fins: the outline is within 8e-7 of the length (`t20.py`).
- 62 of 65 rockets like those from CAD, with hollow tubes, shoulders, couplers, centering rings, nozzles, bands, sleeves and fins of their own (`gen.py`, `genc.py`).
- Open tubes with plates, liners, plugs and nozzles, coated noses and tubes.
