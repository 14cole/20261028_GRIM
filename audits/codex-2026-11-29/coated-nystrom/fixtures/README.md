# Literal PEC-core / dielectric-coating fixtures

All three geometries are synthetic, in meters, with one homogeneous coating at relative permittivity 2.6−0.12i and relative permeability 1.15−0.04i, exterior air, and an ideal conducting core. Frequency is 2.5 GHz. Monostatic directions are 0, 2, …, 358 degrees. The complex field is referenced to the global origin. The geometry has a lateral offset from that origin. Inferring a phase from an origin-centered magnitude would discard physical information.

| Fixture | Exterior / core edges | Description | Minimum coating width |
| --- | --- | --- | ---: |
| regular32 | 32 / 32 | Concentric regular polygons inscribed in circles of 50 and 35 mm radius, both centered at (11, −7) mm and both with first vertex in the positive x direction | 14.928 mm |
| asymmetric | 10 / 8 | Unequal edge lengths and unequal outer and core aspect ratios; both boundaries convex, off-center, with different angular orientation | 14.769 mm |
| near_gap | 10 / 8 | The same literal polygons as asymmetric with an additional rightward translation of the core only | 0.800 mm |

The JSON file is the geometry interface. `outer_ccw` and `core_ccw` list vertices counterclockwise and implicitly close the contour on the last-to-first edge. Arrays `eps_r` and `mu_r` are real and imaginary parts. No interpolation of the straight edges is intended. Native input uses the same coordinates in clockwise order for both loops. The native outer row is `properties: 3 N 0 1 0`; the core is `properties: 4 N 0 1 0`, zero backing impedance. These match the packaged example `tools/GHOST/ghost_backend/geometry/geometries/material_examples/type4_pec_backed_coating.geo`. The production run metadata confirmed the explicit coupled regional coating formulation on both polarizations without a thin-layer substitution.

Plain geometry files start with N=1. The reference runner substitutes N independently of the JSON geometry. The corresponding `*_auto.geo` files use N=0 so Automatic may choose its own mesh. The generator checks convexity of both polygons and strict nesting using the half-planes of every literal edge. For a convex outer polygon, the minimum distance to its supporting half-planes from the core gives the minimum coating width. The reference runner checks that the parser reproduces the exact JSON coordinates and all endpoints match after reversing the order.
