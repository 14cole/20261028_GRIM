"""Teardrop (wedge + circular cap) and circular-cylinder .geo writers for the surface-wave study. Inches."""
import math, shutil
from pathlib import Path


def _arc(radius, start_deg, stop_deg, step_deg):
    """Points on a circle about the origin from start to stop, going clockwise (decreasing angle)."""
    n = max(2, int(math.ceil((start_deg - stop_deg) / step_deg)))
    return [(radius * math.cos(math.radians(start_deg + (stop_deg - start_deg) * i / n)),
             radius * math.sin(math.radians(start_deg + (stop_deg - start_deg) * i / n))) for i in range(n + 1)]


def outline(shape, radius, half_angle_deg, step_deg):
    """Closed clockwise contour. Teardrop: tip at (-radius/sin(a), 0), cap centred on the origin."""
    if shape == "cylinder":
        pts = _arc(radius, 180.0, -180.0, step_deg)
        pts[-1] = pts[0]
        return pts
    if shape != "teardrop":
        raise ValueError("shape must be 'teardrop' or 'cylinder'")
    a = half_angle_deg
    tip = (-radius / math.sin(math.radians(a)), 0.0)
    return [tip] + _arc(radius, 90.0 + a, -(90.0 + a), step_deg) + [tip]


def _segment(name, kind, n, ibc, pos, pts):
    rows = "\n".join(f"{x1:.9g} {y1:.9g} {x2:.9g} {y2:.9g}" for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]))
    return f"Segment: {name} {kind}\nproperties: {kind} {n} {ibc} {pos} 0\n{rows}\n\n"


def _pair(value, default):
    value = default if value is None else value
    return float(value[0]), float(value[1])


def _read_material_csv(path):
    import csv
    rows = sorted((float(r["frequency_hz"]), complex(float(r["eps_real"]), float(r["eps_imag"])),
                   complex(float(r["mu_real"]), float(r["mu_imag"]))) for r in csv.DictReader(open(path)))
    return rows


def coating_impedance(material, frequencies_ghz, config_dir="."):
    """Equivalent surface impedance of a conductor-backed layer, ohms, exp(+jwt):
        Zs = j * Z0 * sqrt(mu/eps) * tan(k0 * sqrt(eps*mu) * t)
    This is the normal-incidence (shorted transmission line) value. It ignores waves travelling sideways
    inside the layer, so it is best for thin, lossy, high-index layers."""
    import cmath
    t_m = float(material["thickness_in"]) * 0.0254
    table = _read_material_csv(Path(config_dir) / material["file"]) if "file" in material else None
    out = []
    for f in frequencies_ghz:
        hz = float(f) * 1e9
        if table:
            fs = [r[0] for r in table]
            if not fs[0] <= hz <= fs[-1]:
                raise ValueError(f"{material['file']} does not cover {f} GHz")
            j = max(1, next(i for i, v in enumerate(fs) if v >= hz)) if len(fs) > 1 else 0
            if len(fs) == 1:
                eps, mu = table[0][1], table[0][2]
            else:
                w = (hz - fs[j - 1]) / (fs[j] - fs[j - 1])
                eps = table[j - 1][1] + w * (table[j][1] - table[j - 1][1]); mu = table[j - 1][2] + w * (table[j][2] - table[j - 1][2])
        else:
            eps, mu = complex(*_pair(material.get("eps"), (1, 0))), complex(*_pair(material.get("mu"), (1, 0)))
        n = cmath.sqrt(eps * mu)
        n = -n if n.imag > 0 else n                                   # decaying branch
        z = 1j * 376.730313668 * (mu / n) * cmath.tan(2 * math.pi * hz / 299792458.0 * n * t_m)
        out.append((hz, max(z.real, 0.0), z.imag))
    return out


def write_geo(path, shape, material, *, radius, half_angle_deg, step_deg, config_dir=".", frequencies_ghz=()):
    """Write one .geo (and copy any material CSV beside it). Returns the path."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    kind = material["kind"]
    if kind == "coating" and material.get("model", "drawn") == "impedance":
        fs = sorted(set(float(f) for f in frequencies_ghz))
        lo, hi = fs[0] * (1 - 1e-6), fs[-1] * (1 + 1e-6)              # pad the ends so every solved frequency is inside the table
        rows = coating_impedance(material, [lo] + fs + [hi], config_dir)
        table = path.with_name(path.stem + "_impedance.csv")
        table.write_text("frequency_hz,resistance_ohm,reactance_ohm\n" + "".join(f"{h:.6f},{r:.9g},{x:.9g}\n" for h, r, x in rows))
        segs = _segment("body", 2, -20, 40, 0, outline(shape, radius + float(material["thickness_in"]), half_angle_deg, step_deg))
        path.write_text(f"Title: {shape} coating as impedance\n\n{segs}IBCS_Resistances:\n40 {table.name}\n\nDielectrics:\n\n")
        return path
    ibc_rows, diel_rows, segs = "", "", ""
    if "file" in material:
        src = (Path(config_dir) / material["file"]).resolve()
        if not src.is_file():
            raise FileNotFoundError(f"Material file not found: {src}")
        shutil.copy(src, path.parent / src.name)
    inner = outline(shape, radius, half_angle_deg, step_deg)
    if kind == "pec":
        segs = _segment("body", 2, -20, 0, 0, inner)
    elif kind == "ibc":
        ibc_rows = (f"40 {Path(material['file']).name}\n" if "file" in material
                    else "10 constant {:.9g} {:.9g} 0 0\n".format(*_pair(material.get("ohms"), (0, 0))))
        segs = _segment("body", 2, -20, 40 if "file" in material else 10, 0, inner)
    elif kind in ("coating", "solid"):
        if "file" in material:
            flag = 50; diel_rows = f"50 {Path(material['file']).name}\n"
        else:
            flag = 1; e, m = _pair(material.get("eps"), (1, 0)), _pair(material.get("mu"), (1, 0))
            diel_rows = f"1 {e[0]:.9g} {e[1]:.9g} {m[0]:.9g} {m[1]:.9g}\n"
        if kind == "solid":
            segs = _segment("body", 3, -20, 0, flag, inner)
        else:
            t = float(material["thickness_in"])
            if t <= 0:
                raise ValueError("thickness_in must be positive")
            outer = outline(shape, radius + t, half_angle_deg, step_deg)   # uniform normal offset
            segs = _segment("coating_outer", 3, -20, 0, flag, outer) + _segment("conductor", 4, -20, 0, flag, inner)
    else:
        raise ValueError(f"Unknown material kind {kind!r}")
    path.write_text(f"Title: {shape} {kind}\n\n{segs}IBCS_Resistances:\n{ibc_rows}\nDielectrics:\n{diel_rows}\n")
    return path
