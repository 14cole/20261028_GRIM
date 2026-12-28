# PO Solver example

A rocket, 60 in long and 6 in across, whose mesh has three blocks. Each gets a material of its own.

| Block | Material | File |
| --- | --- | --- |
| `nose` | magnetic coating, 100 mil | `magnetic_100mil.csv` |
| `body` | bare metal | |
| `fins` | dielectric coating, 100 mil | `dielectric_100mil.csv` |

The two files are what FREDDY exports for its own demo materials on metal, from 1 to 18 GHz.

## In the window

1. Open the PO Solver tab and drop `rocket.exo` on it. The units are inches.
2. Under **Material**, choose **Material file…** beside `nose` and beside `fins`, and take the two files.
3. Enter frequency 10, azimuth 0 to 360 in steps of 1, and elevation 0.
4. Press **Solve**. It takes about half a minute.

## Without the window

From the folder that holds `GRIM_Backend`:

```powershell
python GRIM_Backend/po/example/solve_headless.py
```

It gives the same result and writes it to `output`. To use your own files, change the lines under
**EDIT THESE**.

The [guide](../../docs/PO_SOLVER.md) has the rest, also how to export blocks from Coreform Cubit.
