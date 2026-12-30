# Item 8 — independent numerical fixtures

Run from bench. These are field benchmarks for precise synthetic inputs. They contain no measured data. The checks load numeric files in seconds. The commands to generate the fields can take longer.

| Target | Stored field, script and conventions |
|---|---|
| Smooth PEC ellipse, dielectric ogive | [curves](../curves/README.md), fields.json and generate.py. Complex amplitudes, separate channels, synthetic geometry. Run `python curves/fixtures.py`. |
| Sharp PEC wedge | fields.json and store.py. Clockwise triangle (0,0), (0.08,0.02), (0.08,−0.02) m. 1 GHz. Values are plane-wave projection divided by 2 sqrt(k), magnitude sqrt(width). Graded Nyström rule in weak/reference.py. |
| Coated rectangular corner | Same files. 40 × 10 mm backing with 20 × 5 mm absorber touching 200 ohm patches, 3 GHz. See plane/jump.py and plane/README.md. Complex exterior Green projection, magnitude in 2-D B units. |
| Empty and filled sector grooves and their difference | [groove](../groove/README.md), fields.csv. Run `python groove/fixtures.py`. Includes analytic derivation and test-helper failure. |
| Straight filled slots and circumferential grooves | [oblique](../oblique/README.md), exact columns of measurements.csv and rings.csv. These use negative time convention. Read the field definitions before use. |
| Cones, double cones, blunt edges | [round](../round/README.md), accepted rows of refs.jsonl and refined cases in refine.jsonl. Maxwell fields in radius units, axial backscatter only. |
| Narrow open slots in a finite panel | [plane](../plane/README.md), seam0.0005.npy and seam8e-05.npy. First axis in increasing quadrature order, second plain and slotted, last 0 to 90 degrees in 5 degree steps. Subtract complex rows before taking magnitudes. |

Run `python fixtures/store.py` to check the local fixtures or add `--build` to regenerate them from independent numerical methods. Compare the magnitudes of the wedge and corner via `compare_magnitude(case,pol,angles,values)` for wedge or corner, HH or VV, angles [0,75,200] degrees. Stored raw complex values are provided for reproducibility. Their absolute phase/sign to the GRIM export was not verified, so this comparator uses magnitude. Last quadrature changes were 0.00152 dB or less for the wedge and 0.01726 dB or less for the corner. A 4% gain error must fail.

These are reference scripts only. No production test or default was changed. A smooth reference includes geometry error if compared to a polygon. The [separate 240-side check](../split/README.md) attributes most of the original open HH discrepancy to the drawing.
