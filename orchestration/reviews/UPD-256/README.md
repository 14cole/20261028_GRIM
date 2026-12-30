# UPD-256: rays bounce off flat faces beside shallow creases as off flat ones

PO Solver session, commit `b06e2aa8`. Reviewed on 2026-12-30. The fault is P2 of [Codex's first PO Solver review](../../cross_review/results/po_codex/README.md).

**Result: right, and it goes into `main`. It makes the same body give the same answer however its flat faces are cut into triangles. It doesn't bring the level closer to full wave.**

## What is new

A ray that hits a triangle beside a crease of 1 to 10 degrees left it in a direction blended over the whole triangle, as on a curved skin. On a flat fin with beveled edges that is wrong, and how wrong depends on the size of the triangles. Now flat faces keep their own direction and only curves are blended. The first reflection, edges and curved skin stay as they were.

## Checked: does the answer still depend on the mesh?

| What | Before | Now |
| --- | --- | --- |
| Two beveled fins at a right angle, 5 GHz, elevation 15 degrees, against the closed form of PO's double reflection ([`two_fins.py`](../../cross_review/results/po_codex/scripts/two_fins.py)), bevels of 1.2 to 9.5 degrees | middle 0.8 to 9.8 dB off, 19 to 100% of looks more than 3 dB | 0.04 to 0.17 dB, none |
| The same with a bevel of 0.8 degrees, below the rule's limit of 1 degree | 17.5 dB | 17.5 dB |
| The example rocket at 5 GHz as drawn and with every triangle cut in four, rays followed four times finer ([`po_tubes.py`](../../cross_review/results/po_codex/scripts/po_tubes.py)), looks more than 3 dB apart within 30 dB of the peak, and 30 to 40 dB below it | 2%, 12% | 0%, 1% |
| 24 random rockets with beveled fins at 3 GHz against a very fine mesh ([`finned_levels.py`](finned_levels.py)), looks more than 1 dB and 3 dB off | 9.6%, 0.8% | 6.8%, 0.6% |
| 16 of them at 5 GHz | 16.6%, 2.7% | 13.9%, 1.8% |
| 12 random rockets with airfoil fins at 5 GHz | 30.7%, 5.9% | 31.2%, 6.2% |
| Directions of the reflected rays against the exact ones, random flat bodies ([`bounce_normals.py`](bounce_normals.py)) | 0.53 degrees off on average | 0.19, better on 833 bodies, worse on none |
| The same on 4,877 random curved bodies of three seeds | 1.44 to 1.49 degrees | 1.52 to 1.55. 360 get worse by more than 0.1 degrees, nearly all of them drawn with two or three steps to a curve |

Regular tubes, cones, flares and spheres give exactly the same as before.

## Checked: does it come closer to the exact answer?

**On fins it is about as close as before, and in corners with plates bent outward it is less close.** The references here aren't part of GRIM, apart from GHOST.

| What | Looks within 3 dB before | Now |
| --- | --- | --- |
| Two fins of the example rocket alone, against a full-wave solver that I wrote for these reviews ([`example_fins_rwg.py`](example_fins_rwg.py)), all looks at elevations 0 and 10, 2 to 5 GHz, VV | 32 to 40% | 33 to 40% |
| The same in HH | 26 to 37% | 28 to 41% |
| Two fins of 2.7 wavelengths with bevels of 3, 5 and 8 degrees, against the same solver ([`two_fins_rwg.py`](two_fins_rwg.py)) | 48, 46, 46% | 46, 41, 42% |
| 26 random pairs of fins, 3 to 8 wavelengths, against currents that radiate from one fin to the other, near field and all ([`fins_by_currents.py`](fins_by_currents.py)) | 51% | 51% |
