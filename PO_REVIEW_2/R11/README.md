# PO SOLVER CROSS REVIEW 2 (Codex): R11

**Turning a mock-up by 33° changed 24 of 560 PO levels by more than 3 dB, mirroring changed seven, and the scaling and duality checks passed all 560 each.** The sample contained 10 distinct meshes. The broader geometry survey covered 1,000.

Run `bash PO_REVIEW_2/R11/run.sh` from the repository root with the project dependencies. To regenerate only the figures and summaries from the saved CSVs run `python -B PO_REVIEW_2/R11/report.py`. The checks ran on Linux with Python 3.12, NumPy 2.3.5 and SciPy 1.17.0 against GRIM `c7edff98ee165cc1e925faa015015b7656e497e1`. These scripts and generating geometries were built by Codex outside GRIM.

## Invariance and nearby samples

[All levels and changes](laws.csv) · [Counts by depth and polarization](depth.csv) · [Reproducer](laws.py)

Ten fixtures cover two examples per family (IDs 0, 13, 18, 23, 32, 39, 49, 55, 64, 78). They use the original mesh coordinates, automatic bounces and the actual PO `MeshShape` and `MeshBody.fields` paths. The test transforms both co-polar channels and the cross term back to the radar basis as the tab does. The base azimuths are 11°, 11.0001°, 37°, 79.5°, 103°, 161°, 213° from +x toward +y, elevation 13°. Frequencies are 2, 5, 5.0001 and 10 GHz. Closely spaced pairs count separately. The levels are strongly correlated.

| Check | VV changes over 3 dB | HH changes over 3 dB | Largest absolute change |
| --- | ---: | ---: | ---: |
| Mirror the x coordinates and use 180° minus azimuth | 3/280 | 4/280 | 8.456 dB |
| Turn about +z and advance the radar by 33° | 14/280 | 10/280 | 9.615 dB |
| Double all lengths, halve frequency and divide field by two | 0/280 | 0/280 | <0.000001 dB |
| Swap VV and HH and invert normalized impedance | 0/280 | 0/280 | <0.000001 dB |
| 11° to 11.0001°, all frequencies | 0/40 | 0/40 | 0.015 dB |
| 5 to 5.0001 GHz, all azimuths | 0/70 | 0/70 | 0.068 dB |

All but duality use bare metal. Duality compares levels at normalized impedance 0.48 + 0.26i with the opposite channel at its reciprocal. The complex distance in the raw table is direct subtraction before any sign adjustment for duality. Only level invariance was scored.

The reference is the same untransformed run for each law. The predicted physical change for the first four tests, after the specified normalization, is exactly 0 dB. Absolute physical error remains unknown. The final two checks measure local changes only. There is no exact zero-change law for either one. A small local change alone cannot verify accuracy.

| Mesh ID | Triangles | Test | GHz | Base az | Pol | Original dBsm | Changed dBsm | Difference dB | Depth dB |
| --- | ---: | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 78 | 1,020 | Mirror | 10 | 161° | VV | −23.469 | −20.132 | +3.337 | 9.451 |
| 78 | 1,020 | Mirror | 10 | 213° | HH | −43.190 | −34.734 | +8.456 | 29.172 |
| 39 | 840 | Turn | 10 | 79.5° | VV | −49.166 | −39.551 | +9.615 | 44.482 |
| 39 | 840 | Mirror | 10 | 79.5° | VV | −49.166 | −55.991 | −6.825 | 44.482 |

The depth uses the peak over both channels and sampled azimuths of each mesh and frequency before the transformation. Intervals include the lower bound. No weak returns were excluded.

| Test | 0–10 dB | 10–20 | 20–30 | 30–40 | 40–50 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mirror | 1/240 | 0/203 | 2/97 | 1/14 | 3/6 |
| Turn | 0/240 | 10/203 | 5/97 | 5/14 | 4/6 |

![Sampled levels and changes for the largest mirror and turn discrepancies](laws.png)

These are repeatability failures. The shapes, viewing angles relative to the object and physical polarization relation did not change. A fixed approximation to the same geometry should respect the transformations. The comparison does not isolate any one mesh, illumination or ray-sampling decision as the cause.

## Geometry coverage

[Every generated case](shapes.csv) · [Groups](summary.csv) · [Generator](shapes.py) · [Paired controls](controls.py)

