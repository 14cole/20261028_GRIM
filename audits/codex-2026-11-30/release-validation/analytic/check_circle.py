"""Compare the exported fields of a translated PEC cylinder to a cylindrical-wave series."""
from pathlib import Path
import argparse
import json
import sys
import time
import numpy as np
import psutil
from scipy import special

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("checkout", type=Path)
p.add_argument("sides", type=int, choices=(96, 192))
p.add_argument("out", type=Path)
args = p.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
sys.path.insert(0, str(args.checkout.resolve() / "tools" / "GHOST"))
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.runs.setup import DEFAULT_QUALITY, two_d_request
from ghost_backend.runs.quality import accuracy_target_policy
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.io.solver_export import export_solver_result

frequency = 5.0
k = 2*np.pi*frequency*1e9/299792458.0
radius = 0.0325
center = np.array([0.011, -0.007])
angles = np.arange(0.0, 360.0, 2.0)
directions = np.column_stack([np.cos(np.deg2rad(angles)), np.sin(np.deg2rad(angles))])

def series(order):
    n = np.arange(-order, order+1)
    x = k * radius
    coeff = {
        "VV": -special.jvp(n, x) / special.h2vp(n, x),
        "HH": -special.jv(n, x) / special.hankel2(n, x),
    }
    translation = np.exp(2j*k*(directions @ center))
    return {label: -4j*sum((-1.0)**n*a)*translation for label, a in coeff.items()}

t = -2*np.pi*np.arange(args.sides)/args.sides
points = center + radius*np.column_stack([np.cos(t), np.sin(t)])
lines = ["Title: translated PEC circle", "Segment: circle", "properties: 2 1 0 0 0"]
lines.extend(" ".join(format(v, ".17g") for v in [*a, *b])
             for a, b in zip(points, np.roll(points, -1, axis=0)))
geo = args.out/"circle.geo"
geo.write_text("\n".join(lines + ["IBCS_Resistances:", "", "Dielectrics:", ""]))
exact, longer = series(25), series(40)
started = time.perf_counter()
snapshot, base = load_geometry_snapshot(str(geo.resolve()), {})
request = two_d_request([frequency], angles, "meters", True, "standard", "monostatic", None)
result = solve_monostatic_rcs_2d_certified(snapshot, [frequency], angles.tolist(), geometry_units="meters",
    material_base_dir=base, mesh_convergence_policy=accuracy_target_policy("standard"),
    solver_method=request["solver_method"], execution_options=request["execution_options"],
    quality_thresholds=DEFAULT_QUALITY)
out = args.out/"circle.grim"
export_solver_result(result, str(out), source_path=geo.name)
elapsed = time.perf_counter()-started
meta = result["metadata"]
if sys.platform.startswith("linux"):
    import resource
    peak_mib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
elif sys.platform == "win32":
    peak_mib = psutil.Process().memory_info().peak_wset / 2**20
else:
    peak_mib = None
row = {"sides": args.sides, "radius_m": radius, "center_m": center.tolist(), "frequency_GHz": frequency,
       "seconds": elapsed, "backend": meta["backend_selection"]["selected"],
       "panels": meta["panel_count_max"], "order": meta["polynomial_degree"],
       "conditions": meta["condition_est_max"], "mesh_certified": meta["mesh_convergence_certified"],
       "quality_pass": meta["quality_gate"]["passed"], "peak_process_MiB": peak_mib,
       "reference_max_relative_field_truncation_25_vs_40": {}, "channels": {}}
fields = {"azimuths_deg": angles}
with np.load(out, allow_pickle=False) as z:
    assert np.array_equal(angles, z["azimuths"])
    for idx, label in enumerate(z["polarizations"].tolist()):
        field = z["rcs_complex"][:, 0, 0, idx]
        ref = exact[label]
        row["reference_max_relative_field_truncation_25_vs_40"][label] = float(np.max(np.abs(ref-longer[label]))/np.max(np.abs(ref)))
        err = float(np.max(np.abs(field-ref))/np.max(np.abs(ref)))
        width = np.abs(field)**2/(4*k)
        analytic_width = np.abs(ref)**2/(4*k)
        row["channels"][label] = {"max_complex_error_relative_peak": err,
                                  "max_phase_diff_deg": float(np.max(np.abs(np.angle(field/ref, deg=True)))),
                                  "mean_analytic_width_m": float(np.mean(analytic_width)),
                                  "max_relative_width_error": float(np.max(np.abs(width/analytic_width-1))),
                                  "max_abs_width_difference_dB": float(np.max(np.abs(10*np.log10(width/analytic_width))))}
        fields["exact_"+label] = ref
        fields["GHOST_"+label] = field
np.savez_compressed(args.out/"fields.npz", **fields)
(args.out/"result.json").write_text(json.dumps(row, indent=2)+"\n")
print(json.dumps(row, indent=2))
assert row["mesh_certified"] and row["quality_pass"]
assert max(row["reference_max_relative_field_truncation_25_vs_40"].values()) < 1e-12
if args.sides == 192:
    assert max(c["max_complex_error_relative_peak"] for c in row["channels"].values()) <= 0.002
