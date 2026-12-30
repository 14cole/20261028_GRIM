# How to repeat the tests

This directory belongs under `bench/third/bands`. The target is GRIM commit `0d8c82042370d2dd04815b8040811fb09d57171b`. No files in GRIM are used for storage. Use the isolated virtual environment described in the handoff, with the two checkouts next to each other. From the directory holding both checkouts run

```sh
export HOME="$PWD/home" PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PATH="$PWD/venv/bin:$PATH" PYTHONPATH="$PWD/grim/tools/GHOST:$PWD/grim"
cd bench/third/bands
python quick.py
python quick.py --live 4
```

The first command recomputes the independent Mie fields, scores the archived measurements and inserts a known gain error into one copied field. The second runs the public solver on the original case 4 through a fresh geometry parse. Substitute one or more case numbers to rerun those cases. Neither command updates the archive. The raw cases and outputs in `screen.jsonl` are numbered from 1. The record includes both channels, the panel counts, conditioning estimate, warnings and observations of magnetic rows and phase weights. Values returned by the two instrumented functions are passed on unchanged.

To regenerate the derived tables from this directory run

```sh
python radial.py > radial.log
python mirror.py > mirror.log
python audit.py --save
python facet.py > facets.csv
python waves.py > waves.csv
python project.py > project.csv
```

The longer VSH tables test the quality of an alternative solution on the actual supplied polygons. Keep unsuccessful convergence checks. `draw.py` emits literal geometry text from parameters in the job record. `priority.py`, `controls.py`, `weak.py` and `finish.py` are the schedules used to prioritize cases. Only completed records are evidence. Some schedules list extra probes for longer runs. The original broadside and oblique solve was interrupted during preparation to prioritize axial checks. All numerical work used one thread per process on a shared host. No performance comparison is inferred.

## Fields, metrics and references

The complex return F is in meters and RCS is 4π|F|². Both polarizations coincide on the axis for these bodies. A table row is one measured channel and aspect. Signed level error is 20 log10(|F| / |F_ref|). Magnitude and complex differences in percent use the reference field magnitude as denominator. Smooth spheres are isotropic in monostatic backscatter. They are at the angular peak at each frequency, even for a frequency near cancellation. For a faceted fit, the only available reference angle is axial. No unmeasured angular peak is inferred for a faceted object.

**Smooth spheres.** `radial.py` uses spherical Riccati functions with outgoing h of the second kind. Continuity of the radial pair is propagated across each shell using the metal boundary value or derivative as initial data. The reference is independent of any GHOST discretization. The prior `../../round/reference.py` supplies direct single-shell formulas for independent limit checks. Those checks also include a bare conductor, shells of air and a uniform split shell. The largest relative disagreement in `radial.log` was 1.16 × 10⁻¹⁴ or less. Halving the size parameter twice reduced the relative discrepancy against the leading PEC Rayleigh term from 0.00023137 through 0.00005786 to 0.00001447. Every graded result compares multipole cutoffs 20 and 32 independently in `audit.py`.

**Metal still covered by air.** `mirror.py` places displaced dipole rings inside a convex PEC and fits the two tangential E components. It uses an independent axial integral for backscatter. The smooth TM and TE controls in `mirror.log` are within 0.00040 dB of Mie over all three resolutions. On the inscribed metal meridian, the last changes at the exact roots with eight bare nodes are 0.00198 and 0.00254 dB. `facet.py` repeats that test on the actual sampled shapes at the actual frequencies. It accepts the finest fit only when the final level change is below 0.1 dB and the area-weighted boundary residual is below 3%. The small changes in drawing caused by changing the number of chords are physically present in this fit.

**Dielectric facets.** `waves.py` expands axial fields in magnetic and electric vector spherical waves. It fits both tangential fields on the two dielectric boundaries and the tangential E field on the metal. This has a higher burden near corners than the smooth-shell calculation. `project.py` also projects the residual onto angular vector harmonics. Both use the equal-index material pair, so they apply only at exact tie. Multipole cutoffs below twice the number of facets can report a false plateau. Oscillations or a residual above the preregistered threshold disqualify an apparent agreement. A comparison to a smooth target alone cannot attribute a discrepancy to the equations for a supplied polygon.
