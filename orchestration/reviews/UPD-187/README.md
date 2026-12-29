# UPD-187: near the nose, the rear rim returns in meshes of irregular triangles as in regular ones

- **Version:** `8ebf4461` from the PO Solver session, three commits on `main` `7de6c1b8`. The owner asked for a correction of the [finding](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8166016374) of 2026-12-28.
- **Changed:** `GRIM_Backend/po/calculation/mesh_estimate.py`, its tests and the guide `PO_SOLVER_METHOD.md`.

**State: approved, in `main` since `fa26515c`.** Near the nose, meshes of irregular triangles now give the level of regular ones, if they have at least 36 sides around the body.

## What it changes

The rear rim of a tube returns most of what a radar sees straight at the nose. In a mesh of irregular triangles, as Cubit or gmsh makes them, GRIM took the rim for hidden within a few degrees of the nose. Now it counts.

A rocket body without fins, 3 GHz, 72 sides. The exact answer is from GHOST's own solver for round bodies, which is part of GRIM:

![PO alone, level and difference](nose_alone.png)

![With "Solve the round body with GHOST", level and difference](nose_ghost.png)

- **PO alone** still has no wave that runs along the body. That is why HH stays up to 10 dB too low at 8° from the nose. The check box "Solve the round body with GHOST" brings it in.
- **With the check box**, every look within 3° of the nose is now within 0.4 dB of the exact answer, and every look within 20° within 1.1 dB. The spots in VV beyond 24° are deep gaps in the pattern, below -38 dBsm.

## Against the exact answer

[irregular_rims.py](../PO_rim/irregular_rims.py), average of the differences at 0, 0.1, 0.25, 0.5, 1, 1.5, 2 and 3° from the nose in dB, so mostly within 1° of it. Field in the plane of the look / across it, two irregular meshes each:

| Body, bare metal | Regular mesh | Irregular, before | Irregular, now |
| --- | --- | --- | --- |
| pointed rocket, 0.75 GHz, 36 sides | -13.4 / -13.3 | -25.4 to -19.9 / -25.2 to -24.1 | -13.7 to -13.0 / -13.8 to -12.9 |
| pointed rocket, 1.5 GHz, 36 sides | -2.3 / -2.7 | -14.0 to -12.0 / -18.0 to -14.6 | -2.4 to -2.3 / -3.0 to -2.6 |
| the same, 72 sides | -2.3 / -2.7 | -15.0 to -11.1 / -17.0 to -16.3 | -2.4 / -2.7 |
| pointed rocket, 3 GHz, 72 sides | -2.1 / -2.7 | -15.1 to -11.1 / -20.6 to -17.0 | -2.2 / -2.8 to -2.7 |
| pointed rocket, 6 GHz, 120 sides | -1.1 / -1.7 | -8.7 to -8.2 / -13.0 to -12.7 | -1.2 / -1.8 to -1.7 |
| cone and tube, 1.5 GHz | -0.1 / -0.4 | -4.9 to -3.5 / -7.1 to -6.5 | -0.2 to 0.0 / -0.5 to -0.1 |
| 18 in wide, 3 GHz | -2.6 / -4.0 | -11.5 to -11.0 / -16.6 to -16.3 | -2.6 / -4.1 |
| pointed rocket, 1.5 GHz, **with GHOST** | 0.0 / 0.0 | -4.5 to -3.1 / -4.0 to -2.3 | -0.7 to +0.1 / -0.1 to +0.8 |

- **By angle:** on the pointed rocket at 1.5 and 3 GHz, irregular meshes lost 14 to 34 dB against the regular one up to 0.5° from the nose, 7 to 16 dB at 1°, 5 to 9 dB at 2° and 3 to 5 dB at 3°. With GHOST it was 5 to 7 dB up to 0.5° and 2 dB at 3°.
- **36 sides around the body are enough at 3 and 6 GHz too** ([coarse_rims.py](../PO_rim/coarse_rims.py) with `sides=36`, five meshes each): on average, irregular meshes are within about 2 dB of regular ones.
- **A coarse mesh is better too, but not good yet.** With 24 sides at 1.5 GHz ([coarse_rims.py](../PO_rim/coarse_rims.py), five meshes each), the share of single looks within 3 dB goes from 9 to 32% for the rocket and from 29 to 75% for the cone and tube. Straight strips or at least 36 sides around the body are the remedy.
- **Fins:** with four fins at 3 GHz, irregular and regular meshes were 2 to 5 dB apart near the nose with PO alone, and are now within 1 dB. With GHOST at 1.5 GHz and elevation 0 ([finned_rocket.py](../PO_rim/finned_rocket.py)), 94% of the looks from 1.5 to 3° in VV agree with the regular mesh within 3 dB, before 12%. From 3° on, and at elevation 10, nothing changes much. There is no exact answer with fins in GRIM. What is still off near the nose comes mostly from the fins, before as well as now.
- **A body whose tail narrows** (boat tail, 1.5 and 3 GHz): near the nose its rear rim is hidden, so PO alone stays 23 to 37 dB too low within 3° of the nose, before as well as now. With "Solve the round body with GHOST" it is within 0.6 dB there. At 8 to 10°, where the rim comes into sight, irregular meshes at 1.5 GHz are now within 2.5 dB of the regular one, before up to 7 dB below it.
- **Farther out:** where the rim can be seen from the nose, the levels move by 1.7 dB at most at 6° and by about 1 dB at 10° and beyond, but for weak looks.
- **Coated rear end** ([blocks_coated.py](../PO_rim/blocks_coated.py)): irregular meshes were 4 to 7 dB below the regular one near the nose, and are now within 2 dB.

