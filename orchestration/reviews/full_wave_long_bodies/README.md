# Full wave on long bodies at 3 to 10 GHz: why looks near the nose are off, and what cures it

**State: a trial outside GRIM, 2027-01-02. Nothing of it is in GRIM.** The runs at 10 GHz, with coatings and on finned vehicles are still going on.

The body: 84 in long, 6 in across, with an ogive nose, a boat tail and a flat base ([`round_body.py`](round_body.py)). It is round, so GHOST has an exact answer for it. Full wave gets it as 4,560 drawn triangles and doesn't know that it is round. 1,448 looks: elevations 0, 10, 20 and 30, azimuth from the nose to the tail in 1-degree steps, VV and HH. A look is missed if it is more than 3 dB off where the right level is -40 dBsm or more, or if it reaches -40 dBsm where it should lie below.

All runs here use GRIM's own equations and triangles, in quarters of the body to save memory ([`mirrored.py`](../accuracy_goal/mirrored.py), my script, not part of GRIM).

## What is off

| As the tab solves it | Missed | Of these within 30° of the nose | More than 3 dB off | Within 1 dB | Most |
|---|---|---|---|---|---|
| Bare metal, 3 GHz, sides of 0.179 wavelengths | 1 | 1 | 1 | 98.5% | 4.2 dB |
| Bare metal, 6 GHz, 0.220 | 79 | 63 | 55 | 87.0% | 9.1 dB |
| Bare metal, 10 GHz, 0.220 | 100 | 74 | 57 | 84.3% | 18.5 dB |
| Dielectric coating all over, 5 GHz (12 + 123j ohm), 0.209 | 171 | 105 | 151 | 67.0% | 22.5 dB |

GRIM's guide says about 99% within 3 dB at 3.5 to 6 GHz, bare and coated, from two shorter round bodies. On this one it is 95.9% bare at 6 GHz and 89.3% with the coating at 5 GHz.

## Four causes

1. **The sums between triangles that lie apart are too coarse.** They take three points in each triangle. For a wave that runs along the skin this is wrong by a little everywhere, by the fourth power of the side, and it adds up over the length of the body. So it shows near the nose and the tail. Cure: the three points a little nearer to the middle of the triangle and a little lighter. Then the error is zero for waves that run along the skin with the speed of light ([`three_points.diff`](three_points.diff)). It costs no time.
2. **The triangles are flat.** At 6 GHz they lie up to 0.28 mm beside the round skin. Cure: the field is corrected after the solution, to first order in that distance, with the currents that are there anyway ([`flat_triangles.py`](flat_triangles.py)). It costs next to no time or memory. The formula holds on balls of metal and of coated skin, against exact series ([`moved_ball.py`](moved_ball.py)).
3. **The share of the magnetic equation, 0.01.** It keeps bare metal right on false resonances, but it is the less accurate equation. At 6 GHz a smaller share brings the looks closer; 10 GHz is being checked. On the false resonance of a thin closed box at 1.4 GHz a share of 0.002 protects as well as 0.01 (0.009 and 0.010 dB off).
4. **Coatings with little loss: too little loss on the inner side of the skin.** On coated skin **Full Wave** solves an electric and a magnetic current, and it is free to choose what the skin looks like from the inside. It takes the coating's own impedance with a resistance of at least 0.1 of its size (`_LOSS` in `full_wave.py`). A coating with little loss guides a wave along the skin. With so little loss inside, the same wave also runs along the inner side, in step with the outer one, and irregular triangles let one leak into the other. Cure: a resistance of at least 0.3 of its size. That is one number. Coatings that absorb well don't change.

### Bare metal

At 6 GHz, sides of 0.22 wavelengths:

| | Share | Missed | Within 30° of the nose | More than 3 dB off | Within 1 dB | Most |
|---|---|---|---|---|---|---|
| As the tab solves it | 0.01 | 79 | 63 | 55 | 87.0% | 9.1 dB |
| With 1 | 0.01 | 38 | 21 | 16 | 88.7% | 5.4 dB |
| With 1 and 2 | 0.01 | 20 | 10 | 7 | 94.8% | 6.3 dB |
| | 0.004 | 12 | 4 | 1 | 97.4% | 4.3 dB |
| | 0.002 | 9 | 4 | 1 | 98.4% | 3.4 dB |
| | none | 4 | 1 | 0 | 98.4% | 2.5 dB |

