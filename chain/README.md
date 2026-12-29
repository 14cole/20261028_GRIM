# Item 15. A translated PEC cylinder through GHOST, Plotting, ISAR and Assembly

Reviewed GRIM commit `fa05ec33a64eaa92e19c48f14e9de294d378a9a5`. The primary on-grid checks passed. With the cylinder at (+24, −13) mm, both polarizations image at (+24.24, −13.64) mm, exactly the brightest pixel of independent coherent backprojection. The saved fields preserve the positive two-way phase, the sense of azimuth and the HH/VV distinction. A supplemental off-grid check found a 0.454 dB interpolation loss at a midpoint, within the owner's 3 dB goal but above the preregistered 0.2 dB check.

## Measured chain

The 48-sided inputs target radii 2.5 and 1 mm. Each certified Automatic sweep used cubic published fields on a full turn in 3 degree steps (120 looks without the duplicate endpoint), nine frequencies from 8 to 12 GHz and two channels. This gives 4,320 complex solver samples. The table gives maxima across the cases at each stage. The image column for complex error covers all pixels. Its level and phase tests use the brightest predicted pixel. For angular samples the phase and level tests cover reference levels down to 40 dB below each channel's peak. Exact symmetry nulls have a separate gate.

| Stage and independent target | Absolute dB | Absolute phase, degrees | Absolute complex error, % peak |
|---|---:|---:|---:|
| GHOST and native .grim reload against PEC cylinder | 0.000267 | 0.001831 | 0.003271 |
| Plotted dBke and phase converted back to B | 0.000267 | 0.001831 | 0.003271 |
| ISAR, larger cylinder against direct sum | 0.000256 | 0.001535 | 0.003103 |
| Saved difference against analytic change of radius | 0.000270 | 0.001449 | 0.003721 |
| Assembly line and saved radar channels against analytic integral | 0.000656 | 0.002967 | 0.006731 |

The raw fields from each native archive were bit-for-bit equal to the original solver samples. Reconstructing the fields from actual Matplotlib line data, including the dBke and phase conversions, differed from the solver by less than 2e−13% of peak. Doubling the number of sides at 10 GHz reduced the worst complex error from 0.003117% to 0.000389%. Retyping the 2.5 mm case in inches at 10 GHz changed results by less than 7e−13% of peak. The larger target's HH and VV image peak phases were +87.3271 and −4.5934 degrees. The direct sums predicted +87.3256 and −4.5928 degrees.

Assembly used the real difference of the two files and an 80 mm straight line, first vertical and then turned 30 degrees toward +Y. The selected looks remained perpendicular to the line. Both the in-memory coherent fields and the reloaded radar-frame file were checked at the 11 cut angles from 15 to 165 degrees every 15 degrees. Radar VV on the vertical line uses local TM, which is labeled HH in the 2D file. Radar HH uses local TE. Vertical-line VH was below 3e−17 of the stronger co-polar peak. Rotating the line produced a measurable VH test. The radar export required a rectangular azimuth/elevation grid. The check selects the prescribed look pairs from that grid. The other grid combinations are outside this experiment.

## Interpolation finding

A displaced source can lose level between stored angles even when the native response and all frame conversions are correct. In `tools/GHOST/ghost_backend/assembly/line_expansion.py` lines 177–188 the real and imaginary parts travel on a straight line between complex samples. At an 88.5 degree cut halfway between 87 and 90 degrees, on the rotated line at 12 GHz, the effects were as follows. Complex amplitudes are in meters.

| Channel | Assembly | Exact | Error dB | Reference relative dB | Complex error, % peak |
|---|---|---|---:|---:|---:|
| VH | 0.000070393 − 0.000033114i | 0.000074096 − 0.000035054i | −0.45428 | −31.662 | 0.13319 |
| VV | 0.012970 + 0.008127i | 0.013683 + 0.008533i | −0.45339 | −0.00036 | 5.09003 |

