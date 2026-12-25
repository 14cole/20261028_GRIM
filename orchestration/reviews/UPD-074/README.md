# UPD-074: round bodies with flat faces get their result in GHOST

Commit `f35ba048` of the GHOST session. GHOST's exact solver for bodies of revolution (BoR) stopped with "near meridian quadrature did not converge" for many discs, cones with a flat base and stepped bodies, coated ones above all. The owner had asked to look into it.

**State: right.**

## The cause and the change

Two elements on one flat face have no gradient of the Green function along their normal. So their principal-value blocks (MFIE, impedance, cross terms of a dielectric) are exactly zero, and what the quadrature finds there is rounding. Doubling the points can never make rounding converge to 2e-5 of itself, and the solver gave up.

- On one plane these blocks are now set to zero without integration. So far this held for the MFIE alone.
- On faces that lean a little, a component is judged by the usual size of such a block and no longer by its own. What is accepted that way lies below 2e-13 of a usual block.

Both are right by the formulas: three vectors in one plane span no volume.

## What was checked

`flat_faces.py` holds the results against laws that any right solution obeys, with GHOST called as its tab does. On `main` most of these bodies stop.

| Law | Bodies | Result |
|---|---|---|
| Weston: no echo along the axis if the skin has the impedance of free space, or eps = mu | Disc, disc with a leaning rim, cone with a flat base, stepped body | -304 to -325 dB beside the bare metal |
| Electric and magnetic fields change places with eps and mu, or with Z and eta²/Z: VV of the one body is HH of the other | The same four, 60 - 200j ohm and eps 3.2 | Below 0.005 % of the peak apart |
| A body stood on its head | The same four, metal, impedance, dielectric | At most 1e-8 of the peak |
| Faces that lean outward by 1e-12 to 1e-3 wavelengths, as a drawing leaves them | Disc, three materials | The change is in proportion, 4 times the lean, over nine decades |
| Drawn 5, 50 and 500 m away from the origin | Disc | At most 6e-9 of the peak |
| A body of air has no echo | Four bodies | -51 to -69 dB beside the metal, -75 to -79 dB with twice the cells |
| A dielectric film against the exact formula for thin ones | Disc of eps 3.2, 1e-3 to 1e-7 wavelengths thick | 0.01 dB down to 1e-5, 0.3 dB at 1e-7 wavelengths, as on `main` |
| Metal under a layer, against twice the cells | Two discs | 0.05 and 0.08 % of the peak |

Where `main` has a result, for instance for metal discs with exactly flat faces, it is the same bit for bit.

- All recorded results of the suite are those of `main` (2,327 identical).
- All tests and probes on Linux with Python 3.11 and on Windows.

## Seen on the way, not part of this update

A face that leans inward, by however little, gets one cell more at its rim from GHOST than one that leans outward. The other mesh moves the result by up to 3e-4 of the peak. That is far below the error of the mesh.
