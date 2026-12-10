"""Clean and stepped circular cylinders (PEC or coated) as GHOST .geo files. Inches.

The radar looks from 0 deg (+x). The step sits on the back of the cylinder at STEP_ANGLE (180 deg = directly
behind). Going counter-clockwise the radius drops from R to R - h at the step and then blends smoothly back
to R over RAMP_SPAN degrees, so the whole lit half is identical to the clean cylinder."""
import math, shutil
from pathlib import Path


def radius_at(phi_deg, radius, step_height, step_angle, ramp_span):
    """Radius of the stepped body at angle phi (deg). step_height = 0 gives the clean circle."""
    d = (phi_deg - step_angle) % 360.0
    if step_height == 0 or d >= ramp_span:
        return radius
    return radius - step_height * 0.5 * (1 + math.cos(math.pi * d / ramp_span))     # R-h at the step, R at the end of the ramp


def outline(radius, step_height=0.0, step_angle=180.0, ramp_span=90.0, arc_step=1.0, extra=0.0, riser_shift_deg=0.0):
    """Closed CLOCKWISE contour (GHOST's convention). `extra` is added to every radius (coating outer surface);
    riser_shift_deg moves the step face so a coating keeps its thickness on the face."""
    n = int(round(360.0 / arc_step)); a0 = step_angle + riser_shift_deg
    pts = []
    for i in range(n + 1):                      # counter-clockwise from just after the step, all the way round
        phi = a0 + 360.0 * i / n
        if i == n:
            r = radius + extra                  # top of the step face (high side)
        else:
            r = radius_at(phi - riser_shift_deg if i else step_angle, radius, step_height, step_angle, ramp_span) + extra
        pts.append((r * math.cos(math.radians(phi)), r * math.sin(math.radians(phi))))
    if step_height:
        pts.append(pts[0])                      # the step face: straight radial segment back to the low side
    else:
        pts[-1] = pts[0]
    return pts[::-1]


def _segment(name, kind, flag, pts):
    rows = "\n".join(f"{x1:.9g} {y1:.9g} {x2:.9g} {y2:.9g}" for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]))
    return f"Segment: {name} {kind}\nproperties: {kind} -20 0 {flag} 0\n{rows}\n\n"


def write_geo(path, *, radius, step_height, step_angle, ramp_span, arc_step, coating=None, config_dir="."):
    """coating = None (PEC) or dict(thickness_in=…, eps=(re, im), mu=(re, im)) or dict(thickness_in=…, file="x.csv")."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    inner = outline(radius, step_height, step_angle, ramp_span, arc_step)
    if coating is None:
        path.write_text("Title: PEC cylinder\n\n" + _segment("body", 2, 0, inner) + "IBCS_Resistances:\n\nDielectrics:\n\n")
        return path
    t = float(coating["thickness_in"])
    if t <= 0:
        raise ValueError("thickness_in must be positive")
    shift = math.degrees(t / (radius - step_height)) if step_height else 0.0     # keep thickness t on the step face
    outer = outline(radius, step_height, step_angle, ramp_span, arc_step, extra=t, riser_shift_deg=shift)
    if "ohms" in coating:        # impedance surface standing in for the coating, on the coating's outer contour
        r, x = float(coating["ohms"][0]), float(coating["ohms"][1])
        body = _segment("body", 2, 0, outer).replace("properties: 2 -20 0 0 0", "properties: 2 -20 10 0 0")
        path.write_text(f"Title: impedance cylinder\n\n{body}IBCS_Resistances:\n10 constant {r:.9g} {x:.9g} 0 0\n\nDielectrics:\n\n")
        return path
    if "file" in coating:
        src = (Path(config_dir) / coating["file"]).resolve()
        if not src.is_file():
            raise FileNotFoundError(f"Material file not found: {src}")
        shutil.copy(src, path.parent / src.name); flag, row = 50, f"50 {src.name}\n"
    else:
        e = coating.get("eps", (1.0, 0.0)); m = coating.get("mu", (1.0, 0.0))
        flag, row = 1, f"1 {float(e[0]):.9g} {float(e[1]):.9g} {float(m[0]):.9g} {float(m[1]):.9g}\n"
    path.write_text("Title: coated cylinder\n\n" + _segment("coating_outer", 3, flag, outer) + _segment("conductor", 4, flag, inner)
                    + "IBCS_Resistances:\n\nDielectrics:\n" + row + "\n")
    return path


def material_at(coating, f_ghz, config_dir="."):
    """(eps, mu) of a coating at one frequency: constants, or linear interpolation in its CSV."""
    import csv
    if "file" not in coating:
        e, m = coating.get("eps", (1.0, 0.0)), coating.get("mu", (1.0, 0.0))
        return complex(float(e[0]), float(e[1])), complex(float(m[0]), float(m[1]))
    rows = sorted((float(r["frequency_hz"]), complex(float(r["eps_real"]), float(r["eps_imag"])),
                   complex(float(r["mu_real"]), float(r["mu_imag"]))) for r in csv.DictReader(open(Path(config_dir) / coating["file"])))
    hz = f_ghz * 1e9; fs = [r[0] for r in rows]
    if not fs[0] <= hz <= fs[-1]:
        raise ValueError(f"{coating['file']} does not cover {f_ghz} GHz")
    j = min(max(1, next(i for i, v in enumerate(fs) if v >= hz)), len(fs) - 1) if len(fs) > 1 else 0
    if len(fs) == 1:
        return rows[0][1], rows[0][2]
    w = (hz - fs[j - 1]) / (fs[j] - fs[j - 1])
    return rows[j - 1][1] + w * (rows[j][1] - rows[j - 1][1]), rows[j - 1][2] + w * (rows[j][2] - rows[j - 1][2])


def surface_impedance(coating, f_ghz, config_dir="."):
    """Equivalent surface impedance (ohms, exp(+jwt)) of a conductor-backed layer at normal incidence:
    Zs = j * Z0 * sqrt(mu/eps) * tan(k0 * sqrt(eps*mu) * t)."""
    import cmath
    eps, mu = material_at(coating, f_ghz, config_dir)
    n = cmath.sqrt(eps * mu); n = -n if n.imag > 0 else n
    k0t = 2 * math.pi * f_ghz * 1e9 / 299792458.0 * float(coating["thickness_in"]) * 0.0254
    return 1j * 376.730313668 * (mu / n) * cmath.tan(k0t * n)
