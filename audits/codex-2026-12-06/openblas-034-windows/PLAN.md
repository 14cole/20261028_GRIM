# Windows x64 dependency qualification

Pin the GHOST product at b541b71 (December 6, 2026). This study uses the CPython 3.11 x64 Windows versions from requirements.txt. The PE preflight compares the official PyPI SciPy 1.17.1 wheel with the Windows LP64 scipy-openblas32 0.3.34.0.0 wheel. The candidate runs from a disposable private copy of SciPy; hash and version verification are mandatory. The machine inventory, direct import address for SciPy’s complex GETRF, loaded DLL hash, actual BLAS dispatch, thread count and numerical fields will be retained.

The first hosted run requires a completed Linux qualification and a decision to proceed. The funded case uses the lossy magneto-dielectric pentagon from Claude’s December 6 backend investigation, 3 GHz, Dense, a 4 GiB solve grant, two CPUs and 180 monostatic angles. Stock and candidate each run through certified Automatic meshing in a fresh process. Both must publish, retain identical panel counts and pass the quality and convergence checks. Each polarization must agree to 1e-10 of the stock field peak. The full GHOST unit suite must pass with the candidate. Timings are descriptive only.

The optional long integration check uses the unchanged certified public solve on the original 5.65 m channel at 15 GHz, two threads, 13 GiB. Run it only with the qualified candidate. The expected result is two 23,319-unknown P1 channel fields with at most 1e-9 relative peak error over the 180 angles, and a normal memory refusal on the 34,966-unknown finer mesh. The reference geometry and base fields come from f9978fe, from Claude’s 3ca9d3d archived run. The recorded actual CPU and runtime-selected kernel distinguish native and forced dispatch. No full certified answer is expected on this allocation.

## Reproduction

Static check on any platform with Python and pefile 2024.8.26:

```
python windows_pe.py scipy-1.17.1-cp311-cp311-win_amd64.whl scipy_openblas32-0.3.34.0.0-py3-none-win_amd64.whl windows-pe.json
```

The research branch workflow gives the isolated Windows environment setup and funded commands. For the longer check in that candidate environment, set the same PYTHONPATH to the candidate and tools/GHOST and run `python channel.py results`. It has no stock or synthetic failure mode.
