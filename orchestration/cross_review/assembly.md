# Assembly: what to look at

Read [the rules](README.md) first.

**Files:** `GRIM_Backend/assembly` with its folder `calculation`, and `GRIM_Backend/geometry`; in `tools/GHOST/ghost_backend`: `assembly/{fields,line_expansion,components}.py` and `geometry/{line_visibility,occlusion,triangle_tree}.py`
**Guide:** `GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md` and `WEDGE_TO_CONIC_CONVENTION.md`; the formulas are in `tools/GHOST/NUMERICAL_METHODS.md`, "2-D to 3-D line phase", and in `ASSEMBLY_WORKFLOW.md`, "How a mirror image counts"
**Tests:** `GRIM_Backend/tests/test_assembly_{features,grim,mesh}.py`
**Updates:** UPD-013, 014, 028, 042, 057, 060, 095 to 098, 100

The tab puts a vehicle together from files: the response of a body, points and lines on its skin with their own responses, and wings from 2-D sections.

## What has to be right

1. **The sum:** the vehicle is the body plus every part as waves, at every angle, frequency and polarization, with the phase that follows from each part's place.
2. **Frames:** where the nose is, the direction and roll of each point, the direction of each line, units, and the signs of VH and HV, for bodies with either direction of V.
3. **Shadows:** a part counts only where the radar sees it. A part that lies on the skin must not hide itself.
4. **The other side:** "Also on the other side" adds the exact mirror image, once.
5. **Lines:** the step from a 2-D solution to a line in space, corners, slanted looks, and the fade that is off unless it is set.
6. **Wings:** sections with sweep, taper, twist and dihedral, on either side, in the body's mesh or beside it.
7. **What the pages say:** averages, medians, "If removed", the ranking, and the numbers and angles of the Interference page. The message about an unsuitable file must be right, and a file that isn't used must be named.
8. **Vehicles saved by earlier versions** give the same result as before, and the command line gives what the window gives.

## How it has been checked so far

- Shadows against a ray tracer of my own. Wings against the exact series of cylinders. Corners against exact 2-D solutions.
- "Also on the other side" against the mirrored field, for 100 vehicles drawn by lot.
- Averages against the integral of a smooth pattern, for 1,200 vehicles drawn by lot.
- Vehicles saved by versions 5 to 9.

## Least covered, so good places to start

- **A complete vehicle against an independent solution.** So far only its parts were compared, each alone.
- Measured responses of points and lines, and meshes from real CAD programs.
- Steep looks, and points on the top, the bottom and the ends of the body with every roll.
- The command line and jobs on a cluster.
- What was added last: dropping files onto the tab, the solid body in the 3-D view, and the Interference page with one row for each part.

## Known, not a fault

- The vehicle is an approximation. Waves between the parts are not in it, and the guide says so.
- A flat wing seen exactly along its span has no single answer in this model.
- Wide corners whose faces are not square to each other can be many dB off. A warning says so from a certain width on.
