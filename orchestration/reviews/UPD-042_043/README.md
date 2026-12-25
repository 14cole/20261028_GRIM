# Review of UPD-042 and UPD-043 (Assembly)

| | What | Result |
|---|---|---|
| UPD-042 | A wing that the body mesh already holds no longer hides itself. Seams and gaps no longer fade toward edge-on unless asked to | Right. Two points of the first version are corrected |
| UPD-043 | Estimate from mesh: a body response from the mesh alone | Level, phase and polarization are right. Two points of the first version are corrected |

The owner agreed to both, the changed fade included. The updates share a branch, so they are merged together.
Everything below is settled since `2446c8b8`, and all checks here are right on Windows and Linux with the final version `8fbfae0c`. The rest of this page describes the first version.

Tested on `3683bb7d` with `main` and UPD-039 to 041 and 044: every test passes on Linux and Windows, and nothing else in the suite changed.

## What holds

Checked with solutions of my own, not with GRIM's:

- **No fade is right.** `groove_near_edge_on.py`: a groove around a cylinder, 3 to 5 degrees above the skin, exact with and without the groove. VV is +1.2 dB off without a fade and -10.4 dB with the old one. HH is 4 to 8 dB low without, 20 to 33 dB with it.
- **The body estimate is right**, file and all. `full_wave_box.py` solves a tilted metal box of 2.4 x 1.5 x 0.9 wavelengths with a full-wave method:

  | Look from | VV | HH | VH |
  |---|---|---|---|
  | Elevation 0 | -1.1 dB, 6° | -0.9 dB, -1° | -1.9 dB, 7° |
  | Elevation 30 | -0.6 dB | -0.5 dB | -1.3 dB, 1° |

  Level and phase of the estimate against the exact result, over all azimuths. The sign of VH is right.
- About 20 kinds of wings in their own mesh keep their level within 0.1 dB: swept, tapered, twisted, kinked, mirrored, with a flap, with an open tip.
- Vehicles saved by versions 5 to 9 keep their result when they are opened, built, saved again and run unattended.
- 110,000 triangles: 1.5 s for 40 looks, 240 MB.

## What had to be corrected before merging

The first three have a tried remedy in `tried_fixes.diff`. It applies to `0d5cb722`, the commit of UPD-045 on the same branch, where all four points are unchanged. On that commit the assembly tests pass with it, and on `3683bb7d` every test does.
Each point has a check that takes 10 to 50 seconds and ends with `ALL RIGHT` or the number of wrong cases.

### 1. An older vehicle changes its result when its line CSV is chosen again

`old_vehicle.py CHECKOUT`

A version 9 vehicle keeps its fade of 10 degrees when it is opened. If its line CSV has moved or was edited, and is chosen again, the fade is gone without a word: the seam goes from -68.93 to **-59.79 dBsm**. On `main` it stays at -68.93.

Choosing a CSV first empties the response table (`panel.py`, `_placement_csv_changed`), and the empty table is then stored in the vehicle (`_pull_values`). The settings were also lost before this update, but then the default was the same fade.

**Tried:** the vehicle keeps the settings of names that are missing for the moment. Another vehicle opened afterwards does not inherit them.

### 2. Triangles without a height become sharp edges

`estimate_cases.py CHECKOUT`

CAD programs write such triangles where a corner lies on another face's side. Their direction is rounding noise or zero, which reads as a sharp edge on every side. In UPD-045 their area is also a divisor (`_Bounces.gradient`, "invalid value encountered in divide").

A flat box of 0.4 x 0.2 x 1 m, 10 GHz, 30 to 75 degrees from its end, average against the same box without them:

| Six triangles, height | VV | HH | Message |
|---|---|---|---|
| 0 | +10.1 dB | **+21.4 dB** | None |
| 0.1 to 10 µm | +6.7 dB | +5.6 dB | "Too coarse", "inner corners": both false |

One such triangle on a barrel changes single looks by 3 dB.

**Tried:** such a triangle takes the direction of the neighbor on its longest side, up to a height of 1e-4 of the body size. All cases are then within 0.1 dB of the clean mesh, and the false messages are gone.

Build refuses a mesh with triangles of exactly zero area ("triangle surface contains a degenerate triangle"), the estimate does not. One answer for both would be better.

### 3. Which wing is "already in the mesh"

`wing_places.py CHECKOUT`, a wing 12 cm wide and 16 mm thick:

| Case | Now |
|---|---|
| The meshed wing sits 4.5 to 7.5 mm higher | The part disappears (-110 dB) without a word. So it did before the update |
| The same with a body estimated from that mesh | From 7.5 mm on it is built and counts twice, without a word |
| The part lies wholly inside the body, for example inches instead of meters | "Already in the body mesh. Its own surface there does not hide it", though it adds nothing. With an estimated body the build is refused: "it would count twice" |

The test asks whether two of three points in the middle of the section are hidden. A small offset moves them out of the mesh, and any body around the wing hides them too.

**Tried:** the mesh holds the wing where it has a surface within the drawn section and its slack, and nothing beyond it in the same direction. That decides all these cases, the 20 kinds above, thin sheets and mesh wings that end earlier. A wing whose span line is hidden from all sides is reported as inside the body. It costs 0.1 s with 80,000 triangles and 48 stations. A sheet that lies exactly on the span line is not recognized.

### 4. The promised accuracy near the nose is too good

`estimate_cases.py`, last lines. The guide says "Within 30 degrees of the nose: up to about 3 dB". At 6 GHz, average over 0 to 30 degrees, exact against estimate:

| Body | VV | HH |
|---|---|---|
| Pointed nose, cylinder, flat base, 12 wavelengths | -4.6 dB | -5.7 dB |
| The same with a boat tail | -7.3 dB | -9.9 dB |
| Pointed at both ends, 10 wavelengths | **-29.3 dB** | -4.8 dB |

The estimate is always too low there, and these are the shapes and looks that matter most. What is missing are the waves that run along the skin, as the guide says in general.

Please correct the tables in `ASSEMBLY_WORKFLOW.md` and `NUMERICAL_METHODS.md`, and say it where the result is shown: near nose and tail of a pointed body the real return can be 5 to 10 dB higher, and far higher where both ends are pointed.

## Better corrected too

5. **"The mesh is too coarse" is said of exact meshes.** Any crease below 30 degrees counts as a curved skin drawn too coarsely: a cone on a cylinder "is good to about 1.5 GHz", with 256 triangles as well as with 102,400 that give the same result. Flat-sided wings and faceted bodies get it too. A round body drawn with 8 or 10 sides gets no word, though it is 9 or 4 dB low from the side. If the two cannot be told apart, the text should name both: a real crease needs no finer mesh.
6. **A fin drawn as a sheet with two sides returns from one side only** (2.0 and 0.0). The second side has the same corners and is dropped as a duplicate.
7. **The mark "estimate" is lost when the Assembly tree adds up estimates** (`GRIM_Backend/assembly/tree.py`). It is also lost in Datasets when a file is cropped, shifted, thinned out, joined, stitched, added or subtracted. That part lies outside the Assembly tab and goes to the Plotting session.

## Small

8. Closing GRIM during an estimate is refused with "Feature validation is still running; wait before closing", and nothing is canceled. Cancel took 8 to 21 s with 100 frequencies or more, because it is not looked at between frequencies.
9. Unused import `line_fade_advisory` in `tools/GHOST/ghost_backend/assembly/workflow.py`.
