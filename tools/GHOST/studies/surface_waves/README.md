# Traveling and creeping waves

Run two surface-wave examples from the repository root using the Python environment that runs GRIM. The straight guide shows how phase advances along a surface-guided path. The cylinder shows how the exterior field varies from the illuminated front into the geometric shadow.

```text
python tools/GHOST/studies/surface_waves/run_study.py
```

The command prints a new dated output directory. Use `--case traveling` or `--case creeping` to run a single example. Supply `--out PATH` to choose a new directory. The cylinder example includes the four GHOST comparison cases described below. The plots use NumPy, SciPy and Matplotlib from the application dependencies and run without a display.

## Traveling wave along a straight slab

Open `traveling-wave.png`. The first panel shows a guided electric field concentrated in a 9 mm thick dielectric core and decaying into the surrounding air. The second follows the phase along the center of the guide. At 10 GHz the fundamental TE mode has a guided wavelength of about 23.73 mm. The field keeps a constant amplitude as its phase changes by 360° per guided wavelength. The sign follows the exp(+iωt) convention.

This analytical example uses an infinite, lossless, nonmagnetic slab with relative permittivity 2.25. It serves as a reference for guided propagation. A finite conducting strip can also carry induced current and reflect it from its ends. Studying that current requires a different excitation and observable. The sampled straight-guide fields are in `slab-cross-section.csv` and `slab-propagation.csv`.

## Creeping diffraction around a cylinder

Open `cylinder-trace.png`. The source stays fixed as the observation point moves along the boundary of a circular cylinder of radius 1.25 inches at 10 GHz. The geometric shadow begins at 90°. The plot and `cylinder-trace.csv` show the **total exterior axial magnetic field** for TE illumination, including its phase. Start with the bare conductor, which excludes transmission through the interior. Waves arriving around opposite sides can interfere near the rear. For the solid dielectric, energy transmitted through the interior contributes to the same trace.

The local trace uses an analytical cylindrical-wave expansion. It provides a reference for a local field measurement. The GHOST comparison below measures a different observable, the total far-field backscatter. The GUI's **Boundary Densities** diagnostic displays the unknowns of a separate linear solve. Interpreting those unknowns as a physical field requires the appropriate field reconstruction.

## Run the cylinders in GHOST

Open a file from [geometries](geometries/) in the Geometry tab. Select **inches**, then use **2D monostatic → Find converged mesh automatically** at 4 and 10 GHz. The study uses incidence angles of 0°, 11°, 47°, 90°, 137° and 180°, with both polarizations. Rotation of an ideal circular cylinder leaves its monostatic scattering width unchanged.

| Geometry | What it checks |
|---|---|
| `pec_cylinder.geo` | Bare PEC at the 1.25-inch core radius. |
| `solid_dielectric_cylinder.geo` | Solid nonmagnetic dielectric, εᵣ = 2.5 − 0.01i, with the same radius. |
| `coated_pec_cylinder.geo` | A drawn 0.040-inch nonmagnetic dielectric layer, εᵣ = 4 − 1.5i, around the PEC core. |
| `outer_radius_pec_cylinder.geo` | Bare PEC at 1.29 inches. Compare this with the coated cylinder to hold the outer surface fixed. |

The script runs the normal certified GHOST solver and compares the scattering widths against analytical cylinder series. For the bundled fixtures the maximum absolute difference must be within 0.01 dB at every frequency, angle and polarization. See `cylinder_scores.csv` for the errors and `cylinder_fields.npz` for GHOST's complex amplitudes and axis labels. The amplitude array is ordered by case, frequency, polarization and look angle. This width check does not qualify a separate creeping-wave amplitude or certify arbitrary materials or shapes.

To try another material in the GUI, edit a copy of the geometry and retain the original as a control. The automated comparison uses the listed fixtures and matching analytical material parameters.
