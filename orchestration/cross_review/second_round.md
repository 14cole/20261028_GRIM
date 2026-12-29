# Second skeptical review of `main`

The [first round](README.md) looked at everything up to UPD-104 and found 41 real faults. Since then 85 updates went into `main` (UPD-105 to 189, about 33,000 added lines). Apart from their authors and the orchestrator nobody has looked at them. FREDDY, PPT and the Python tab have never had an independent reviewer.

- **before:** `a13eacbc738c2edec9fff1e14eca0356d1bff8a3` (`main` after UPD-104, 2026-12-26)
- **after:** `c01fce4956cd1e054f7c2d7628c564fad48a9765` (`main` on 2026-12-29)

The rules of the first round hold: assume that something is wrong, calculate for yourself, compare with something that doesn't come from GRIM, try to refute each finding before you report it, and change nothing in GRIM. Read the orchestrator's reviews only afterward.

## Areas

| Area | What to look at |
| --- | --- |
| Plotting, ISAR | Levels and places in ISAR and Composite images (UPD-179), Mask Cut (180, 182), statistics, files merged and swapped (106, 107, 112), phase and polarization views with Hold (128 to 152), and chains of operations |
| PO Solver, numbers | The ray tracer in C (156), bounces, shadows, coatings, meshes of irregular triangles (187), "Solve the round body with GHOST" (114), angles and units |
| Assembly, numbers | 3-D parts from one subtracted file (116, 123, 124, 155), lines from a CSV and a 2-D file (118), slanted looks (169), mirror (144), moved phase centers (125), frames (129), Results over all frequencies (171) |
| Assembly and PO Solver, files and windows | Saving, opening, folders and copies (186), moved and missing files (170, 175, 176), files dropped again (148), the list of runs (161 to 163), zoom (184): nothing may be lost or belong to something else |
| GHOST | The FMM's accuracy check (173), Stop (174), large models (108), the pages (164 to 166, 177), and what the first round named as least covered |
| FREDDY | All of its calculations, for the first time, and the changed pages (178, 181, 189) |
| From tab to tab, PPT, Python | One body through all tabs: conventions, units, angles, phase and names from FREDDY to GHOST and the PO Solver, to Assembly, to Plotting, to PPT; recorded Python scripts; import and export |

## Known, not a fault

- What the first round's briefs list under "Known, not a fault", what the guides name as a limit, and what the board lists under "What the owner decided".
- The PO solver misses the edge of a small rounding in a fine mesh ([page](../reviews/PO_thin_edges/README.md)): being corrected.
- Small points that are on the orchestrator's list already: CEM Tools join a moved file with an unmoved one without a word; in GHOST the y label of the Geometry page is cut off in windows narrower than about 1,200 pixels, and title and legend overlap at 1024 × 650; in Assembly a full disk shows "[Errno 28]", GRIM's own folder keeps the point files of every edit, and a folder made during a build can't be named until it is over; in Plotting the same percentile band stands twice in the legend with Hold, and the Time Gate preview starts white; in the PO Solver an error on Neutral Dark has a contrast of 3.8, and bounces are slow on wings whose twist is written as long strips.
