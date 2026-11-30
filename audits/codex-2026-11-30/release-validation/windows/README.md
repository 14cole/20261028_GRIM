# GHOST Windows desktop release check

Use the x64 distribution from commit `cfd8b3fd6e89789a05a7672292d9acb982bc5739` and a physical Windows machine with 32 GB installed. Keep the three test files together. Run `Setup_GRIM.bat` in the distribution root if the shared environment has not been set up. Open `tools\GHOST\Launch_GHOST_GUI.bat`, check that the Geometry and Solver tabs open, then close the window.

From PowerShell in the distribution root, supply the path to the extracted test folder.

```powershell
.\.venv\Scripts\python.exe C:\path\to\windows\check_notch.py --repo . --output .\release-check
```

The script opens the distributed GHOST window, selects the eight-edge PEC notch, clicks Run Solver and reads the resulting `.grim` file. It uses metres, 2.5 GHz, 180 monostatic angles from 0° through 358°, both polarizations, Automatic meshing and the Standard target. Leave the Qt platform on its desktop default for this test.

Each invocation creates a new folder under `release-check`. A pass requires all four bundled libraries and their 25 declared exports to load, the native near path to be available, the mesh and algebraic quality gates to pass, and all 180 complex values in each channel to match the earlier Linux export within the tolerance. The comparison is the maximum absolute complex difference in the channel, divided by that channel's reference peak, with a limit of `1e-8`. This tests cross-platform reproducibility of this release.

Retain `result.json`, `console.log` and `notch.grim`. Record whether the batch launcher displayed its window, plus the CPU model and installed RAM. The JSON records system-visible memory, GUI process peak working set, the Qt platform, library hashes, field differences and timing from loading the geometry through export. A stalled GUI solve times out after 120 seconds.

The Linux reference comes from the public Automatic/Standard solver export of the reviewed P1 repair. Source fixture SHA-256 is `fc9cb4b813f82302f7d8d08c57e001bc2a7d3a3af9b0d53c52748686b7db151f` and the Linux field file SHA-256 is `3f8da62ce438a447fc8e634cf28c60a0a98aefd19b4142fa6bf71fe680d66ecf`.
