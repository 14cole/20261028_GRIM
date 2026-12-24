"""Does a groove lose its strength when it is seen nearly edge-on to the skin?

    groove_near_edge_on.py CHECKOUT

Exact: a metal cylinder with and without a groove around it, solved by GHOST's body-of-revolution solver;
the difference is what the groove returns. Model: the same groove as a line feature, from 2-D solutions of
a plate with and without it, once as supplied and once with the fade of 10 degrees. About 40 seconds.
"""
from concurrent.futures import ProcessPoolExecutor
import os
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / "tools/GHOST")]

import numpy as np

from ghost_backend.assembly.line_expansion import expand_perimeter, seam_coefficients_from_2d
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.runs.inputs import load_geometry_snapshot

GHZ, WAVE = 10.0, 0.0299792458
RADIUS, HALF, PLATE = 1.5 * WAVE, 3.0 * WAVE, 4.0 * WAVE
ASPECTS = np.array([2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0])


def snapshot(points):
    """A metal outline. 2-D bodies are drawn clockwise."""
    text = "title: b\nsegment: body 2\nproperties: 2 -20 0 0 0\n" + "".join(
        f"{a[0]:.12g} {a[1]:.12g} {b[0]:.12g} {b[1]:.12g}\n" for a, b in zip(points, points[1:]))
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "body.geo")
        Path(path).write_text(text)
        found = load_geometry_snapshot(path, {})
    return found[0] if isinstance(found, tuple) else found


def level(field):
    return 20.0 * np.log10(np.abs(field) * np.sqrt(4.0 * np.pi) + 1e-12)


def compare(width, depth, place):
    """``place``: the groove's distance behind the front edge."""
    z = HALF - place
    ends = [z + width / 2, z - width / 2]
    front, back = [(0.0, HALF), (RADIUS, HALF), (RADIUS, ends[0])], [(RADIUS, ends[1]), (RADIUS, -HALF), (0.0, -HALF)]
    floor = [(RADIUS - depth, ends[0]), (RADIUS - depth, ends[1])]
    exact = []
    for middle in (floor, []):
        solved = solve_monostatic_rcs_bor(snapshot(front + middle + back), [GHZ], list(ASPECTS), geometry_units="meters",
                                          workers=1)
        exact.append(np.array([[complex(row["rcs_amp_real"], row["rcs_amp_imag"])
                                for row in solved["co_solved_samples"][name]] for name in ("VV", "HH")]))
    exact = exact[0] - exact[1]

    thick = 1.0 * WAVE
    top = [(-PLATE, 0.0), (-width / 2, 0.0)], [(width / 2, 0.0), (PLATE, 0.0)]
    floor = [(-width / 2, -depth), (width / 2, -depth)]
    around = [(PLATE, -thick), (-PLATE, -thick), (-PLATE, 0.0)]
    cuts = np.unique(np.r_[ASPECTS, np.arange(0.0, 181.0, 5.0), 180.0 - ASPECTS])
    line = seam_coefficients_from_2d(snapshot(top[0] + floor + top[1] + around), snapshot(top[0] + top[1] + around),
                                     GHZ, cuts)
    angle = np.linspace(0.0, 2.0 * np.pi, 721)
    radial = np.stack([np.cos(angle), np.sin(angle), 0.0 * angle], axis=1)
    ring = RADIUS * radial + [0.0, 0.0, z]
    looks = np.stack([np.sin(np.radians(ASPECTS)), 0.0 * ASPECTS, np.cos(np.radians(ASPECTS))], axis=1)
    models = []
    for fade in (0.0, 10.0):
        field = expand_perimeter(np.stack([ring[:-1], ring[1:]], 1), line, None, looks, frequency_ghz=GHZ,
                                 grazing_taper_deg=fade, segment_normals=np.stack([radial[:-1], radial[1:]], 1))
        models.append(np.array([field["F_vv"], field["F_hh"]]))
    return exact, models


if __name__ == "__main__":
    cases = [("0.2 x 0.2 wavelengths, 3 behind the edge", (0.2 * WAVE, 0.2 * WAVE, 3.0 * WAVE)),
             ("0.1 x 0.1 wavelengths, 2 behind the edge", (0.1 * WAVE, 0.1 * WAVE, 2.0 * WAVE)),
             ("0.3 x 0.15 wavelengths, 4 behind the edge", (0.3 * WAVE, 0.15 * WAVE, 4.0 * WAVE))]
    with ProcessPoolExecutor(3) as pool:
        results = list(pool.map(compare, *zip(*(case for _name, case in cases))))
    missing = {0.0: [], 10.0: []}
    for (name, _), (exact, models) in zip(cases, results):
        print(name)
        print("  degrees above the skin      " + "".join(f"{a:7.0f}" for a in ASPECTS))
        for channel, pol in enumerate(("VV", "HH")):
            print(f"  {pol} exact, dBsm             " + "".join(f"{x:7.1f}" for x in level(exact[channel])))
            for fade, model in zip((0.0, 10.0), models):
                off = level(model[channel]) - level(exact[channel])
                print(f"  {pol} model, fade {fade:2.0f}: minus exact" + "".join(f"{x:7.1f}" for x in off)[2:])
                if channel == 0:
                    missing[fade] += list(off[(ASPECTS >= 3) & (ASPECTS <= 5)])
    none, faded = (float(np.mean(missing[fade])) for fade in (0.0, 10.0))
    print(f"VV, 3 to 5 degrees above the skin, mean: {none:+.1f} dB without a fade, {faded:+.1f} dB with it")
    good = abs(none) < abs(faded) - 5.0
    print("ALL RIGHT" if good else "THE FADE FITS BETTER")
    sys.exit(0 if good else 1)
