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
| The example rocket at 5 GHz, bare, as drawn and with every triangle cut in four, rays as GRIM follows them ([`po_same.py`](../../cross_review/results/po_codex/scripts/po_same.py)), all bounces, looks more than 3 dB apart within 30 dB of the peak, 30 to 40 and 40 to 50 dB below it | 5%, 8%, 17% | 1%, 2%, 9% |
| The example rocket coated all over with (150 + 60j) ohm, as drawn and with every triangle cut in four ([`coated_and_hollow.py`](coated_and_hollow.py)), looks more than 1 dB apart within 30 dB of the peak and 30 to 45 dB below it, 3 GHz | 4%, 25% | 2%, 9% |
| The same at 5 GHz | 6%, 33% | 2%, 19% |
| Directions of the reflected rays against the exact ones, random flat bodies ([`bounce_normals.py`](bounce_normals.py)) | 0.53 degrees off on average | 0.19, better on 833 bodies, worse on none |
| The same on 4,877 random curved bodies of three seeds | 1.44 to 1.49 degrees | 1.52 to 1.55. 360 get worse by more than 0.1 degrees, nearly all of them drawn with two or three steps to a curve |
| Five random dishes in the end of a cylinder, drawn with rings at uneven distances, against a fine mesh ([`uneven_rings.py`](uneven_rings.py)), looks within 3 dB | 68% | 63%. Three get farther from the fine mesh, one nearer |

Regular tubes, cones, flares and spheres give exactly the same as before.

## Checked: does it come closer to the exact answer?

**On fins it is about as close as before, and in corners with plates bent outward it is less close.** The references here aren't part of GRIM, apart from GHOST.

| What | Looks within 3 dB before | Now |
| --- | --- | --- |
| Two fins of the example rocket alone, against a full-wave solver that I wrote for these reviews ([`example_fins_rwg.py`](example_fins_rwg.py)), all looks at elevations 0 and 10, 2 to 5 GHz, VV | 32 to 40% | 33 to 40% |
| The same in HH | 26 to 37% | 28 to 41% |
| Two fins of 2.7 wavelengths with bevels of 3, 5 and 8 degrees, against the same solver ([`two_fins_rwg.py`](two_fins_rwg.py)) | 48, 46, 46% | 46, 41, 42% |
| 26 random pairs of fins, 3 to 8 wavelengths, against currents that radiate from one fin to the other, near field and all ([`fins_by_currents.py`](fins_by_currents.py)) | 51% | 51% |
| 36 long corners whose plates bend outward by 1 to 9.5 degrees, 3 to 20 wavelengths wide, against GHOST's exact 2-D solution ([`bent_corners_random.py`](bent_corners_random.py)) | 97% | 88% |

**Why corners get less close:** where a plate bends outward, the two reflected beams part and leave a dark gap between them. In reality diffraction fills the gap. Physical optics leaves that out, and the old blended directions filled the gap by chance. On fins the crease runs along the span, across the corner between two fins, and there it makes no difference on the whole.

## What you will see: more return behind the fins

On the example rocket the level from 105 to 150 degrees off the nose rises on average by 0.4 dB (VV) and 0.6 dB (HH) at 3 GHz, by 2.9 and 4.5 dB at 5 GHz, and by 5.3 and 6.9 dB at 10 GHz. Up to 75 degrees off the nose the average changes by less than 1 dB.

That is what finer triangles give too: as drawn, cut once and cut twice, the version before moved toward the new level, and the new one stays where it is ([`cut_finer.py`](cut_finer.py), 5 GHz, average from 115 to 130 degrees off the nose, dBsm):

| | VV as drawn | cut once | cut twice | HH as drawn | cut once | cut twice |
| --- | --- | --- | --- | --- | --- | --- |
| Before | -22.2 | -20.9 | -20.5 | -21.4 | -19.5 | -18.0 |
| Now | -16.0 | -15.7 | -16.8 | -14.8 | -14.5 | -15.0 |

It isn't nearer to full wave there. Two of the rocket's fins alone, average level of PO less full wave from 115 to 130 degrees off the nose:

| | VV before | VV now | HH before | HH now |
| --- | --- | --- | --- | --- |
| 2 GHz | -6.2 dB | -5.4 dB | -16.6 dB | -22.2 dB |
| 3 GHz | -4.2 | +1.1 | -2.8 | +2.4 |
| 4 GHz | -3.9 | +3.7 | -0.3 | +7.2 |
| 5 GHz | -5.9 | +3.7 | -6.0 | +2.9 |

Rays bounce off a narrow bevel as off a mirror, while a strip half a wavelength wide really scatters broadly. At the peak, 90 degrees off the nose, HH is nearer now (at 3 GHz 3.2 instead of 5.4 dB too high, at 5 GHz 1.5 instead of 3.6), and VV is not on the whole (at 3 GHz 2.1 instead of 0.3 dB too low, at 5 GHz right instead of 1.6 dB too high). From 130 degrees on, PO is 8 to 13 dB too low before and now.

![Level and difference over the angle off the nose, 5 GHz](two_fins_5GHz.png)

The same at 3 GHz: [picture](two_fins_3GHz.png).

## Why it goes in all the same

The level of a body should not depend on how its flat faces are cut into triangles. Before, a finer mesh gave another answer, and nobody could say which of the two to trust. Now PO gives its own double reflection exactly, and on fins it is as close to full wave as before.

**Tried, and not worth building:** blending the direction only over a strip beside the crease, a half, a quarter or an eighth of the face wide ([`blend_widths.py`](blend_widths.py)). On the two fins at 2 to 5 GHz it gains at most two points in 100 looks (within 3 dB: 34% as now, 34% as before, 35 to 36% with a strip), and on ten random pairs of fins 52% become 55 to 56%.

## Checked besides

- The change, read completely: no fault found.
- The rays that the PO Solver tab shows follow the same rule ([`rays_shown.py`](rays_shown.py)): on the example rocket's fins 29% of them turned at a direction more than 1 degree off the flat face, at most 12 degrees. Now it is 4% and at most 2 degrees, because the bevels in this mesh are slightly twisted.
- Run time: 1,440 looks at the example rocket take 72.8 s instead of 73.4 s. Reading a mesh of 234,000 triangles takes 2.5 s instead of 1.6 s.
- 4 of 12 regular ogives change a little: by up to 6 degrees, on at most 6% of their triangles.
- All 54 checks of the PO Solver from earlier reviews, together with UPD-257: as before.
- The complete Linux and Windows runs passed, alone and together with UPD-257 to 260. The two test files that need neither window nor plots also passed with Python 3.13.

## What stays

- Bevels of less than 1 degree still count as a curve.
- Curved skin that is drawn very coarsely, with two or three steps to a curve, can get a little worse.

## Start

Every script takes the CHECKOUT first and says in its first lines what else it takes. No `PYTHONPATH` is needed. `example_fins_rwg.py` and `two_fins_rwg.py` need the solver from [`rwg.c`](../../cross_review/results/fifth_round/scripts/po/rwg.c), compiled.
