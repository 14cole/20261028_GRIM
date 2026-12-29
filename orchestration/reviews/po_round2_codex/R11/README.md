# PO SOLVER CROSS REVIEW 2 (Codex): R11

**Verdict.** All 5,000 valid mesh imports preserved the geometry and topology, but malformed material FACET files could silently change vertex references or merge material IDs.

## File input faults

At `c7edff98ee165cc1e925faa015015b7656e497e1`, Codex ran one valid two-face control and 12 malformed or surplus-data controls through `read_surface_blocks`, followed by `TriangleSurface` when the reader returned. [The recorded outcomes](results.json) include the faces, blocks and rejection messages.

- In the [material FACET reader](../../../../GRIM_Backend/geometry/surface.py#L161-L182), a vertex ID of 2.9 became 2 and a material ID of 7.9 became 7. In a separate file, 7 and 7.9 collapsed to one block named after the piece. The indexed reader rejected a fractional vertex ID. The material reader converts an entire floating-point table to integers before checking the range.
- A zero-face binary STL passed [the reader's area check](../../../../GRIM_Backend/geometry/surface.py#L192-L204) as an empty array. The surface constructor then rejected it. This is a disagreement between two checks. No crash occurred.
- With an extra face after the declared count, the material reader kept the declared faces and ignored the extra one. The indexed reader rejected surplus data. This is a format difference whose intended behavior needs confirmation.

The reader rejected seven of the 12 adverse controls. Four passed both stages and the empty STL stopped at the second stage. Possible changes for separate review are to validate integer fields before conversion and reject empty arrays in the reader. No application code changed.

## Valid files

The independent fixtures were closed polygonal prisms with 3 to 12 sides and 12 to 96 triangles per file. There were 504 single solids and 496 pairs of separated solids, with 500 regular and 500 irregular meshes. Each case used one format and five trials. Those were the original, a reflection with winding left unchanged, a 3-D rotation, uniform scaling by a random factor from 0.001 to 1,000, and the opposite diagonal on every side panel.

| File type | Shapes | Imports | Failed | Largest relative area error | Largest relative volume error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Binary STL | 250 | 1,250 | 0 | 2.84e-7 | 3.99e-7 |
| ASCII STL | 250 | 1,250 | 0 | 1.11e-15 | 6.33e-15 |
| Indexed FAC | 250 | 1,250 | 0 | 1.22e-15 | 6.00e-15 |
| Material FACET | 250 | 1,250 | 0 | 8.88e-16 | 3.55e-15 |

The script checks exact coordinates at the file's stored precision, block assignments, input hashes after reading, face orientation after reflection, and closed component counts. For each prism with n sides and two cap centers, the expected counts are 2n + 2 vertices, 6n edges and 4n triangles. Codex computed the reference volume from polygon area times height and the surface area from both caps plus perimeter times height. These checks are external to GRIM. Relative tolerances were 1e-5 for binary STL with float32 coordinates and 1e-11 for text.

This is a file and geometry check only. It excludes intersecting or touching solids, scattering calculations, physical edge classification and round-body recognition. No dB error follows from a geometry tolerance.

## Repeat

Run from the review branch with the project dependencies installed.

`python orchestration/reviews/po_round2_codex/R11/check_mesh.py`

[Script](check_mesh.py) · [Case data](cases.csv) · [Run and input controls](results.json)

Each case uses NumPy's default generator with seed 811100 plus the zero-based case number. Each error column gives the largest absolute relative error over that case's solids and trials. Files are generated in a temporary directory.