### Coated skin with little loss

At 3 GHz with 1.4 + 65j ohm all over, cured of 1 and 2. The sides of 0.22 wavelengths are coarser than the tab's here (0.18, where only 1 look is missed), to bring the error out.

| Resistance inside, at least | Missed | Within 3 dB | Within 1 dB | Most |
|---|---|---|---|---|
| 0.1 of the size of the impedance, as in GRIM | 41 | 97.4% | 80.7% | 10.9 dB |
| 0.2 | 9 | 99.4% | 86.8% | 8.0 dB |
| 0.3 | 9 | 99.5% | 88.2% | 5.7 dB |
| 0.4 | 10 | 99.4% | 88.7% | 4.3 dB |
| 0.6 | 18 | 99.0% | 85.6% | 4.7 dB |

With the dielectric coating at 5 GHz (12 + 123j ohm) and the tab's own sides (0.209 wavelengths):

| | Missed | Within 30° of the nose | More than 3 dB off | Within 3 dB | Within 1 dB | Most |
|---|---|---|---|---|---|---|
| As the tab solves it | 171 | 105 | 151 | 89.3% | 67.0% | 22.5 dB |
| With 1 and 2 | 182 | 108 | 159 | 88.7% | 66.5% | 10.3 dB |
| With 1, 2 and more loss inside (a resistance of 0.35 of the size) | 24 | 17 | 16 | 98.9% | 92.6% | 16.7 dB |

### Does more loss inside harm elsewhere?

Coatings that absorb next to nothing, on two disks, a tube with flat ends and a cone with a round base, 0.75 to 3 GHz, against GHOST's exact answers; 11 cases each, both with the three points of 1:

| Coating in ohm | Within 3 dB, 0.1 as in GRIM | Within 3 dB, 0.3 | Within 1 dB, 0.1 | Within 1 dB, 0.3 |
|---|---|---|---|---|
| 5 - 150j | 92.4% | 92.3% | 65.7% | 67.6% |
| 0.5 + 188j | 99.8% | 99.8% | 96.8% | 96.9% |
| 60 + 170j, 30 - 60j (not changed by it) | 100.0% | 100.0% | 99.1%, 99.8% | 99.1%, 99.8% |

So short bodies stay as they are. The first coating stays GRIM's weak spot.

## A packed matrix

**Full Wave** keeps its whole matrix in memory. That sets the highest frequency that fits. Codex's solver keeps a compressed one. [`packed_matrix.py`](packed_matrix.py) does that for GRIM's own equations, in about 200 lines of NumPy and SciPy. It cuts the body in two, and each part in two again, always where the cut meets the least skin: across the body between two sets of fins, or along the root of a wing. What the two sides of a cut do to each other is kept as the product of two thin matrices. The equations are still solved directly, so every further look costs little, and nothing is iterated.

- [`whole_body.py`](whole_body.py) has it, and the correction for the flat triangles, inside GRIM's own class `System`. It needs no mirror plane.
- [`packed_planes.py`](packed_planes.py) uses mirror planes, too.

Against the whole matrix, the same triangles, `tol=3e-4`:

| | Unknowns | Whole matrix | Packed | Farthest apart at -40 dBsm or more |
|---|---|---|---|---|
| The long round body, 3 GHz | 16,461 | 2.17 GB | 0.55 GB | 0.01 dB |
| 84 in vehicle with four canards and four tail fins, 3 GHz | 17,931 | 2.57 GB | 0.62 GB | 0.02 dB |

At 6 GHz the long round body as a whole takes 1.66 GB instead of 7.65 GB (30,918 unknowns, at most 2.98 GB in use). With 1, 2 and a share of 0.004 it misses 15 of the 1,448 looks; 97.3% are within 1 dB, the farthest is 4.2 dB off.

## To repeat it

```
git -C CHECKOUT apply three_points.diff                         # and build the library: GRIM_Backend/po/calculation/native/build.py
python round_body.py make body.npy
python round_body.py exact CHECKOUT 6 exact.npz
python flat_triangles.py CHECKOUT body.npy 6 nose=y side=0.22 share=0.004 out=found.npz
python round_body.py score exact.npz found.npz found_fixed.npz
```

The first takes a `main` from 2027-01-01 on. At 6 GHz the solution takes about a minute and 2 GB on four cores.
