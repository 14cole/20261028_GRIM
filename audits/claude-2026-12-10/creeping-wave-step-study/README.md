# Creeping-wave step study

Bodies (inches): a PEC cylinder and a coated cylinder (your thickness and material), each **clean** and
with a **step on the back** (in the shadow as seen from the radar at 0 deg). The step drops the radius by
`STEP_HEIGHT_IN` at 180 deg and blends back over 90 deg, so the lit half is identical to the clean body.

**Step signature** = coherent difference (stepped - clean) at the look angle. Energy can only reach the
step by travelling around the surface, so this isolates the surface-borne (creeping) wave. Each coating is
compared with its own clean cylinder and then with the PEC pair.

## Use
1. Edit `study_config.py`: radius, step, frequencies, `COATINGS` (thickness + constants or a CSV with
   `frequency_hz,eps_real,eps_imag,mu_real,mu_imag`), and the `MAP` grid.
2. `python run_study.py` (your coatings) and `python run_study.py --map` (the loss grid). Finished cases are
   skipped; `--force` redoes them. Set `GHOST_ROOT` if the folder is outside the GHOST repository.
3. `python plot_study.py`

## Outputs (`OUTPUT_DIR`)
- `cases/<name>.npz`: `frequencies_ghz`, `clean_VV`, `step_VV`, `clean_HH`, `step_HH` (complex).
- `geo/`: every generated geometry, loadable in the GUI.
- `plots/material_map_<f>GHz.png`: one map per frequency. Axes are electric loss and magnetic loss,
  colour is the step signature, markers are your coatings at their loss values for that frequency,
  filled with their own solved value. Circle = same thickness and real parts as the map; diamond = different.
- `plots/known_coatings_by_frequency.csv`, `ranking.png/.csv`, `step_signature_vs_frequency.png`,
  `material_map.png/.csv` (band average).

## Notes
- VV (electric field in the plane of the cut) carries the creeping wave. HH is the control: its PEC step
  signature is about 40 dB below VV's, so large HH changes relative to PEC are changes to a very small number.
- Single-frequency values swing with interference; `MAP_SMOOTH_GHZ` averages over a band.
- The map holds thickness and the real parts fixed. Run more maps for other thicknesses or real parts.
- Solver: one specified mesh, P2, 10 panels per wavelength, same settings for both bodies. The difference
  was unchanged to within 0.2% against P2/20 and P3/20 for PEC, a lossy and a low-loss coating at 4, 8, 12 GHz.
- Default run on 4 cores: 6 named cases about 2.5 minutes; the 36-point map about 20 minutes.

`example_output/` holds the plots from the default configuration and the named geometry files.
