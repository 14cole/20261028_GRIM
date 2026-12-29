# UPD-187: near the nose, the rear rim returns in meshes of irregular triangles as in regular ones

- **Version:** `a28c36e8` from the PO Solver session, two commits on `main` `7de6c1b8`. The owner asked for a correction of the [finding](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8166016374) of 2026-12-28.

**State: one correction asked for, with a tested trial.** The finding itself is corrected, as the submission says. But rims that are cut at a slant, and meshes of long strips, were right before and are wrong now.

## What is right

[irregular_rims.py](../PO_rim/irregular_rims.py), 18 cases with three irregular meshes each, against GHOST's exact solver for round bodies. Average from 0 to 3° from the nose in dB, VV / HH:

| Body, bare metal | Regular mesh | Irregular, `main` | Irregular, `a28c36e8` |
| --- | --- | --- | --- |
| pointed rocket, 1.5 GHz, 36 sides | -2.3 / -2.7 | -14.0 to -12.0 / -19.2 to -14.6 | -2.7 to -2.4 / -3.0 to -2.6 |
| the same, 72 sides | -2.3 / -2.7 | -16.1 to -11.1 / -20.6 to -16.3 | -2.4 to -2.3 / -2.8 to -2.7 |
| pointed rocket, 3 GHz, 72 sides | -2.1 / -2.7 | -17.7 to -11.1 / -22.0 to -17.0 | -2.2 / -2.8 to -2.7 |
| pointed rocket, 6 GHz, 120 sides | -1.1 / -1.7 | -11.3 to -8.2 / -15.2 to -12.7 | -1.2 to -1.0 / -1.8 to -1.7 |
| cone and tube, 1.5 GHz | -0.1 / -0.4 | -4.9 to -3.5 / -7.1 to -6.5 | -0.2 to 0.0 / -0.5 to -0.2 |
| 18 in wide, 3 GHz | -2.6 / -4.0 | -13.0 to -11.0 / -17.2 to -16.3 | -2.7 to -2.6 / -4.1 |
| pointed rocket, 1.5 GHz, **with GHOST** | 0.0 / 0.0 | -4.5 to -3.1 / -4.0 to -2.3 | -0.7 to +0.1 / -0.1 to +0.8 |

- With GHOST, every look within 3° of the nose is within 3 dB of the exact answer. Before, 31 to 56% were.
- Regular meshes change by 0.01 dB at most, and the flat front stays as it was.
- The first version stopped with an error at bodies of single triangles. This one doesn't.

## Correction asked for: rims cut at a slant, and long strips

`_beside_edges` takes the bend along the rim for a bend straight across the edge. That holds for a tube that is cut straight. A swept wing, a delta with a round front edge and a tube with a slanted end are straight in another direction. There the third corner of a triangle doesn't stand over the middle of its edge, although the triangle can lie exactly in the skin. The formula then finds a lean that isn't there, and it grows with the length of the triangle.

**The direction at the rim of a tube**, how far it is off in degrees ([skin_direction.py](../PO_rim/skin_direction.py), 36 sides):

| Mesh, rear end cut at 0 / 15 / 45° | `main` | `a28c36e8` | trial |
| --- | --- | --- | --- |
| strips, largest | 0 / 0 / 0 | 0 / 3.6 / 16.0 | 0 / 0 / 0 |
| one long strip for each side, largest | 0 / 0 / 0 | 0 / 26.7 / 69.9 | 0 / 0 / 0 |
| irregular triangles, root mean square | 0.70 / 0.71 / 0.85 | 0.00 / 0.80 / 2.61 | 0.08 / 0.09 / 0.07 |

**What it does to the level**, at 3 GHz, on the same mesh as `main`:

- **Wing swept by 35°, round front edge, straight tips** ([irregular_wing.py](../PO_rim/irregular_wing.py)): in strips from end to end, the level within 10° of the nose moves by 5.1 dB on average (root mean square) and by up to 25 dB. The strips are the exact shape of this wing. The same wing in 25,000 irregular triangles still gives the level of `main`, so now two meshes of one wing disagree: only 56% of the looks near the nose are within 3 dB of each other. In `main`, all are.
- **Flat delta with round front edges, long strips:** straight at the nose +2.5 dBsm in VV, before -2.5. The lean that `edge_lean` reports is 276°.
- **Narrow flat body with round sides:** 2.7 dB. **Fin with four flat faces:** 2.5 dB.

