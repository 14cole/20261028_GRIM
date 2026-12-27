# Assembly example

A rocket, 60 in long and 6 in across, with a ring of 12 fasteners, the seam around a door and a
straight seam underneath. All sizes are in inches.

| File | What it is | Where it comes from |
| --- | --- | --- |
| `rocket.stl` | the surface mesh of the body | |
| `rocket.grim` | the body, 2 and 3 GHz | PO Solver tab |
| `fastener.grim` | one fastener, 1 in across and 0.25 in high: with it less without it | GHOST, 3-D |
| `fastener.csv` | the 12 points where it sits | |
| `seam.grim` | a gap 0.25 in wide and 0.5 in deep: with it less without it | GHOST, 2-D |
| `seam.csv` | the points of two lines, `door` and `bottom seam` | |

## In the window

1. Open the Assembly tab and drop the six files on it, all at once.
2. Press **OK** in the window for the fastener and in the one for the seam.
3. The seams are bare metal, so select the seam, open its **Response model** and check
   **Correct slanted looks**.
4. Press **Build vehicle**.

## Without the window

From the folder that holds `GRIM_Backend`:

```powershell
python GRIM_Backend/assembly/example/build_headless.py
```

It takes the same files, gives the same result, and writes it to `output`. To use your own files,
change the lines under **EDIT THESE**.

The script also saves the vehicle as `output/rocket_vehicle.assembly.json`. **File → Open** in the tab
opens that. So does a run without the window, for this or any vehicle saved in the tab:

```powershell
python -m GRIM_Backend.assembly.headless run GRIM_Backend/assembly/example/output/rocket_vehicle.assembly.json
```

## Your own CSV files

- Points need the columns `x,y,z`. A `name` is optional. A part that is not round takes a column
  `angle`, the way it is turned at each point.
- Lines need `line,x,y,z`, one row per point in the order of the line. A line that ends at its first
  point is closed, as the door here.

The [guide](../../docs/ASSEMBLY_WORKFLOW.md) has the rest.