Case i uses NumPy seed 140081000 + i. The surfaces have 24, 32, 40 or 48 sides and four front profiles (cone, parabolic taper, rounded and truncated). Each includes a cylindrical section. The five families have four rear panels, two swept wider panels, three rear panels, four front and four rear panels, or four rear panels plus a closed side fairing. The last is a solid shape. This test does not cover flow-through scoops. Regular and irregular meshes each include one-piece and touching-solid versions. Irregular meshes vary ring angles, diagonals, interior splits and triangle order. The two solids at a joint draw opposite diagonals on the hidden face. Additional variations include rigid pose, translation and binary32 rounding.

The 1,000-case screen checks `MeshShape` for exceptions, connectivity, open components, missing selected tip edges and unexpected sharp candidates in the smooth band from 22.501% to 35.999% of body length. Each selected tip edge is an unsplit 90° corner running along the outer end face. A match requires both endpoints within one millionth of body length in each coordinate, allowing either traversal order. The smooth-band check uses edge midpoints. These are raw candidates before wavelength, joint weighting and occlusion. They do not enumerate all effective diffracting edges.

Round-body recognition now covers all 1,000 meshes. The first 80 cover every combination of family, front profile, mesh regularity and number-of-solids category. The expanded run reproduced every previously populated field in the [first 160 outline checks](https://github.com/14cole/20261028_GRIM/blob/2b75652/PO_REVIEW_2/R11/shapes.csv). The geometry reference is the generating axis and maximum cylindrical radius, excluding attachments. The 1% screen is a diagnostic chosen for this study, with no implication about a dB limit.

## Three findings

**The round-body outline can include an attachment.** All 1,000 searches returned an outline. In 31 cases, the maximum extracted radius exceeded the generating radius by more than 1%. The excess ranged from 4.24% to 104.73%, with a median of 10.74% among these 31. No span differed by over 1%. The [PO dispatch replay](dispatch.csv) passed the actual skin labels and confirmed all 31 radii. The largest was case 372, which gave 100.250 mm for a 48.967 mm radius despite finding the correct axis.

All 31 cases had a single solid (31/500 versus 0/500 with touching solids). By family these were 18/192 with two sets of panels, 8/208 with four panels, 3/192 with a fairing, 2/200 with three panels and 0/208 with two wings. These are groups with different random draws, so the count does not isolate the causal effect of splitting a solid.

Case 52 is a regular, one-piece, 768-triangle mesh with two sets of four panels. Its true cylinder radius is 54.346 mm. The [actual PO dispatch](../../GRIM_Backend/po/calculation/mesh_estimate.py#L1480-L1493) accepted 110.840 mm in the front panel band, an excess of 103.95%. Rotating the same coordinates 15° about the long axis changed the maximum to 57.049 mm. The body axis was correct. A narrow panel in a meridional cut cannot represent an annulus. [Extracted outlines for six roll angles](profiles.csv) are included. No hybrid field was run here.

![The fitted profile changes with roll](profiles.png)

**Three known right-angle corners disappeared.** All 1,000 inputs kept the expected closed component counts with no exceptions and no unexpected raw edges in the selected cylindrical band. Three of 8,688 selected tip edges were missing, one each on meshes 39, 787 and 851. All three were irregular and used multiple solids. In the [case 39 replay](sliver.csv), one incident triangle's minimum altitude was 0.0932 mm, below the 0.1815 mm threshold. [Normal replacement](../../GRIM_Backend/po/calculation/mesh_estimate.py#L588-L618) made the apparent turn 0° at a true 90° edge. Temporarily setting the strip threshold to zero in memory restored the edge. This identifies a failure of the thin-strip heuristic. Disabling it globally was neither evaluated nor proposed. No level error is attributed to this classification alone.

**The bounce calculation magnifies at least one turn discrepancy.** In the [case 39 replay](repeat.csv), at 10 GHz, 79.5°/13° VV, a 33° turn changed the one-bounce value from −47.775 to −48.484 dBsm (−0.709 dB), compared with +9.615 dB on automatic. The axis-aligned extent fell from 1.815 to 1.623 m, changing 33,367 surface pieces to 45,919 and 21,056 starting tubes to 31,376. The mirrored case also changed the number of traced points, even though its extent did not change. These observations document numerical sensitivity. They do not isolate a unique cause or establish absolute scattering accuracy.

No GRIM code changed. The geometry and field checks use different sample sizes. The figures above cannot be treated as failure probabilities on a population of actual vehicles.
