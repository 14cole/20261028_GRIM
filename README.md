# GRIM, GHOST, and FREDDY

GRIM is the desktop application for plotting and analyzing scattering data.
Its **GHOST** tab runs the electromagnetic solver. Its **FREDDY** tab calculates
material-stack response and surface impedance. Keep `GRIM_Backend/` and `tools/`
together when copying the application.

## Windows x64

1. Install 64-bit x64 Python 3.11 or later and extract or clone the repository
   into a writable folder.
2. Run `Setup_GRIM.bat` once. It creates `.venv` and installs the Python
   dependencies listed in `requirements.txt`.
3. Open `Launch_GRIM.bat` to start the desktop. To launch a tool on its own,
   use `tools/GHOST/Launch_GHOST_GUI.bat` or `tools/FREDDY/Launch_FREDDY_GUI.bat`.

PowerPoint automation requires Microsoft PowerPoint on Windows.

## Linux x86-64

From the repository root, set up a Python 3.11 or later environment and
start the desktop:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python GRIM_Backend/run_gui.py
```

For subsequent launches, run only the last command. The desktop requires a
graphical session. The bundled GHOST shared libraries require glibc 2.35 or
later and the GNU OpenMP runtime (`libgomp.so.1`).

## Native solver libraries

GHOST includes compiled x64 libraries for 2-D assembly and the
body-of-revolution solver on both platforms. A C compiler is unnecessary
for the supplied binaries. Run `python tools/GHOST/scripts/check_speed_paths.py`
using the application's Python environment to check native kernel loading and
BLAS acceleration. The first Python package installation uses your configured
package source.

- [Windows library checksums](tools/GHOST/NATIVE_LIBRARIES.json)
- [Linux library checksums](tools/GHOST/NATIVE_LIBRARIES_LINUX.json)
- [GHOST platform requirements](tools/GHOST/DISTRIBUTION.md)

## User guides

- [GRIM plotting and data analysis](GRIM_Backend/docs/README.md)
- [PO solver](GRIM_Backend/docs/PO_SOLVER.md)
- [Full wave](GRIM_Backend/docs/FULL_WAVE.md)
- [Assembly workflow](GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md)
- [GHOST solver](tools/GHOST/README.md)
- [FREDDY materials](tools/FREDDY/README.md)
