# Does the answer depend on how an edge is written?

The independent six-corner PEC contour at 4 GHz used 180 full-circle monostatic directions, both polarizations, and P2 on shipping Dense. Submitting eight explicitly collinear primitives for each edge or submitting one primitive with eight subdivisions produced the same 63 actual panels. Fields agreed within 1.78e−14 of peak. With three additional half-length end layers at the six physical corners the two input encodings again gave the same 106 actual panels and agreed within 2.75e−14. Per-frequency diagnostics and complex fields use the public solver.

Blindly treating all 48 primitive joins as corners produced 310 actual panels. The measured TE / TM errors against the independent P3 reference were 2.53e−6 / 8.35e−7, versus 3.37e−6 / 9.75e−7 with 106 panels. The last reference change was 1.99e−6 / 9.29e−7. No additional field improvement is resolved against that uncertainty. Both beat the original 63-panel error of 1.72e−4 / 5.44e−5. The 310-panel arm took 4.53 and 7.91 s at 116 MiB; physical-corner-only took 2.04 and 3.43 s at 100 MiB. These runs all include reading geometry through writing raw fields. Time spread reflects contention on this host.

Lack of a strong tangent change is a reason to skip extra corner refinement only. An 80 μm perturbation of one vertex on an otherwise straight edge changed the high-order reference fields by 0.203% TE and 0.156% TM. The angle-based classifier kept the vertex and both original segments. Removing it would have changed the geometry.

A separate 15 GHz P3 test used 16 physical intervals per original edge, or 16 plus three half-ratio corner layers. The ordinary 111-panel case reached 3.88e−5 / 1.62e−5 and already met the 1e−4 target. Corner grading at 150 panels reached 7.86e−7 / 2.69e−7. An ordinary near-equal-size 147-panel mesh gave 2.47e−5 / 1.01e−5. The last reference refinement changed the fields by 2.03e−6 / 9.47e−7, so the small graded errors cannot be ranked to their printed digits. Grading improved accuracy but did not save time to the specified target in this example.

```sh
bash run.sh "$CHECKOUT"
python compare.py
bash run15.sh "$CHECKOUT"
python score15.py
```
