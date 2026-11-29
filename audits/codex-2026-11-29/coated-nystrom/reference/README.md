# Independent GHOST reference fields on the literal coating boundaries

We ran 22 single-process, two-polarization, 180-angle calculations on the shipping 2-D GHOST backend. Each size was a separate process pinned to CPU 3 with one OpenBLAS, OpenMP and assembly thread. The solver used Dense, straight panels, explicit subdivision counts, global meshing, batches of 64, native condition estimation and the strict discrete gate. Sweep RHS compression was off. The geometry parser verified all endpoints against the shared, counterclockwise JSON polygons. All runs used the explicit multi-region coating formulation and passed both discrete quality gates. The production shared libraries and observed settings are listed per run. `_s<N>.npz` denotes P1, and `_s<N>_p2.npz` denotes a quadratic basis. Both P1 and P2 use the same literal straight-edged physical geometry.

For each polarization we compared all complex amplitudes, taking the largest absolute discrepancy divided by the largest absolute field of that reference channel over the entire angular grid. The finest P1 run is the primary numerical reference for each shape. The P2 column compares it with an independently assembled quadratic solution on a coarser mesh. These are measured indicators of discretization sensitivity, not rigorous error bounds.

| Geometry | Primary P1 file | P1 panels / unknowns per polarization | Last P1 refinement change, TE / TM | Fine P1 vs independent P2, TE / TM |
| --- | --- | ---: | ---: | ---: |
| Concentric regular polygons | regular32_s16.npz | 1,024 / 1,536 | 2.03e−5 / 5.61e−6 | 3.24e−6 / 6.98e−7 |
| Asymmetric | asymmetric_s128.npz | 2,340 / 3,620 | 1.18e−5 / 1.36e−5 | 7.45e−6 / 7.79e−6 |
| Offset 0.8 mm gap | near_gap_s128.npz | 2,340 / 3,620 | 1.32e−5 / 8.76e−6 | 7.08e−6 / 4.76e−6 |

Native `panel_count` can exceed the product of the user subdivision count and number of edges because the mesher adds subdivisions including corner handling. All three references cover **both polarizations**, 180 equally spaced monostatic directions spanning 360°, 2.5 GHz, and no smoothing of polygon corners. The regular-polygon reference corresponds to a literal pair of 32-gons, physically different from concentric smooth circles.

Each NPZ contains `angles_deg`, complex `TE` (= VV) and `TM` (= HH), and the nine native numerical output columns per channel in `table_VV` and `table_HH`. The JSON gives column names, strict discrete gates and values, conditions, formulation, geometry-input SHA-256, actual panels and unknowns, wall time, and high-water process RSS. Field units follow the native complex-amplitude convention, with cross section |B|²/(4k). Wall times cover parsing, the canonical two-polarization numerical entry point, diagnostics and formation of the public return object. Interpreter startup and archive serialization fall outside the timings. Peak process memory comes from Linux ru_maxrss. These deep fixed-mesh reference solves resolve differences between algorithms; their wall times should not be used as a substitute for an efficiency comparison with a shipping job selected to the same error tolerance.

Run from the parent study directory in a working GHOST environment. Historical checkout main is `0ebf02758a37f65237cc5fbadea7dda5f31b1892`. CPU 3 is a reproducibility setting for this host; select an allowed CPU if reproducing elsewhere.

```sh
python fixtures/generate.py fixtures
sh reference/run_suite.sh "$CHECKOUT"
sh reference/refine.sh "$CHECKOUT"
python reference/convergence.py reference --output reference/convergence.json
```
