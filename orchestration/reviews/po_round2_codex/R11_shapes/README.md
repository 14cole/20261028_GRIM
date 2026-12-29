# PO SOLVER CROSS REVIEW 2 (Codex): R11

**Verdict.** The round-body detector missed 119 of 200 tessellated spheres and five of 200 single cylinders in random poses, and a paired control showed that rotating the same sphere could change the decision.

## Recognition and geometry are separate checks

Codex generated 1,000 simple meshes with known source shapes. Each was rotated, translated and rounded to binary32 as for a binary STL. The test calls [MeshShape](../../../../GRIM_Backend/po/calculation/mesh_estimate.py#L390) and [find_round_body](../../../../GRIM_Backend/po/calculation/round_body.py#L461) on the resulting coordinates. No fields were computed. A positive means that the function returned an outline. The expected class comes from the intended smooth primitive. A coarse polygon mesh is only an approximation to that primitive.

| Source | Expected | Returned outline | No outline | Exceptions |
| --- | --- | ---: | ---: | ---: |
| Sphere | Yes | 81 | 119 | 0 |
| One cylinder | Yes | 195 | 5 | 0 |
| Two coaxial cylinders sharing an end face | Yes | 200 | 0 | 0 |
| Triaxial ellipsoid | No | 0 | 200 | 0 |
| Rectangular box | No | 0 | 200 | 0 |

The sphere counts with an outline were 0/43 at 16 sides, 0/49 at 24, 29/56 at 32 and 52/52 at 40. The two-cylinder cases started with 8n triangles apiece, where n is the number of sides. All 200 had the expected 6n remaining after the shared internal caps were removed. These were matching faces. Other joints were not covered. The two cylinder groups were sampled independently.

An accepted outline need not have the right dimensions. For 26 of 195 recognized single cylinders the largest outline radius differed from the intended radius by more than 1%. The largest relative difference was 5.7345% (case 376). For the recognized spheres and paired cylinders all radius differences stayed below 1%. The 1% mark is a reporting bin. It is not a GRIM specification.

## Same vertices under rigid motion

The first three intended round cases were replayed with rotation and translation independently on or off and binary32 or binary64 coordinates, for 24 checks.

- Case 0 was a 528-triangle sphere. It returned an outline in all four unrotated trials and none of the four rotated trials. Rotation alone changed the decision even at binary64 precision.
- Case 1 was a 64-triangle cylinder. With no rotation and binary64 coordinates, translating the cylinder changed its relative radius error from zero to 5.4780%. The distance of its center from the reported axis grew to 5.7453% of its true radius.
- Case 2 was a cylinder in two pieces. All eight trials returned an outline and had relative radius error below 10⁻⁶.

These paired checks establish sensitivity to the coordinate frame. They do not establish a root cause or an error in dB. They also explain why the [axis-aligned sphere tests](../R4/README.md) cannot be read as a success rate for arbitrary poses.

## Repeat

`python orchestration/reviews/po_round2_codex/R11_shapes/repeat.py`

GRIM revision `c7edff98ee165cc1e925faa015015b7656e497e1`. The script uses seed 8,111,200 plus the case number. It reports the distance from the source center to the returned axis divided by radius and the absolute fractional deviation of the maximum outline radius. The direction check ignores the sign of the cylinder axis. A sphere has no unique axis, so that angle is omitted.

[1,000 cases](cases.csv) · [Paired controls](poses.csv) · [Summary](summary.csv) · [Script](recognition.py)