## What was right stays right

- **Regular meshes** without fins change by 0.01 dB at most. With fins, other short pieces of the rim count as hidden behind them. That changes single weak looks off elevation 0 by up to 0.7 dB. The change is 38 dB below the pattern, and less than what a finer mesh changes.
- **Rims cut at a slant** at 15, 30 and 45° ([slanted_rims.py](../PO_rim/slanted_rims.py)): 85% of the looks near the nose agree with the regular mesh within 3 dB, before 48%.
- **The direction at the rim** ([skin_direction.py](../PO_rim/skin_direction.py)): strips are exact at every slant. Irregular triangles are off by less than 0.1° with 36 sides and 0.01° with 72. The numbers in the guide fit.
- **A swept wing** in irregular triangles ([irregular_wing.py](../PO_rim/irregular_wing.py)): every look within 3 dB of the same wing in strips, near the nose and all around.
- **54 twisted and bent wings**, straight and swept, in 3 to 8 panels ([twisted_wings.py](../PO_rim/twisted_wings.py)): against a fine mesh, none is worse than before by more than 0.1 dB.
- **30 bodies whose estimate should stay** ([same_elsewhere.py](../PO_rim/same_elsewhere.py)): changes of 0.7% of the strongest return at most, and of 1.3 dB at most where the level is within 40 dB of it.
- **Steps of 0.05° near the nose** ([fine_steps.py](../PO_rim/fine_steps.py)): with 36 sides the level moves by 1.4 dB at most from one look to the next (before 7.0), and with 72 sides by 1.5 dB (before 9.2). Looks to the left and right of the nose differ by 2.4 dB at most with 36 sides (before 12.8).
- **The same body turned, mirrored, moved by 50 m, scaled, listed in another order or in single precision** ([turned_bodies.py](../PO_rim/turned_bodies.py)) gives the same levels: within 0.01 dB, and within 0.15 dB when it is turned (before 0.8 dB, because of how shadows are cut into pieces).
- **Time and memory** are the same, up to 330,000 triangles ([large_meshes.py](../PO_rim/large_meshes.py)).

## The earlier version

`a28c36e8` corrected the finding as well, but took the bend along a rim for a bend straight across its edges. So wings and tubes with a slanted end in long strips, which had been right, went wrong by up to 25 dB. [trial.diff](trial.diff) was my way out of that. The session took it over with one change of its own: only a row of edges that bends by more than 18° in all counts as round. My trial asked for three edges in a row, and so took the rear edge of some twisted wings for a rounding. The session's rule is better.

## Seen, and not asked for

Wings alone, before as well as now. [unswept_wing.py](../PO_rim/unswept_wing.py) compares long straight wings, seen from the front, with GHOST's exact 2-D solution of their section, straight and square to the look:

- **HH, the field along the front edge: a thin round front edge reads too low, and drawing it sharp corrects that.** The thinner the edge, the lower it reads: about -7 dB at a radius of 0.005 wavelength, -4 to -6 at 0.02, -3 at 0.07 and -1 at 0.2. If the first 0.1 to 0.15 wavelength of the wing is drawn as a sharp edge instead, the estimate is within 0.5 dB of the exact answer of the round one. At 3 GHz, 0.1 wavelength is 0.4 in. This is from airfoils 16 and 30 in deep and 6 to 18% thick, from 1 to 10 GHz, drawn with 60 points on each side. **It depends on the mesh:** drawn more coarsely, GRIM finds the edge and HH is right, and for thin fins with a fine mesh it is up to 15 dB too low. See [Thin rounded front edges](../PO_thin_edges/README.md).
- **VV, the field across the wing: too high.** 2 to 4 dB in the plane of the wing for airfoils with a sharp rear edge, and 17 to 20 dB for thin plates with a blunt one. From 3 to 5° above the plane, it is up to 22 dB for thin airfoils.
- **Bodies coated all over** with a good absorber: near the nose they return about 30 dB less than bare ones. At such weak levels (below -45 dBsm on the 8 in rocket), irregular meshes read up to 7 dB above the exact answer on average, and strips 1 to 6 dB below it.
- The bounces are slow on a wing with a washout that is written as long strips.

## Checked

UPD-187, 188 and 189 were tested together, as they stand in `main` now (tree `9bbb23e0`):

- **Windows:** all 94 test files and 14 probes pass, and random use of the whole window found no error in two runs of 5 minutes ([run](https://github.com/14cole/20261028_GRIM/actions/runs/52440823191)).
- **Linux:** all 94 test files and 14 probes pass, and random use of the PO Solver, Assembly and FREDDY tabs found no error.
- **Python 3.11 and 3.13:** the 68 tests of the calculation pass on both.

The scripts are in [PO_rim](../PO_rim/README.md). [nose_data.py](nose_data.py) `CHECKOUT OUT.npz GHZ` calculates the numbers of the pictures, and [nose_plots.py](nose_plots.py) draws them.
