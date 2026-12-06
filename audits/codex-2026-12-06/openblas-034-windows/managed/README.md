# Managed Windows provider qualification plan

These files prepare a second candidate after the private-wheel build failed on Linux. Windows execution is gated on the Linux managed package meeting the full numerical qualification. The managed Linux build passed the 11-stage comparison on an AMD EPYC 7763. The corresponding Windows jobs were then launched in Actions run 47703282065.

The product launcher currently builds a Python venv in `.venv` and installs PyPI wheels. The managed route uses Pixi and conda-forge builds of Python, SciPy, NumPy and LP64 OpenBLAS, plus the locked PyPI GUI packages. The application-level package version pins match. The binary builds, environment activation and library lookup differ. Treat adoption as a separate installer, upgrade and distribution decision. The lock file’s Windows solver and Qt import/suite, launch, shipped numerical DLLs, channel and optional working-set measurements all require runtime validation.

The Python 3.11 lock was created by the packaging investigation. Static analysis of the Windows lock found:

| Object | Import or export |
|---|---|
| SciPy 1.17.1 `_flapack.cp311-win_amd64.pyd` | imports `liblapack.dll!zgetrf_` |
| `liblapack.dll` | forwards `zgetrf_` to `openblas.dll.zgetrf_` |
| `openblas.dll` | exports that implementation and the `openblas_get_*` runtime queries |

`managed-win-pe.json` contains package and DLL hashes. The binaries have no prefix-rewrite entries in their conda package metadata. Qualification checks the imported function address inside the live SciPy extension, both forwarding layers, and hashes of all three loaded binaries. It reads the actual dispatch and thread count from that verified provider.

To reproduce the static check, install PyYAML and pefile and make zstd available, then run `python conda_pe.py pixi.lock EMPTY_OUTPUT_DIRECTORY` using an existing output directory and Internet access.

After the Linux gate opens, a Windows x64 research runner can use `qualify-windows.ps1 -Product PATH -Case funded -StockPython PATH_TO_PINNED_PRODUCT_PYTHON`. This checks the standard GUI imports and 180-angle funded Dense comparison on the dielectric body. Use `-Case suite` to run the full GHOST suite. Run a separate job with `qualify-windows.ps1 -Product PATH -Case channel` for the existing candidate-only 15 GHz integration case. The ordinary Windows workflow on the preceding evidence branch is the old wheel comparison; it does not qualify this package. A funded small solve and a satisfactory suite cannot substitute for the retained 23,319-unknown reference results.
