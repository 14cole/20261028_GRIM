# Fifth review, PO Solver: the edge rule (UPD-212)

An independent reviewer looked at d2af2cfd, 031fcb98 and eb3249f0 on `main` 77ac60b6 (tree 9ba62f63a4b7c7420b8e316923cdb193d57aae63). I repeated every finding. The second part, bodies of several solids ([UPD-216](../../../reviews/UPD-216/README.md)), follows once its next commit is there.

**In short:** the rule does what it was built for, and nothing crashes. One fault has to be corrected first.

## 1. On long bodies a tiny fillet loses its edge (to be corrected)

A fillet at a rear edge with a radius of about 1.3 to 10 ten-thousandths of the mesh's length hides its own edge. Near the nose the level is then 12 to 31 dB too low, further off than in `main`.

PO without bounces, 1.5 GHz, 0 to 10 degrees off the nose, largest difference from the same body with that edge drawn sharp, for a fillet in 3 / 6 / 12 / 24 steps ([script](../../../reviews/UPD-212/long_bodies.py)):

| Body 400 in long | `main` | submitted rule | with the trial |
| --- | --- | --- | --- |
| Rocket, 1/16 in at the rear rim, VV and HH | 4 / 5 / 5 / 7 dB | **31 / 31 / 31** / 0.1 dB | 0.1 dB at most |
| Flat body, 1/16 in at the rear edges, VV | 4 / 6 / 7 / 6 dB | **21 / 21 / 21 / 21** dB | 0.1 / 0.1 / 2.6 / 1.6 dB |
| Flat body, 1/8 in, VV | 20 / 20 / 20 / 20 dB | 0.1 / **12 / 12 / 12** dB | 0.1 / 0.1 / 0.1 / 0.9 dB |

A 180 in body behaves alike for fillets from 0.02 to 0.18 in ([script](../../../reviews/UPD-212/tiny_fillets.py)): up to 21 dB on the rocket and up to 30 dB on the flat body.

**Cause:** `_straighten` (`mesh_estimate.py`) gives strips narrower than 1e-4 of the mesh's size the normal of the wall beside them, so their bends are 0. `_join` (`small_roundings.py`) then lifts the edge only over the bends that count. The wall stands higher than that and hides the edge.

**Trial:** [four lines](../../../reviews/UPD-212/clear_trial.diff) lift the edge over every point of the skin that it joins. What is left are single looks exactly along a wall, up to 4 dB. Nothing else gets worse: 68 random rockets with small steps don't change at all, 49 random sections change by at most 1.9 dB within 20 dB of their peak and stay as near to the exact solution as before, low steps, gaps and steps back give the same numbers, and the PO tests pass.

## 2. A rounding that is a block of its own still depends on the number of steps

If the front's rounding alone is a block with a coating, the two creases at its ends lie on the border between two blocks, and those never count. Plate 8 x 0.25 in with round edges, front 300 ohm, the rest metal, 3 GHz, HH in its plane, less GHOST's exact 2-D solution ([script](scripts/po/border3.py)):

| Steps | 3 | 6 | 12 | 24 |
| --- | --- | --- | --- | --- |
| `main` | -18.1 | -20.5 | -20.7 | -20.8 dB |
| with the rule | -18.1 | -14.6 | -12.0 | -10.5 dB |

[If the coating reaches 0.1 wavelengths past the rounding](scripts/po/border4.py), HH is within 1.1 dB at every look, for any number of steps. No reason to wait: it is never further off than in `main`.

## 3. Limits, larger than written so far

- **Narrow strips and bars with rounded sides, VV:** the level goes up to that of the same bar drawn sharp. A [bar](scripts/po/bars3.py) of 0.15 x 0.10 wavelengths with a radius of 0.04 is 0.8 dB too high in `main` and 6.3 dB with the rule in 12 steps, and HH goes from 4.9 to 3.0 dB too low. A strip of 0.3 x 0.03 wavelengths is up to 13.7 dB too high in VV (1.6 in `main`, 5.9 cut square).
- **VV exactly in the plane of a wing** (elevation 0): two meshes of one wing differ by 11 dB on average and by up to 43 dB at single looks. From 1 degree on they agree within 1.4 dB.
- **A gap or step near a tenth of a wavelength** changes with the absolute size of the body at the same size in wavelengths, by up to 12 dB at the nose ([script](scripts/po/gapscale.py)): the rule is found at fixed wavelengths a factor of 1.4 apart. PO is 7 to 18 dB off for such a gap either way.

## Right (the reviewer's results, not repeated)

- 192 random filleted sections against GHOST's exact 2-D solution, 1 to 6 GHz: convex ones in HH from 4.1 to 0.5 dB off (root mean square), VV 3.8 to 2.1; with steps, ribs and notches HH 2.9 to 1.7, VV 3.0 to 2.7.
- A box with fillets on all edges and round corners against the reviewer's own [method of moments](scripts/po/mom.py) (not part of GRIM, within 0.3 dB of exact spheres): looks within 3 dB from 53 to 56% up to 76 to 79% in HH, from 64 to 72% up to 73 to 78% in VV.
- 16 meshes of one wing with slivers and uneven steps: HH within 0.7 dB of the finest one (5 to 14 dB in `main`).
- Rods, pitots and spheres with 12 or more sides don't change. Moving, turning, mirroring and shuffling a mesh changes at most 0.23 dB. 23 odd meshes run without an error.
- 190,000 triangles take 2.2 s to find the edges, 8,400 drawn edges with 40 frequencies 18.7 s.

**Not checked:** the rule together with "Solve the round body with GHOST", coatings with bounces, Windows.

The scripts start with `PYTHON=… scripts/po/run.sh CHECKOUT SCRIPT [ARGS]`. `mom.py` needs `gcc -O3 -fopenmp -shared -fPIC rwg.c -o rwg.so` in the same folder first.
