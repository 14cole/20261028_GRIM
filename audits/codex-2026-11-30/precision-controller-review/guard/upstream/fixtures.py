"""Fixtures of the discretization study. Loops are counter-clockwise vertex lists in metres."""
import numpy as np

C0 = 299792458.0


def _area(v):
    v = np.asarray(v, float); w = np.roll(v, -1, axis=0)
    return 0.5 * float(np.sum(v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0]))


def _edge_distance(p, a, b):
    e = b - a; t = np.clip(((p - a) @ e) / (e @ e), 0, 1)
    return float(np.linalg.norm(p - (a + t * e)))


def min_gap(outer, core):
    """Smallest distance between the two loops (vertex-to-edge is enough for polygons)."""
    best = np.inf
    for A, B in ((outer, core), (core, outer)):
        for p in A:
            for a, b in zip(B, np.roll(B, -1, axis=0)):
                best = min(best, _edge_distance(p, a, b))
    return best


CORE = np.array([(-0.085, -0.015), (0.045, -0.022), (0.105, 0.000), (0.040, 0.020), (-0.080, 0.024)])
OUTER = np.array([(-0.095, -0.024), (0.050, -0.030), (0.118, -0.006), (0.112, 0.010), (0.046, 0.032), (-0.092, 0.031)])


def _gap_outer():
    d, e = CORE[3], CORE[4]                       # the core's upper edge
    t = (e - d) / np.linalg.norm(e - d); n = np.array([t[1], -t[0]])
    if n[1] < 0: n = -n                            # outward (upward) normal
    p5 = d - 0.006 * t + 0.0005 * n               # 0.5 mm above the core edge, slightly longer than it
    p6 = e + 0.012 * t + 0.0005 * n
    return np.array([OUTER[0], OUTER[1], OUTER[2], OUTER[3], p5, p6])


def circle(radius, sides, center=(0.0, 0.0), phase=0.0):
    t = phase + 2 * np.pi * np.arange(sides) / sides
    return np.column_stack((center[0] + radius * np.cos(t), center[1] + radius * np.sin(t)))


def rectangle(w, h, center=(0.0, 0.0)):
    x, y = center
    return np.array([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)])


CAVITY_A, CAVITY_B = 0.060, 0.040


def cavity_frequency_ghz(m, n, eps):
    """Frequency at which the coating wavenumber equals the (m, n) eigen-wavenumber of the core rectangle."""
    k = np.pi * np.hypot(m / CAVITY_A, n / CAVITY_B)
    return float(C0 * k / (2 * np.pi * np.sqrt(np.real(eps))) / 1e9)


EXTRA = {}   # further (outer, core, eps, mu) entries registered by a script, e.g. Codex's controls


def get(name, sides=1440):
    """(outer, core, eps, mu). core is None for a bare conductor (outer is then the conductor)."""
    if name in EXTRA:              return EXTRA[name]
    if name == "wedge":            return OUTER, CORE, 3.2 - 0.15j, 1.0
    if name == "wedge_magnetic":   return OUTER, CORE, 2.4 - 0.10j, 1.5 - 0.2j
    if name == "gap":              return _gap_outer(), CORE, 3.2 - 0.15j, 1.0
    if name == "shell":            return OUTER, CORE, 1.0, 1.0
    if name == "bare_core":        return CORE, None, 1.0, 1.0
    if name == "cylinder":         return circle(0.050, sides, (0.012, -0.007)), circle(0.040, max(8, sides * 4 // 5), (0.012, -0.007), 0.1), 2.8 - 0.06j, 1.0
    if name == "cavity":           return rectangle(0.084, 0.060, (0.003, -0.002)), rectangle(CAVITY_A, CAVITY_B), 4.0, 1.0
    if name == "cavity_lossy":     return rectangle(0.084, 0.060, (0.003, -0.002)), rectangle(CAVITY_A, CAVITY_B), 4.0 - 0.2j, 1.0
    raise KeyError(name)


def geo_text(name, density=20, sides=1440, pieces=None):
    """GHOST geometry text. density = points per wavelength (GHOST's negative N convention).

    pieces: optional {"outer": f, "core": f}; f is a list of break fractions in (0,1), or a function of the edge
    length returning one.  Each submitted edge then becomes collinear primitives with one panel each (graded meshes).
    """
    outer, core, eps, mu = get(name, sides)
    def loop_lines(v, breaks):
        v = v[::-1]                                # GHOST's examples draw closed contours clockwise
        out = []
        for a, b in zip(v, np.roll(v, -1, axis=0)):
            fractions = breaks(float(np.linalg.norm(b - a))) if callable(breaks) else breaks
            s = np.r_[0.0, [] if fractions is None else np.sort(1 - np.asarray(fractions)), 1.0]
            for s0, s1 in zip(s[:-1], s[1:]):
                p, q = a + s0 * (b - a), a + s1 * (b - a)
                out.append(" ".join(f"{x:.17g}" for x in (*p, *q)))
        return out
    n_outer = 1 if pieces and pieces.get("outer") is not None else -int(density)
    n_core = 1 if pieces and pieces.get("core") is not None else -int(density)
    lines = [f"Title: {name}"]
    if core is None:
        lines += ["Segment: conductor 2", f"properties: 2 {n_outer} 0 0 0"] + loop_lines(outer, pieces and pieces.get("outer"))
        tail = ["IBCS_Resistances:", "", "Dielectrics:"]
    else:
        lines += ["Segment: coating 3", f"properties: 3 {n_outer} 0 1 0"] + loop_lines(outer, pieces and pieces.get("outer"))
        lines += ["Segment: core 4", f"properties: 4 {n_core} 0 1 0"] + loop_lines(core, pieces and pieces.get("core"))
        e, m = complex(eps), complex(mu)
        tail = ["IBCS_Resistances:", "", "Dielectrics:", f"1 {e.real:.17g} {e.imag:.17g} {m.real:.17g} {m.imag:.17g}"]
    return "\n".join(lines + tail) + "\n"


if __name__ == "__main__":
    for name in ("wedge", "gap", "cavity", "cylinder"):
        o, c, eps, mu = get(name)
        print(name, "outer area %.5f" % _area(o), "core area %.5f" % _area(c), "min gap %.2f mm" % (1e3 * min_gap(o, c)),
              "extent %.3f x %.3f m" % tuple(np.ptp(o, axis=0)))
    import math
    c = CORE
    for i in range(len(c)):
        u, w = c[i - 1] - c[i], c[(i + 1) % len(c)] - c[i]
        print("core corner %d: %.1f deg" % (i, math.degrees(math.acos(u @ w / np.linalg.norm(u) / np.linalg.norm(w)))))
    print("cavity TM10..", [round(cavity_frequency_ghz(m, n, 4.0), 4) for m, n in ((1, 1), (2, 1), (1, 2), (1, 0), (0, 1))])


def graded_breaks(h, layers, ratio=0.5):
    """Function for geo_text(pieces=...): uniform pieces of length <= h, the two end pieces of each edge split
    geometrically toward the corner `layers` times with the given ratio."""
    def breaks(length):
        n = max(1, int(np.ceil(length / h)))
        inner = np.arange(1, n) / n
        end = (1.0 / n) * ratio ** np.arange(1, layers + 1)
        return np.unique(np.r_[inner, end, 1 - end])
    return breaks

