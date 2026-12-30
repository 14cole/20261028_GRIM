# GHOST distribution and native libraries

The repository includes runtime code, user resources, launchers, and the native GHOST libraries for each supported platform.
The Windows libraries are:

- ghost_backend/twod/assembly/native/ghost_table.dll
- ghost_backend/twod/assembly/native/ghost_far.dll
- ghost_backend/twod/assembly/native/ghost_near.dll
- ghost_backend/twod/assembly/native/ghost_rays.dll
- ghost_backend/twod/assembly/native/ghost_phase.dll
- ghost_backend/twod/assembly/native/ghost_fmm_passes.dll
- ghost_backend/twod/assembly/native/ghost_fmm_nearfield.dll
- ghost_backend/twod/assembly/native/ghost_fmm_inverse.dll
- ghost_backend/bor/native/bor_stream_kernel.windows-amd64.dll

Keep these files beside their Python wrappers. Windows x64 users need no
compiler. The shared root Setup_GRIM.bat installs the Python dependencies;
use Launch_GRIM.bat or the standalone Launch_GHOST_GUI.bat afterward.
The native libraries preserve the existing double-precision arithmetic and
use a portable x64 instruction baseline. Checksums and source identities are
recorded in [NATIVE_LIBRARIES.json](NATIVE_LIBRARIES.json) for Windows and
[NATIVE_LIBRARIES_LINUX.json](NATIVE_LIBRARIES_LINUX.json) for Linux.

Run python scripts/check_speed_paths.py from this folder to report available
native kernels and optimized BLAS. A missing or incompatible native library
uses the NumPy fallback and is reported as a slow path. The three `ghost_fmm`
libraries have no NumPy fallback. Without them, Compressed uses its hierarchical
matrix, and Automatic keeps Dense up to 10,000 unknowns.

## Linux x86-64

The distribution also includes these compiled libraries:

- ghost_backend/twod/assembly/native/libghost_table.so
- ghost_backend/twod/assembly/native/libghost_far.so
- ghost_backend/twod/assembly/native/libghost_near.so
- ghost_backend/twod/assembly/native/libghost_rays.so
- ghost_backend/twod/assembly/native/libghost_phase.so
- ghost_backend/twod/assembly/native/libghost_fmm_passes.so
- ghost_backend/twod/assembly/native/libghost_fmm_nearfield.so
- ghost_backend/twod/assembly/native/libghost_fmm_inverse.so
- ghost_backend/bor/native/bor_stream_kernel.linux-x86_64.so

They require glibc 2.35 or newer and libgomp.so.1 (the GNU OpenMP runtime,
usually supplied by the libgomp1 package). They were built with GCC 14.2.0
on Linux x86-64 and load-checked with every required export. They use the
x86-64/SSE2 instruction baseline. The three `ghost_fmm` libraries,
`ghost_rays` and `ghost_phase` come from Zig 0.13.0 instead. They need neither the GNU runtime nor more than glibc 2.28.

Python and the Python dependencies must still be installed. The loaders select
the matching platform library automatically. Keep the files beside their wrappers. Run the speed-path check above in the destination environment.

On minimal Ubuntu installations, the Qt desktop may require the system library
`libEGL.so.1`. Install the `libegl1` package if Qt reports it missing.

## Rebuilding the native libraries

For older Linux systems or another architecture, use the Python fallbacks
or compile matching libraries from the retained C sources:

    python ghost_backend/twod/assembly/native/build.py
    python ghost_backend/bor/native/build_kernel.py

The builders support Windows and Linux. They require a C99 compiler and check
all required exports before replacing a library. The BoR build enables OpenMP
when supported. Pass `--no-openmp` to build a serial sampler. Restart Python
workers after rebuilding a loaded library. `build.py --reproduce-fmm
--output-dir DIRECTORY` rebuilds the published FMM libraries of both systems
with Zig 0.13.0 on either of them and compares their checksums;
`--reproduce-rays` does the same for the ray and phase libraries.

## Packaged studies

The checkout and portable GHOST source ZIP include the [surface-wave references](studies/surface_waves/README.md)
and the [PEC cylinder step diffraction benchmark](studies/creeping_wave_step/README.md).
Run these from the GHOST folder using the Python environment with the application dependencies, including Matplotlib.
The release builder adds the scripts, instructions and geometry files to the source manifest.

## Optional Python packages

For package-based installation, the default build is portable and excludes
platform binaries. It differs from running this repository directly, which
uses the bundled platform libraries. A native wheel can be built on the target platform:

    python -m pip install "setuptools>=68" wheel
    python scripts/build_distribution.py --native --output ../native-distributions

This builds native libraries from staged C sources and produces a
platform-tagged wheel. The native wheel contains the eight compiled libraries for the target. Standard source packages remain portable.
The package builder retains the analytical cylinder/sphere references,
native sources and sample geometries.
