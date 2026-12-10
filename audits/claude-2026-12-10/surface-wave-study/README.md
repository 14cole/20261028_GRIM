# Surface-wave material study (travelling and creeping waves)

Compares materials against a PEC baseline on two 2-D shapes, in inches:
- **teardrop**: sharp tip toward 180 deg, two flat faces (8.9 in), rounded back of radius 1.25 in.
  Travelling waves run along the faces; creeping waves wrap around the back.
- **cylinder**: radius 1.25 in. The classic creeping-wave case.

## Use
1. Edit `study_config.py`: sizes, frequencies, angles and the `MATERIALS` table. Put your material
   files anywhere and point to them with `file="…csv"`.
   - dielectric CSV: `frequency_hz,eps_real,eps_imag,mu_real,mu_imag` (loss = negative imaginary part)
   - impedance CSV: `frequency_hz,resistance_ohm,reactance_ohm`
   - the table must cover every frequency in the sweep
2. `python run_study.py` (skips finished cases; `--force` redoes; `--only teardrop:pec,…` selects).
   Set `GHOST_ROOT` in the config if the script is not inside the GHOST repository.
3. `python plot_study.py`

## What you get (in `OUTPUT_DIR`)
- `<shape>__<material>.npz`: `frequencies_ghz`, `angles_deg`, `VV`, `HH` (complex, [freq, angle]),
  `VV_db`, `HH_db`. VV has the electric field in the plane of the cut and is the polarization that
  carries surface waves on a conductor; HH is the control.
- `geo/`: the generated geometry files (loadable in the GHOST GUI).
- `summary.csv`: which cases solved, panels, order, certified, time.
- `plots/`: angle cuts, change from baseline, range profiles, frequency-angle maps, `metrics.csv`.

## Material kinds
| kind | meaning |
|---|---|
| `pec` | bare conductor (baseline) |
| `coating` | layer on the conductor; `model="drawn"` (exact) or `model="impedance"` (equivalent surface impedance) |
| `solid` | whole body is the material |
| `ibc` | impedance surface, `ohms=(R, X)` or a CSV |

## Known limits (measured on GHOST main 2bba25b)
- GHOST refuses drawn **lossy** coatings on the teardrop ("Quality gate failed: condition_est_max…").
  The refusal is justified: with the check relaxed P1 and P3 disagreed by more than the peak.
  The runner prints a hint; use `model="impedance"` for those.
- `model="impedance"` agreed with the drawn coating within 0.3 dB on the cylinder for four lossy and
  low-loss layers at 4, 7, 10 GHz. On the teardrop it could only be compared for the low-loss layer,
  where it differed by up to 7.5 dB, so do not use it for low-loss layers. For lossy layers on the
  teardrop it is the only option and is not independently verified there.
- Range profiles need evenly spaced frequencies.

`example_output/` holds the plots and metrics from the default configuration (12 cases, about 6.5 minutes on 4 cores).
