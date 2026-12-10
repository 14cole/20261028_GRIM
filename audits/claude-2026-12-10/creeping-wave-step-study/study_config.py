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
QUALITY_GATE = "report"     # "strict": GHOST refuses a solve whose condition estimate exceeds 1e6 (its normal behaviour)
                            # "report": solve anyway, record the estimate, and mark such cells on the maps.
                            #           High-index coatings (large eps*mu) sit just above 1e6 on this cylinder; three of
                            #           them were checked against finer meshes and agreed to 0.03%.
CONDITION_LIMIT = 1.0e7     # "report" only: above this the study itself refuses the case (results there were wrong
                            # when tested on a different body)
THREADS = 4
RAM_BUDGET_GIB = 10

# ---- your coatings ----------------------------------------------------------------------------------------
# thickness_in is yours to choose per coating. Material: eps=(real, imag), mu=(real, imag) with imag <= 0 for
# loss, or file="…csv" with columns frequency_hz,eps_real,eps_imag,mu_real,mu_imag covering the whole sweep.
# The bare PEC pair is always run and is the baseline.
COATINGS = {
    "paint_lowloss":   dict(thickness_in=0.030, eps=(3.5, -0.05)),
    "carbon_loaded":   dict(thickness_in=0.030, eps=(10.0, -5.0)),
    "magram_constant": dict(thickness_in=0.030, eps=(20.0, -1.5), mu=(2.0, -1.5)),
    "magram_csv":      dict(thickness_in=0.030, file="materials/example_magram.csv"),
    "magram_csv_0p060": dict(thickness_in=0.060, file="materials/example_magram.csv"),
}

# ---- maps (python run_study.py --map NAME) -----------------------------------------------------------------
# kind "material":  one drawn coating per grid point. x and y are any two of eps_real, eps_imag, mu_real, mu_imag;
#                   the other two come from `fixed`.
# kind "impedance": one impedance surface per grid point (resistance, reactance in ohms) on the outer contour of
#                   a coating of thickness_in. Every coating, thickness and frequency lands on this map at its
#                   equivalent surface impedance, so one map serves them all (approximation; see the check table).
MAPS = {
    "mu_plane": dict(kind="material", thickness_in=0.030,
                     x=("mu_real", [1.0, 2.0, 3.0, 4.0, 6.0]), y=("mu_imag", [0.0, -0.5, -1.0, -2.0, -4.0]),
                     fixed=dict(eps_real=15.0, eps_imag=-1.0)),
    "impedance": dict(kind="impedance", thickness_in=0.030,
                      x=("resistance_ohm", [0.0, 25.0, 50.0, 100.0, 200.0, 400.0]),
                      y=("reactance_ohm", [-200.0, -100.0, 0.0, 25.0, 50.0, 100.0, 200.0, 400.0])),
}

# ---- per-frequency map plots (plot_study.py) ---------------------------------------------------------------
MAP_PLOT_FREQUENCIES_GHZ = [4.0, 6.0, 8.0, 10.0, 12.0]   # one plot per map per frequency (nearest solved frequency)
MAP_SMOOTH_GHZ = 0.0        # 0 = that single frequency. e.g. 1.0 averages power over +-1 GHz to calm interference swings
MAP_COLOR = "relative_to_pec"   # "relative_to_pec": step signature vs the PEC step signature at that frequency (dB)
                                # "absolute": step signature vs the bare PEC cylinder's own backscatter (dB)
