# PO Solver tab: what to look at

Read [the rules](README.md) first.

**Files:** `GRIM_Backend/po`; in `tools/GHOST/ghost_backend`: `assembly/{mesh_estimate,coated_skin,ray_view,estimate_advice}.py` and `geometry/{exodus,orientation,occlusion,surface,triangle_tree,quality}.py`
**Guide:** `GRIM_Backend/docs/PO_SOLVER.md`; the formulas are in `tools/GHOST/NUMERICAL_METHODS.md`, "Body estimate from a mesh (PO Solver tab)"
**Tests:** `tools/GHOST/tests/test_{po_solver,assembly_mesh,assembly_surface_files}.py`
**Updates:** UPD-043, 045, 053, 058, 059, 061, 063, 065, 068, 070, 073, 078, 089, 093, 099, 100. The board lists them under Assembly and PO Solver.

The tab is new. It computes what a body returns to the radar from its surface mesh, by physical optics with edges and bounces: an approximation, whose limits the guide names.

## What has to be right

1. **Level and phase** of VV, HH, VH and HV, with the right signs, for meshes in inches, millimeters and meters.
2. **Angles:** azimuth is phi of the mesh's own axes, 0 at +x and 90 at +y, as in SENTRi. Elevation counts up from the x-y plane. The dots, the arrow, the plot and the saved file have to agree on it.
3. **What the radar sees:** shadows, sharp edges (30 degrees, or 10 where the skin doesn't go on turning), and every bounce until the ray leaves the body.
4. **Coatings:** the right impedance at each frequency, on the right triangles, with a material for each block or on an area that a second mesh marks.
5. **The mesh:** pieces drawn inside out, triangles without height, sheets, holes, several bodies, units.
6. **Runs:** the curve that is shown belongs to the run that is marked, and to its settings, also after the entries were changed, after Cancel and after a failed run. The saved file holds what the plot shows, in Plotting and as a body in Assembly too.

## How it has been checked so far

- Tilted metal boxes and bodies with corners of 2 to 5 wavelengths against a full-wave solver that I wrote for this. It isn't part of GRIM: `orchestration/reviews/UPD-042_043/full_wave_box.py`.
- Round bodies, bare and coated, against GHOST's exact solver for them. Long prisms against GHOST 2-D.
- The rays against rays that I followed myself. The order of the angles against a table in SENTRi's form, but not against SENTRi itself.

## Least covered, so good places to start

- **Comparison with an established program**, such as SENTRi, on the same mesh.
- Textbook cases that need no solver: a flat plate, corner reflectors with two and three faces, and a sphere, each turned to skew positions.
- **Steep looks** (elevation above 60 degrees, straight from above and below) and several elevations in one run.
- **Meshes from real programs**, more than 130,000 triangles, runs with more than 2,000 looks, bodies far from the origin.
- Bounces between surfaces of different materials.
- A finer mesh of the same body has to give the same result.

## Known, not a fault

- What the guide lists under "What it counts" and "Accuracy": waves along the skin, slender noses, narrow ducts, cross-polarization of small aircraft shapes, coated noses with bare metal behind them. If your numbers are worse than the ones in the guide, that is a finding.
- The owner wants no advice or warning about the azimuth step, no text under the plot, and no general note on accuracy in the details of a run.
