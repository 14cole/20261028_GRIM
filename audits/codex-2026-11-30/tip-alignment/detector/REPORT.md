# Detecting facing tips from the input geometry

The detector found the 35 mm overlap and the two interior facing-tip projections of the 0.30 mm PEC twin using the straight input edges alone. Both physical anchors occurred at the expected points `(−0.00015, −0.015)` and `(+0.00015, +0.020)` metres. The mesh matched the manually targeted partition used in the preceding investigation, to a maximum node discrepancy of `1.05e-17 m` at 4.0 GHz and `8.24e-18 m` at 4.4 GHz. No body name, coordinate axis, field, solver decision or reference array enters detection. The solver and independently referenced accuracy trials on these meshes are reported separately.

## Algorithm tested

`facing.py` accepts a restricted, portable subset of the GHOST straight-edge `.geo` syntax: labelled type-2 PEC segments in metres, closed disjoint nonnested simple polygons and empty material tables. Endpoints must form exact degree-two cycles. It reconstructs cycles without relying on the file’s order, orients them consistently, and combines collinear representation primitives into maximal straight sides. A geometry-scaled floating-point tolerance handles coordinate roundoff. A whole-chord check protects against flattening a chain of very small bends that cumulatively forms a curve. Noncollinear physical vertices remain. This research constructor replaces the submitted panel counts with its specified panel partition. Mixed materials, finite-impedance/open sheets, cavities and intended curved surfaces require separate treatment.

For each cross-body side pair the detector uses outward normals, a maximum 5° departure from parallel, and the positive-length projected overlap in a common tangent direction. Both ends of the overlapping span must face the other side and have transverse distance within the chosen cap (1 mm here). It rejects the pair if a different boundary crosses any part of the interior of the convex overlap strip. On a qualifying pair it projects each physical endpoint perpendicularly onto the other side, keeping only visible **strict interior** projections. Previously existing physical corners remain candidate refinement centers even without added projections. Opposing sides with identical end stations can therefore qualify without inserting an interior knot. An independent script recomputes the anchors on separate fixtures in the sibling independent-detector study.

The mesher splits at those anchors, limits the regular center spans to the specified free-space wavelength divided by PPW, and halves each end interval recursively toward its adjacent anchor or corner. The output writes one specified panel per new primitive. Production can add panels as usual. The 5° and 1 mm screens delimit a geometry experiment. They carry no assertion about true field error, nor about the frequency at which a slot enhances fields. A facing corridor can be detected before solving at **both** frequencies, although the recommended mesh and its actual accuracy require separate numerical evidence.

## Control results

| Test | Observation |
|---|---|
| File order, winding, reversed individual rows and seven collinear pieces per edge | Eight true sides, one corridor, two anchors and 190 identical output nodes at 4.4 GHz/12 PPW/six layers. |
| Rotations of 39° and 141°, translation by 10 metres | Same votes and partitions after undoing the transform; maximum world-coordinate node difference `1.78e-15 m`. |
| Asymmetric polygons at 0.70 mm, and a 1° tilt | Both anchors correct on the asymmetric case. For the tilted sides, two projections, with local separations 0.258 and 0.869 mm. |
| 6.5° tilt (short sides) | The 5° cap excluded this pair; an 8° cap included it. |
| No overlapping length, distant pair, same stations, single body | No spurious interior anchors. The geometrically aligned, equal-station pair already ends at its physical corners. |
| Third PEC body partially in the overlap strip | The outside pair is conservatively excluded, even if some endpoint rays are locally clear. The two separate corridors to the central body remain. |
| Genuine 3 µm bend and ultra-finely sampled shallow arc | The bend remains a true extra side. When tiny local turns could cumulatively hide curvature, the whole-chord check refuses the ambiguous input. |
| Nested, intersecting, open, dielectric and impedance records | Explicit refusal. |

At 4.4 GHz and PPW12/L6, an unaligned 40 mm face happens to divide evenly into eight intervals. Consequently **both constructions already contain the projection coordinates**. The regular/dyadically graded control has neighboring spans of 2.5 and 5.0 mm at each projection. Designating these points as refinement centers places 78.125 µm neighbors on **both** sides. The twin therefore tests resolution *around* the projection, not simply the presence of a vertex. The two generated reference-aligned partitions have 182 (4.0 GHz) and 190 (4.4 GHz) submitted intervals, respectively. Native counts can differ from the submitted counts. The literal controls and manual partitions are in `controls/`.

The experiment used all-pairs topology and face tests, with an additional intervening-edge scan for each surviving candidate. This is a small research implementation. In nine geometry-only runs per input, median pre-solve time was about 2.5 ms for the eight-edge twin, 13 ms for the same shape written with 640 collinear primitives, and 36 ms for twelve separated four-edge bodies on this Linux host. These timings include geometry parsing, validation, pair screening and output formatting. A broader study would need a spatial search index and a visibility test that handles partially obstructed corridors without treating a straight isolated endpoint ray as evidence about the broader neighborhood.

## Reproduce

In this directory, using Python and NumPy:

```sh
python check_geometry.py > repeated-controls.json
cmp controls.json repeated-controls.json
python facing.py controls/twin.geo repeated.geo repeated.json --frequency-ghz 4.4 --ppw 12 --layers 6
cmp controls/twin444.geo repeated.geo
cmp controls/twin444.json repeated.json
OPENBLAS_NUM_THREADS=1 python characterize.py > repeated-spacing-and-timing.json
```

`PLAN.md` was recorded before running the geometry tests. `check_geometry.py` regenerates all literal geometric challenge shapes, checks 24 scenarios including six intentional invalid-domain refusals plus the unresolved-chain refusal, and produces deterministic `controls.json`. Its output `.geo` files use only the independent test coordinates specified in the script. `characterize.py` reads the two manually targeted partitions (generated with the previous `precision-controller-review/gap/fixtures.py` at `22f04f5`); the coordinates are data for checking agreement and are never used by the detector. The process timings vary when repeated. This study concerns planar homogeneous PEC inputs. It has no Windows or physical 32 GB desktop measurements.