High confidence for the stated grid. For a circle translated in the cut plane the azimuth dependence is entirely a common phase. Averaging the two exact unit phasors analytically predicts −0.45362 dB from the interpolation alone. All three channels at both 88.5 and 91.5 degrees exceeded the additional 0.2 dB check on the 3 degree grid. Near the VH symmetry null the behavior depends on distance from the nearest sample. At 89.985 and 90.015 degrees, VH reached −71.66 dB relative to the original sampled VH peak and stayed within 0.00924 dB. This is a controlled geometric null and gives no general weak-level guarantee.

Repeating the two GHOST solves at 1.5 degree spacing reduced the previous 88.5 degree VH error to 0.000656 dB because the look now lies on a node. The largest error over the same supplemental queries fell to 0.0401 dB. This doubles the stored look count. For translated responses, include the critical cut angles or center the phase before interpolation and restore the known displacement afterward. The latter is a proposal requiring further testing with distributed targets. No default change is justified by this experiment.

## Independent reference

With positive time convention let n index azimuthal harmonics. An incident cylindrical plane wave has coefficient i^n. The PEC surface cancels the incident axial electric value in TM or the axial magnetic normal derivative in TE. Far-field evaluation adds i^n again. With GHOST's +i H0(2)/4 convention this yields

```
B_TM = 4i sum_n (−1)^n J_n(ka) / H_n(2)(ka)
B_TE = 4i sum_n (−1)^n J'_n(ka) / H'_n(2)(ka)
B_translated = B exp[2ik (X cos phi + Y sin phi)]
sigma_2D = |B|² / (4k)
```

The sum through |n| = 4 differed from order 16 by at most 7.90e−8 in absolute B. Orders 8 and 12 agreed with 16 to machine precision. As the radius shrank, the TM logarithmic limit 4i / [1 − (2i/pi)(log(ka/2) + EulerGamma)] and TE limit 3 pi (ka)² were recovered to relative errors below 7e−9 and 8e−10 respectively.

For the coherent image, sum B/(2 sqrt(k)) multiplied by the conjugate of each trial position's translation phase, with uniform angular and Hann frequency weights divided by their total. No GRIM gridding or quadrature routines enter that sum. At the exact center it agrees within 2e−16 absolute with the weighted field of an undisplaced cylinder. For the broadside line the integral multiplies the local electric pair (−delta B_TM, +delta B_TE) by length, center phase and 1/(4 pi). Project onto radar theta and phi using the line tangent and tangent crossed with the look direction. The trace is invariant to within 1.1e−17 after removing center phase. This tests the normalization and geometry of the line model. Diffraction from actual finite cylinder ends is excluded.

## Replay and limits

With the prescribed checkout and environment, run in the directory containing bench, grim and venv.

```sh
export HOME="$PWD/home" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export PYTHONPATH="$PWD/grim/tools/GHOST:$PWD/grim" PATH="$PWD/venv/bin:$PATH"
cd bench/chain
python verify.py
python near_null.py
python controls.py
python refine.py
```

The native files and numeric arrays are included. Use `python solve.py` before the above commands to regenerate the inputs. The primary checks use `solve_monostatic_rcs_2d_certified`, `export_solver_result`, `RcsGrid.load`, `plot_datasets`, `form_isar`, `make_delta_grim`, `sum_features`, and `export_radar_grim`. The .npz solver arrays store the samples before export. The image arrays store the complex result and independent image with axes. Metrics are in metrics.csv. The diagnostic scripts detected swapped channels, reversed azimuth and inverted phase. A temporary native file with a 3 degree phase shift produced a 3.002 degree plotting error, caught at the original limit.

Not checked are interactive Qt rendering, ISAR composite or sector modes, 3D body or occlusion modeling, the vehicle recipe editor, and oblique incidence along the line. The ISAR and Assembly consumers read saved scattering fields independently. No image was treated as a line response.