A long flat face beside a rounding is hit too, because it takes the rounding's bend for its own.

### A trial

[trial.diff](trial.diff), against `a28c36e8`, in `_beside_edges` and with three lines in `MeshShape`:

1. **The slant comes from the skin itself:** how the normals turn from one edge of the rim to the next, along the edge and away from it. The lean depends on it, and it on the lean, so four rounds are needed.
2. **A triangle with another one in its plane keeps its direction**, because it lies in the skin: strips along a tube or a wing, flat faces, a regular last row. It still gets its rise over the edge. Without the rise, the rim is lost again in meshes with a regular last row ([row_before_rim.py](../PO_rim/row_before_rim.py)).
3. **Only three edges in a row, or more, make a curved skin.** Two can be the flat faces of a fin.
4. **An edge that is more than three times as long as the next one doesn't go on**, as in `_sag`. It is a wall beside a rounding.

What it gives:

- **The 18 round bodies:** within 0.1 dB of `a28c36e8` near the nose for bare metal, and 0.6 dB for coated bodies.
- **The swept wing:** in strips the same as in `main`. All looks of its irregular meshes are within 3 dB of the strips, near the nose and all around.
- **Tubes with an end cut at 15, 30 and 45°** ([slanted_rims.py](../PO_rim/slanted_rims.py)), irregular against regular triangles at 1.5 GHz: 85% of the looks near the nose within 3 dB (`main` 48%, `a28c36e8` 80%) and 55% within 1 dB (25%, 35%).
- **27 bodies whose estimate should stay** ([same_elsewhere.py](../PO_rim/same_elsewhere.py)): changes of 0.7% of the strongest return at most, and of 1.3 dB at most where the level is within 40 dB of it.
- **Steps of 0.05° near the nose** ([fine_steps.py](../PO_rim/fine_steps.py)): the level moves by 1.1 dB at most from one to the next with 36 sides and 0.7 dB with 72. In `main` it jumps by up to 13 dB.
- `test_assembly_mesh` and `test_assembly_round_body`, 65 tests, pass with it on Python 3.11 and 3.13.

With 24 sides and a straight cut, the direction is a little less exact than in `a28c36e8`: 0.9 instead of 0.4° (`main` 2.5°). There, chance bends of more than 10° cut the rim into short rows.

### Also needed

- **Tests** for a rim cut at a slant, in strips and in irregular triangles, for a flat body or a swept wing in long strips, for a fin of flat faces, and for a regular last row. The first ones pass on `main`, so they show whether something that was right got lost.
- **The guide** says that the lean is found "to 0.01 degrees with 36 sides and 0.1 degrees with 18". That sentence and the table have to be measured again.

## Seen, and not asked for

Wings alone, on `main` as well as here. [unswept_wing.py](../PO_rim/unswept_wing.py) compares long straight wings, seen from the front, with GHOST's exact 2-D solution of their section, straight and square to the look:

- **HH, the field along the front edge: a thin round front edge reads too low, and drawing it sharp corrects that.** The thinner the edge, the lower it reads: about -7 dB at a radius of 0.005 wavelength, -4 to -6 at 0.02, -3 at 0.07 and -1 at 0.2. If the first 0.1 to 0.15 wavelength of the wing is drawn as a sharp edge instead, the estimate is within 0.5 dB of the exact answer of the round one. At 3 GHz, 0.1 wavelength is 0.4 in. This is from airfoils 16 and 30 in deep and 6 to 18% thick, from 1 to 10 GHz.
- **VV, the field across the wing: too high.** 2 to 4 dB in the plane of the wing for airfoils with a sharp rear edge, and 17 to 20 dB for thin plates with a blunt one. From 3 to 5° above the plane, it is up to 22 dB for thin airfoils. So the 13 dB that the submission found with its own full-wave solution are plausible.
- The bounces are slow on a wing with a washout that is written as long strips.

## Checked

On Linux with my own meshes. The complete sets of tests on Linux and Windows follow with the corrected version. The scripts are in [PO_rim](../PO_rim/README.md), and each of them runs alone with a checkout as its argument.
