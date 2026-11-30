# Independent controls for endpoint projection

Five known-coordinate tests exercised the geometry preprocessor before any field calculation. All used 4.4 GHz, 12 points per wavelength, six dyadic end layers and a 1 mm detector cutoff. All contours were disjoint closed PEC polygons in metres. The registrations and expected coordinates are in `PLAN.md`. We matched each reported projection to the expected physical point within 2 pm. A separate segment-coverage check verified that every reported point became a mesh endpoint and that the generated panels covered every original physical side exactly once, to the same coordinate tolerance.

| Input | Geometrically visible projected endpoints | Found | Unpredicted | Emitted panels |
|---|---:|---:|---:|---:|
| Two offset rectangles with a 0.45 mm gap | 2 | 2 | 0 | 144 |
| Same contours rotated 23°, translated, re-ordered and reversed, with three added collinear vertices | 2 | 2 | 0 | 144 |
| Third PEC rectangle blocks the middle of the gap | 6 | 4 | 0 | 216 |
| Third PEC rectangle blocks both original endpoint sight lines | 4 | 4 | 0 | 222 |
| Original gap increased to 1.01 mm | 0 | 0 | 0 | 122 |

The partially blocked case exposes a deliberate limitation. The right body’s ends project to `(0, 0.003)` and `(0, 0.014)` on the left wall. The third body occupies only `0.006 ≤ y ≤ 0.011`, leaving both short normal paths clear. The detector rejects the whole partly blocked facing pair, so it ignores those two visible points. It still emits four points corresponding to the nearer occluder tips. With a blocker long enough to intercept both normal paths, it correctly omits the blocked projections and keeps the four physically visible ones. These are geometric findings. The study supplies no field-error or runtime measurement on these synthetic controls.

Run `python check.py` followed by `python verify.py` from this directory after unpacking the evidence. `check.py` imports `../detector/facing.py` or accepts an explicit `--detector` directory. `results/` contains each original `.geo`, the generated literal mesh, the complete geometry-only plan and the scored endpoint list. `verify.py` checks the stored correspondence and physical tiling independently from the detector. The tests cover the chosen coordinate scales and cutoff on this Linux host.
