# R5 · Geometry and numerical method

[Exterior and shared edges](vehicle.py) · [Direct solver](direct.py) · [Coupled solver](mix.py) · [Tab driver](tab_run.py) · [Scoring](score.py)

## Targets

Both perfect conductors are 240 mm long and 48 mm across the cylinder. The axis runs from z = 0 at the aft disk to z = 240 mm at the nose. The radius increases linearly from 16 to 24 mm over the first 60 mm. The straight cylinder ends at 156 mm. The 84 mm tangent ogive follows a circle of radius 159 mm with center 135 mm off the axis on the opposite side.

Every root spans z = 12 to 48 mm on the taper and 11.25° around it. Radius thus changes from 17.6 to 22.4 mm **within** the root. Each root is an opening in the wall. The fin closes the opening with two side surfaces, two swept end surfaces and a 3 mm thick tip. The tip plane lies the specified radial span past the mid-root chord. The tangential position of its center may differ from that of the centerline at the root. Corresponding vertices are joined by straight rulings.

| Shape | Root azimuth | Span, mm | Tip z interval, mm | Tangential shift, mm |
|---|---|---:|---|---:|
| quad | 12°, 102°, 192°, 282° | 24 | 4 to 22 | 0 |
| offset | 19° | 32 | 2 to 21 | +6 |
| offset | 158° | 19 | 10 to 30 | −4 |

The offset case retains neither a rotation sector nor a common fin sweep. The asymmetric case uses the same mode limit, seam rule and quadrature as the four-fin case. Both shapes test the connection on a changing radius. They are scale examples. The PO estimator flagged the 2.4 wavelength length at 3 GHz.

## Reference

Codex built the whole-conductor Galerkin solver outside GRIM using the [pinned external kernels](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). It checks outward orientation, a positive volume, Euler characteristic two, opposite edge traversals, and root-edge incidence by two identifications. Each root edge carries one ordinary Rao–Wilton–Glisson basis. The complete conductor, including nose and tail, is discretized on the same connected mesh. Quad uses all four signed cyclic sectors after matching the rotated triangles and edges. Offset uses a full dense matrix.

| Shape | n | Whole triangles | Whole unknowns | Band triangles | Band unknowns | Physical root edges |
|---|---:|---:|---:|---:|---:|---:|
| Quad | 3 | 2,880 | 4,320 | 1,488 | 2,256 | 80 |
| Quad | 4 | 5,248 | 7,872 | 2,688 | 4,064 | 112 |
| Offset | 3 | 2,440 | 3,660 | 1,048 | 1,596 | 40 |
| Offset | 4 | 4,408 | 6,612 | 1,848 | 2,804 | 56 |

Use 8n sectors around the body, 5n intervals along the taper, 4n on the cylinder and 4n along the ogive. n = 3 uses one angular interval across each fin. n = 4 uses two. Diagonal reversal changes every quadrilateral. Both polarizations use azimuths 0° to 355° by 5° from +x toward +y. Elevation is −60°, 0° and +60° from the waterline, respectively 30° from the tail, broadside and 30° from the nose. Repeated azimuths on the symmetric body are correlated.

Each nominal reference is electric field integral equation (EFIE) on the n = 4 mesh. Compare both EFIE and equal-weight combined field integral equation (CFIE) on n = 4, n = 3 and n = 3 reversed. A sample passes the screen if its six levels span at most 0.5 dB. Both solutions share some kernels and the same geometry. The spread measures sensitivity. Physical uncertainty remains unknown. Field levels are 10 log₁₀(4π |F|²) dBsm for a complex amplitude F in meters. Depth is below the nominal sampled azimuth peak at the same shape, frequency, elevation and polarization. All level differences subtract nominal. Counts include every weak sample unless labeled screened.

## Mixed exterior and controls

The [Round 5 construction](../../PO_REVIEW_5/R2) becomes a two-radius interface. The band of wall triangles extends one extra axial row beyond each end of the complete root. With n = 4 the seams are at z = 9 and 51 mm, of radii 17.2 and 22.8 mm. Each boundary edge gets a half basis carrying unit outward flux. Project that flux uniformly over the corresponding circular arc using the actual radius of that seam. The m = 0 term integrates back to one for every edge. The opposite sign at the upper endpoint accounts for the direction of the meridian.

The two unaltered GHOST end-piece solvers include the aft disk and the entire nose. The electric integral equation couples the two end pieces to each other and to the band. Retain all signed orders −32 to +32. The external code eliminates the free end currents by block Gaussian elimination and solves the reduced band for all looks. Intermediate limits at 8, 16 and 24 monitor sensitivity. The ring representations differ between polygonal chords and continuous arcs. Finite mode truncation and local triangle resolution both matter. The root-zero experiment constrains current across the **physical** junction while leaving all mutual fields and artificial seams active. It is a deliberately altered control. No GRIM setting blocks that current explicitly.

The PO and option columns use the submitted 596312f7 solver via the [Round 5 file driver](../../PO_REVIEW_5/R6/tab.py). It imports the same whole n = 4 exterior as STL in meters, runs 3 and 5 GHz together with automatic bounces, then reads the saved fields. Its round-body option substitutes a bare-body contribution. Codex's mixed external solver solves a different system. The application's GHOST BOR sources were identical to c7edff98 in this comparison.
