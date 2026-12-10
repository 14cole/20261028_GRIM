# Creeping-wave step study

Bodies (inches): a PEC cylinder and a coated cylinder (your thickness and material), each **clean** and
with a **step on the back** (in the shadow as seen from the radar at 0 deg). The step drops the radius by
`STEP_HEIGHT_IN` at 180 deg and blends back over 90 deg, so the lit half is identical to the clean body.

**Step signature** = coherent difference (stepped - clean) at the look angle. Energy can only reach the
step by travelling around the surface, so this isolates the surface-borne (creeping) wave. Each coating is
compared with its own clean cylinder and then with the PEC pair. Colour on every map is
`10*log10(|step - clean|^2 / |step - clean|^2 of PEC)`: negative = less surface wave than bare metal.

## Use
1. Edit `study_config.py`: radius, step, frequencies, `COATINGS` (thickness + constants, or a CSV with
   `frequency_hz,eps_real,eps_imag,mu_real,mu_imag`), and `MAPS`.
2. `python run_study.py` (PEC and your coatings), then `python run_study.py --map impedance` and/or
   `python run_study.py --map mu_plane`. Finished cases are skipped; `--force` redoes them.
   Set `GHOST_ROOT` if this folder is outside the GHOST repository.
3. `python plot_study.py`

## The two maps (one picture per frequency in `MAP_PLOT_FREQUENCIES_GHZ`)
- `map_impedance_<f>GHz.png` - the "everything" map. Axes are surface resistance and reactance (ohms).
  The background is an impedance surface on the cylinder; any coating of any eps, mu and thickness is one
  point, at `Zs = j*Z0*sqrt(mu/eps)*tan(k0*sqrt(eps*mu)*t)`, so its position moves with frequency.
  Each marker is filled with that coating's own drawn-layer solve; where marker and background colours
  agree, the map predicts the coating. `impedance_map_check.csv` gives the difference in dB.
- `map_mu_plane_<f>GHz.png` - axes are Re(mu) and magnetic loss for a drawn layer with fixed thickness and
  eps. Exact for coatings that share those fixed values (circles); others are diamonds whose own colour is
  right but whose background is not theirs.

## Other outputs (`OUTPUT_DIR`)
- `cases/<name>.npz`: `frequencies_ghz`, `clean_VV`, `step_VV`, `clean_HH`, `step_HH` (complex);
  `cases/<name>.json`: mesh size, conditioning estimate, warnings.
- `geo/`: every generated geometry, loadable in the GUI.
- `known_coatings_by_frequency.csv` (eps, mu, Zs and result per coating per frequency), `map_<name>.csv`,
  `ranking.png/.csv` (band average), `step_signature_vs_frequency.png`.

## Notes and limits
- VV (electric field in the plane of the cut) carries the creeping wave. HH is the control: its PEC step
  signature is about 40 dB below VV's, so large HH changes relative to PEC are changes to a very small number.
- Single-frequency values swing with interference; `MAP_SMOOTH_GHZ` averages over a band.
- Solver: one specified mesh, P2, 10 panels per wavelength, same settings for both bodies. The difference
  was unchanged to within 0.2% against P2/20 and P3/20 for PEC, a lossy and a low-loss coating at 4, 8, 12 GHz.
- `QUALITY_GATE`. GHOST refuses a solve whose conditioning estimate is above 1e6. Thin high-index
  layers sit at 1e6-8e6 on this body. `"report"` (default) keeps such results up to `CONDITION_LIMIT`
  (1e7), records the estimate and marks the map cell with a small triangle; `"strict"` uses GHOST's own
  limit and leaves those cells blank. Three such coatings were checked: P2/10, P2/20 and P3/10 agreed to
  3e-4 with residual about 5e-12. That is a spot check, not a proof for every marked cell.
- Example run: 4 complex-mu cells (mu = 3, 4, 6 with no magnetic loss, and 6 - 0.5j) exceeded 1e7 and
  are blank. Not investigated; lossless high-mu layers are not real absorbers.
- Impedance-map accuracy in the example (prediction minus drawn, VV, 4-12 GHz): 0.03 in lossy and
  magnetic coatings within about 2 dB; the low-loss paint +1 to +3.5 dB; the 0.06 in magnetic layer
  -4.8 to +9.8 dB. The map is a screening tool for thin layers; the drawn-coating value is the answer.
- The map's impedance surface sits at the outer radius of a `thickness_in` layer and uses the same step.
- Time on 4 cores: named coatings about 3 minutes; impedance map (48 points) about 15; mu map (25) about 15.

`example_output/` holds the plots and tables from the default configuration and the named geometry files.
The example coatings are invented placeholders, not measured materials.

## Simple two-script version (`sweep/`)
No command line and no config module; settings are at the top of each script.
- `sweep/sweep_materials.py` - takes the clean and stepped geometry files in `sweep/geometry/`
  (0.030 in coating; plus the bare-metal pair), steps eps and mu (real and imaginary, start/stop/step),
  and writes `clean/`, `step/` and `subtracted/` CSV files named by material, e.g.
  `er15.000_ei-1.000_mr2.000_mi-1.500.csv`, plus `sweep_log.csv`.
- `sweep/plot_heatmaps.py` - reads `subtracted/`, parses the file names and draws one heat map per
  frequency for any two parameters on the axes (the other two held at `FIXED`). `MATERIALS` optionally
  marks existing materials (GHOST material files or constants) with labels.
- Needs a GHOST that has the fixed-order specified-mesh solver (main at or after PR #42).
- `sweep/sweep_output/` is the result of the default settings (25 materials + PEC, 5 frequencies,
  about 15 minutes on 4 cores; 3 lossless high-mu materials refused by `CONDITION_LIMIT`).
- The coating thickness lives in the geometry files. For another thickness, generate new files with
  `build_geometry.write_geo` and point `CLEAN_GEO` / `STEP_GEO` at them.
