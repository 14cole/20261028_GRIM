# PEC cylinder step diffraction

This fixed benchmark compares the total monostatic scattered fields from two uncoated, perfectly conducting cylinders. The first contour is circular. The second adds a step on the shadowed side. Both contours use the same coordinate origin, units, illumination, and polarization convention.

## Run the study

From the GHOST folder in the checkout or the extracted source ZIP, use the application's Python environment:

```text
python studies/creeping_wave_step/run_study.py
```

The script writes `fields.csv` and `pec-difference.png` under a new dated folder in `results/`. Use `--out PATH` to choose a new directory. The command refuses to overwrite existing output. Both files in [geometry](geometry/) also open in the GUI. Select inches.

## What is measured

The script uses the public specified-mesh monostatic survey, quadratic basis functions (P2), double-precision Dense and the ordinary density and numerical quality checks. It runs a 0° look at 4, 6, 8, 10 and 12 GHz with both polarizations. GHOST applies its standard condition gate (default limit 1e6). A refusal ends the run before the plot is produced. The solver leaves mesh convergence uncertified.

For each polarization the script subtracts the clean **complex amplitude** from the stepped amplitude. The CSV contains real and imaginary parts of each original field and the difference. It also includes the actual panel counts, each solve's maximum condition estimate across its channels, and the relative complex-field error of the clean contour against the analytical PEC circle of radius 1.25 inches. The plot shows the real and imaginary differences on separate polarization panels.

The difference measures the entire change in scattering caused by the step. Diffraction, interference and redistribution of the boundary current can all contribute. To see how a field propagates into shadow, the [surface-wave study](../surface_waves/README.md) supplies a separate analytical field trace on a circular boundary.

The two requested densities are 10 and 20 panels per wavelength. Check the panel-count columns before interpreting their agreement. These geometries contain many short chords. For example, at 4 and 6 GHz both settings produce 180 panels on the clean body and 185 on the stepped body. Agreement at those frequencies is a repeat on the same mesh. The clean-circle analytical check provides a separate reference; the stepped case has no analytical reference here.
