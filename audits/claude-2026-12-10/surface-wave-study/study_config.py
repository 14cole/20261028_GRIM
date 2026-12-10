"""Edit this file, then:  python run_study.py   and   python plot_study.py
All lengths are in INCHES. Angles are radar look directions in degrees: the teardrop's sharp tip points
toward 180 deg (nose-on = 180), its rounded back faces 0 deg."""

GHOST_ROOT = ""            # folder that contains ghost_backend (…/tools/GHOST). Empty = find it above this file.
OUTPUT_DIR = "out"

# ---- shapes -----------------------------------------------------------------------------------------------
CAP_RADIUS_IN = 1.25        # radius of the teardrop's rounded back, and of the comparison cylinder
TIP_HALF_ANGLE_DEG = 8.0    # flat-face length = CAP_RADIUS / tan(half angle)  (8 deg -> 8.9 in)
ARC_STEP_DEG = 2.0          # chord size used to draw the round parts
SHAPES = ["teardrop", "cylinder"]

# ---- sweep ------------------------------------------------------------------------------------------------
FREQUENCIES_GHZ = [round(2.0 + 0.25 * i, 4) for i in range(41)]     # 2 .. 12 GHz; an even step is needed for range profiles
ANGLES_DEG = [0.5 * i for i in range(361)]                          # 0 .. 180 (both shapes are mirror-symmetric)

# ---- solver -----------------------------------------------------------------------------------------------
MESH = "automatic"          # "automatic" = Find converged mesh automatically (certified)
                            # "specified" = one uncertified mesh using the two settings below
BASIS_ORDER = 2             # specified only: 1, 2 or 3
PANELS_PER_WAVELENGTH = 10  # specified only
THREADS = 4
RAM_BUDGET_GIB = 10

# ---- materials --------------------------------------------------------------------------------------------
# kind: "pec"      bare conductor (always keep one; BASELINE below names it)
#       "coating"  layer of thickness_in on the conductor. Two ways to model it:
#                    model="drawn"      (default) the layer is drawn and solved exactly
#                    model="impedance"  the layer is replaced by its equivalent surface impedance.
#                  GHOST currently refuses drawn LOSSY coatings on the long teardrop (conditioning check), so
#                  those use "impedance". On the cylinder the two models agree within 0.3 dB for lossy layers.
#                  Do not use "impedance" for low-loss layers: it misses the wave guided inside the layer.
#       "solid"    the whole body is the material (no conductor)
#       "ibc"      impedance surface on the conductor: ohms=(R, X) or file="…csv"
# material values: eps=(real, imag), mu=(real, imag) with imag <= 0 for loss,
#              or  file="my_material.csv"  with columns  frequency_hz,eps_real,eps_imag,mu_real,mu_imag
#              (IBC csv columns: frequency_hz,resistance_ohm,reactance_ohm). The table must cover every frequency.
BASELINE = "pec"
MATERIALS = {
    "pec":            dict(kind="pec"),
    "thin_lowloss":   dict(kind="coating", thickness_in=0.040, eps=(4.0, -0.02)),
    "lossy_diel":     dict(kind="coating", thickness_in=0.040, eps=(4.0, -1.5), model="impedance"),
    "magnetic_lossy": dict(kind="coating", thickness_in=0.040, eps=(10.0, -1.0), mu=(2.0, -2.0), model="impedance"),
    "ibc_100ohm":     dict(kind="ibc", ohms=(100.0, 0.0)),
    "solid_eps2p5":   dict(kind="solid", eps=(2.5, -0.01)),
    # "my_ram":       dict(kind="coating", thickness_in=0.060, file="materials/example_ram.csv", model="impedance"),
    # "my_radome":    dict(kind="solid", file="materials/example_ram.csv"),
    # "my_card":      dict(kind="ibc", file="materials/example_surface.csv"),
}

# ---- plots ------------------------------------------------------------------------------------------------
PLOT_FREQUENCY_GHZ = 10.0           # angle cuts are drawn at the nearest solved frequency
RANGE_PROFILE_ANGLES_DEG = [180.0, 165.0, 0.0]   # nose-on, travelling-wave region, tail-on
TRAVELLING_WAVE_SECTOR_DEG = (150.0, 178.0)      # teardrop: sector scored for the travelling-wave lobe
