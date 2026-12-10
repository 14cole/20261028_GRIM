"""Creeping-wave study: PEC cylinder and coated cylinder, each clean and with a step on the back.
Edit, then:   python run_study.py   |   python run_study.py --map   |   python plot_study.py
Lengths in INCHES. The radar looks from LOOK_ANGLE_DEG; the step is on the far side, in the shadow."""

GHOST_ROOT = ""             # folder containing ghost_backend (…/tools/GHOST). Empty = find it above this file.
OUTPUT_DIR = "out"

# ---- geometry ---------------------------------------------------------------------------------------------
RADIUS_IN = 1.25            # conductor radius
STEP_HEIGHT_IN = 0.10       # radial height of the step in the conductor (the coating follows it)
STEP_ANGLE_DEG = 180.0      # 180 = directly behind the cylinder as seen from the radar at 0 deg
RAMP_SPAN_DEG = 90.0        # after the step the radius blends back to RADIUS_IN over this angle (stays in the shadow)
ARC_STEP_DEG = 2.0          # chord size used to draw the circles

# ---- sweep ------------------------------------------------------------------------------------------------
FREQUENCIES_GHZ = [4.0 + 0.5 * i for i in range(17)]     # 4 .. 12 GHz, even spacing
LOOK_ANGLE_DEG = 0.0

# ---- solver (one specified mesh; the same settings are used for the clean and stepped body) ----------------
BASIS_ORDER = 2
PANELS_PER_WAVELENGTH = 10
THREADS = 4
RAM_BUDGET_GIB = 10

# ---- your coatings ----------------------------------------------------------------------------------------
# thickness_in is yours to choose per coating. Material: eps=(real, imag), mu=(real, imag) with imag <= 0 for
# loss, or file="…csv" with columns frequency_hz,eps_real,eps_imag,mu_real,mu_imag covering the whole sweep.
# The bare PEC pair is always run and is the baseline.
COATINGS = {
    "lowloss_0p040":  dict(thickness_in=0.040, eps=(4.0, -0.02)),
    "electric_0p040": dict(thickness_in=0.040, eps=(4.0, -2.0)),
    "magnetic_0p040": dict(thickness_in=0.040, eps=(4.0, -0.5), mu=(1.5, -2.0)),
    "magnetic_0p080": dict(thickness_in=0.080, eps=(4.0, -0.5), mu=(1.5, -2.0)),
    "example_csv":    dict(thickness_in=0.060, file="materials/example_ram.csv"),
}

# ---- material map (python run_study.py --map) --------------------------------------------------------------
# One coated pair is solved for every (eps_imag, mu_imag) combination at fixed real parts and thickness.
MAP = dict(
    thickness_in=0.040,
    eps_real=4.0,
    mu_real=1.5,
    eps_imag=[0.0, -0.5, -1.0, -2.0, -4.0, -8.0],
    mu_imag=[0.0, -0.25, -0.5, -1.0, -2.0, -4.0],
)

# ---- per-frequency maps (plot_study.py) --------------------------------------------------------------------
MAP_PLOT_FREQUENCIES_GHZ = [4.0, 6.0, 8.0, 10.0, 12.0]   # one map per frequency (nearest solved frequency is used)
MAP_SMOOTH_GHZ = 0.0        # 0 = that single frequency. e.g. 1.0 averages power over +-1 GHz to calm interference swings
MAP_COLOR = "relative_to_pec"   # "relative_to_pec": step signature vs the PEC step signature at that frequency (dB)
                                # "absolute": step signature vs the bare PEC cylinder's own backscatter (dB)
