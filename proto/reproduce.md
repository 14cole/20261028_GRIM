# Second blind review

Use the exact archive and the two environments specified in the review request. Keep the archive outside this orphan checkout. From the review folder, copy `repo/{ref,cases,proto}` here. Run with Python 3.11 on Linux. Install Shapely in venv for T1. Use these settings in addition to the requested ones.

```sh
unset PYTHONPATH FREDDY_ROOT_PATH
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 XDG_CONFIG_HOME="$PWD/home" XDG_CACHE_HOME="$PWD/home" MPLCONFIGDIR="$PWD/home/mpl"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p out home
refenv/bin/python ref/t1.py
refenv/bin/python ref/t1_check.py
refenv/bin/python proto/p1.py
venv/bin/python proto/t1.py
venv/bin/python proto/t1window.py
venv/bin/python proto/t1window.py mirror
venv/bin/python proto/t1ghost.py 0.23 strip foil fins
venv/bin/python proto/t1more.py
venv/bin/python proto/t1fine.py
venv/bin/python proto/t1map.py
venv/bin/python proto/t1fault.py
venv/bin/python proto/t2_winner.py
venv/bin/python proto/t3_replay.py
venv/bin/python proto/t5.py
venv/bin/python proto/t7.py
venv/bin/python proto/t8.py
venv/bin/python proto/t10.py
venv/bin/python proto/t810fault.py
venv/bin/python proto/t9.py race
venv/bin/python proto/t9.py
```

Use cases/t2_results.md and proto/t4.md for detailed T2 and T4 instructions. For the noncircular shapes the driver also schedules additional runs beyond the published table. Only completed pairs enter the map. The shape driver uses a file cache in out, keyed on shape, material, axis, mode and requested mesh density. Start with a fresh out for a fresh run. The standalone map and CSV are written to out. Local and layer in all T1 files denote FREDDY IBC and bulk plus PEC respectively. Monostatic scattering width is divided by one wavelength before converting to dB. The 2-D cut is invariant in z. E is Ez (GHOST TM, FREDDY TE), H is Hz (GHOST TE, FREDDY TM). Positive angles rotate the look vector from +x toward +y. Samples run 0 through 359 by one degree.

## Body construction and checks

All lengths in ref/t1.py and proto/t1ghost.py are measured in free-space wavelengths at 9.37 GHz. Each outer surface is unchanged between the two models. Type 2 takes the exported CSV. Types 3 and 4 bound an explicit medium with a PEC core. The strip is a rounded 3.4 by 0.46 rectangle. The foil is a closed trailing-edge 20% NACA four-digit profile 4.4 long with nose at x=0. The four-fin idealization is a 0.72-radius cylinder with 0.42-wide rounded fins to radius 1.51. All are idealized cuts. An inward offset rounds or terminates the core at features too narrow for a full layer, particularly the foil tip. Increased sampling refines both geometry and fields.

The empirical mesh screen requires less than 0.25 dB change in each width and 5% relative complex amplitude change under refinement. Distance from the 3 dB threshold must exceed the sum of the absolute width changes. Grey indicates insufficient resolution or proximity to the threshold. This does not bound continuum error. Use the analytic series where available. The reference matches tangential fields on both radii and checks truncation and air-on-PEC independence. A separate radial integration bypasses Bessel functions inside the shell. The P1 columns are alternative predictions for the same body. Curvature uses exact order zero at all orders. Symbol uses the planar impedance at tangential wavenumber n/r. Both adds the order-zero correction to that symbol, and midpoint replaces r with r−t/2 only in the tangential wavenumber. No fit. This is a cylinder-only exploratory calculation, with no passivity guarantee for arbitrary evanescent orders.

An exact CSV row removes interpolation as a source of the T1 body errors. A cylinder separates the error from edges. Order zero versus higher orders distinguishes radial curvature from missing tangential dependence. In a finite cross section the different contributions interfere. A single width measurement cannot uniquely divide the error into curvature, obliquity and edge powers. Large changes close to nulls can be small in absolute width. Consult both columns.

Run the extra refinements before mapping and export the data with the following commands.

```sh
venv/bin/python proto/t1null.py
venv/bin/python proto/t1map.py
venv/bin/python proto/t1publish.py
refenv/bin/python proto/p1test.py
venv/bin/python proto/t8rank.py
```

The last map command writes cases/t1_map.md and cases/t1_angles.csv.gz. The mesh numbers for the cylinder are target counts per free-space wavelength subject to rounding and a minimum of 36 panels per ring. On other shapes they control both uniform length limits and sampling of curves. The two meshes in the CSV are the finest two available independently for each row. The first mesh in proto/t1more.py for the high-index 0.23λ cylinder uses 92 outer and 72 inner panels. Fresh runs include the finer checks. Extra T1 angle samples are calculated results. Original expected values are in t1.json.
