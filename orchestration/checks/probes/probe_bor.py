"""GHOST's body-of-revolution solver: spheres against their exact series, the run script and its file.

A sphere's exact field comes from this file, for any number of layers. A sphere
moved along the body's axis shows phase and angle conventions, and a cone, which
has no exact series, is only recorded.
"""
from probe_kit import Probe

p = Probe('bor', paths=('tools/GHOST',))

import os
import re
import subprocess
import sys

import numpy as np
from scipy import special

from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.runs.inputs import load_geometry_snapshot
from GRIM_Backend.datasets.grid import RcsGrid

os.environ['SLURM_CPUS_PER_TASK'] = '1'     # one processor, so that every machine plans the same run
C0 = 299792458.0
BACKEND = p.tree / 'tools/GHOST/ghost_backend'
COAT, FILL = (3 - .2j, 1.2 - .1j), (2 - .02j, 1)
ASPECTS = [0., 35., 90., 140., 180.]


# --- independent truth ------------------------------------------------------
def sphere(f_ghz, core, layers=()):
    """Exact backscattered field F, sigma = 4 pi |F|^2, exp(+jwt), phase centre in the middle of the sphere.

    core is (radius,) for metal or (radius, eps, mu), and each layer around it (outer radius, eps, mu).
    For every order and both wave types, w and w' / eps (or w' / mu) are continuous across each interface.
    """
    k, total = 2 * np.pi * f_ghz * 1e9 / C0, 0j

    def bessel(n, x):
        """x j, x y and their derivatives."""
        j, y = special.spherical_jn(n, x), special.spherical_yn(n, x)
        return x * j, x * y, j + x * special.spherical_jn(n, x, True), y + x * special.spherical_yn(n, x, True)

    outer = [*layers, (np.inf, 1, 1)]
    for n in range(1, int(k * (layers[-1][0] if layers else core[0]) * 1.2) + 12):
        reflected = []
        for wave in (0, 1):                     # 0: w' / eps continuous, 1: w' / mu continuous
            if len(core) == 1:
                w, slope = (1, 0) if wave == 0 else (0, 1)
            else:
                q = k * np.sqrt(complex(core[1] * core[2]))
                s, _, ds, _ = bessel(n, q * core[0])
                w, slope = s, q * ds / core[1 + wave]
            radius = core[0]
            for edge, eps, mu in outer:
                q, scale = k * np.sqrt(complex(eps * mu)), (eps, mu)[wave]
                s, c, ds, dc = bessel(n, q * radius)
                if edge == np.inf:
                    h, dh = s - 1j * c, ds - 1j * dc
                    reflected.append(-(slope * s - w * q * ds) / (slope * h - w * q * dh))
                    break
                a, b = np.linalg.solve([[s, c], [q * ds / scale, q * dc / scale]], [w, slope])
                s, c, ds, dc = bessel(n, q * edge)
                w, slope, radius = a * s + b * c, q * (a * ds + b * dc) / scale, edge
        electric, magnetic = reflected
        total += (2 * n + 1) * (-1)**n * (magnetic - electric)
    return 1j / (2 * k) * total


def worst(got, truth):
    return float(np.max(np.abs(np.asarray(got) - truth)) / np.max(np.abs(truth)))


# --- geometry ----------------------------------------------------------------
def profile(radius, along=0., pieces=22):
    """Half circle from the +z end of the axis to the -z end, as x (radius) and y (axis) in metres."""
    t = np.linspace(0, np.pi, pieces + 1)
    radius = radius * (1 + (np.pi / pieces / 2)**2 / 3)     # straight pieces with the circle's mean radius
    x, y = radius * np.sin(t), radius * np.cos(t) + along
    x[[0, -1]] = 0
    return np.column_stack([x[:-1], y[:-1], x[1:], y[1:]])


def write_geo(name, segments, materials=()):
    path = p.work / f'{name}.geo'
    lines = [f'Title: {name}']
    for label, properties, rows in segments:
        lines += [f'Segment: {label}', f'properties: {properties}', *(' '.join('%.12g' % v for v in row) for row in rows)]
    path.write_text('\n'.join([*lines, 'IBCS_Resistances:', 'Dielectrics:', *materials, '']), encoding='utf-8')
    return path


def solve(path, f_ghz, aspects):
    snapshot, folder = load_geometry_snapshot(str(path), {})
    result = solve_monostatic_rcs_bor(snapshot, f_ghz, aspects, geometry_units='meters', material_base_dir=folder, workers=1)
    channels = result['co_solved_samples']
    return {pol: np.array([complex(row['rcs_amp_real'], row['rcs_amp_imag']) for row in channels[pol]]).reshape(len(f_ghz), -1)
            for pol in ('VV', 'HH')}


MATERIALS = ['1 %g %g %g %g' % (COAT[0].real, COAT[0].imag, COAT[1].real, COAT[1].imag), '2 2 -0.02 1 0']
R, T = .06, .008
SPHERES = {     # name: segments, then the arguments of sphere()
    'metal': ([('skin', '2 0 0 0 0', profile(R))], (R,), []),
    'dielectric': ([('skin', '3 0 0 2 0', profile(R))], (R, *FILL), []),
    'coated': ([('skin', '3 0 0 1 0', profile(R + T)), ('core', '4 0 0 1 0', profile(R))], (R,), [(R + T, *COAT)]),
}
SWEEP = [.6, 1.7]

with p.step('exact series'):
    small, large = .05, 1.
    k = 2 * np.pi * small * 1e9 / C0
    p.check('series: a tiny metal sphere gives 1.5 k^2 a^3', abs(sphere(small, (R,)) / (1.5 * k**2 * R**3) - 1) < .01)
    k = 2 * np.pi * 30e9 / C0
    p.check('series: a large metal sphere gives a / 2', abs(abs(sphere(30., (.1,))) / .05 - 1) < .02)
    p.check('series: an air layer changes nothing', abs(sphere(2., (R,), [(R + T, 1, 1)]) - sphere(2., (R,))) < 1e-12)

for name, (segments, core, layers) in SPHERES.items():
    with p.step(f'{name} sphere'):
        got = solve(write_geo(name, segments, MATERIALS), SWEEP, ASPECTS)
        truth = np.array([[sphere(f, core, layers)] * len(ASPECTS) for f in SWEEP])
        p.value(f'{name} sphere: exact field', truth[:, 0])
        for pol in ('VV', 'HH'):
            p.value(f'{name} sphere: field {pol}', got[pol])
            p.check(f'{name} sphere: {pol} is exact', worst(got[pol], truth) < 3e-3, worst(got[pol], truth))

# --- run script, saved file and the azimuths it accepts --------------------------
ALONG, NOSE = .1, dict(BODY_AXIS_AZ_DEG=40., BODY_AXIS_EL_DEG=15., BODY_ROLL_DEG=0.)
AZ, EL = [0., 40., 130., 220., 355.], [-30., 0., 15.]


def run(name, azimuths):
    """Run a copy of GHOST's local script with its CONFIG lines changed, and load the file it wrote."""
    settings = dict(GEOMETRY_DIRS=[str(p.work / 'bodies')], FREQUENCIES_GHZ=[1.1], AZIMUTHS_DEG=azimuths, ELEVATIONS_DEG=EL,
                    OUTPUT_DIR=str(p.work / name), WORKERS=1, WORKERS_PER_UNIT=1, GEOMETRY_UNITS='meters',
                    MESH_CERTIFICATION=False, **NOSE)
    text = (BACKEND / 'run_local_bor.py').read_text(encoding='utf-8')
    for key, value in settings.items():
        text, changed = re.subn(rf'(?m)^{key} *=.*$', lambda _: f'{key} = {value!r}', text)
        if changed != 1:
            raise LookupError(f'the script has {changed} settings named {key}')
    script = p.work / f'{name}.py'
    script.write_text(text, encoding='utf-8')
    done = subprocess.run([sys.executable, str(script)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=150, cwd=p.work,
                          env=dict(os.environ, PYTHONPATH=str(p.tree / 'tools/GHOST')))
    said = done.stdout.decode('utf-8', 'replace')
    if done.returncode:
        return None, said.strip().splitlines()[-1]
    path, = [q for q in (p.work / name).rglob('*.grim') if 'by_frequency' not in q.parts]
    return RcsGrid.load(str(path)), path.name


def expected(azimuths):
    """The moved sphere's field, shaped (azimuth, elevation)."""
    a, e = np.meshgrid(np.radians(azimuths), np.radians(EL), indexing='ij')
    a0, e0 = np.radians(NOSE['BODY_AXIS_AZ_DEG']), np.radians(NOSE['BODY_AXIS_EL_DEG'])
    ahead = np.cos(e) * np.cos(e0) * np.cos(a - a0) + np.sin(e) * np.sin(e0)
    return sphere(1.1, (R,)) * np.exp(2j * 2 * np.pi * 1.1e9 / C0 * ALONG * ahead) * np.sqrt(4 * np.pi)


with p.step('run script'):
    (p.work / 'bodies').mkdir()
    write_geo('bodies/ball', [('skin', '2 0 0 0 0', profile(R, ALONG))])
    for name, azimuths in (('turn', AZ), ('from_minus_180', [-180., -90., 0., 90.]), ('both_ends', [0., 120., 240., 360.])):
        grid, said = run(name, azimuths)
        p.text(f'run {name}', said)
        if grid is None:
            continue
        kept = grid.azimuths
        p.value(f'run {name}: azimuths', kept)
        p.text(f'run {name}: polarizations', ' '.join(map(str, grid.polarizations)))
        for pol in ('VV', 'HH'):
            field = grid.rcs[:, :, 0, list(grid.polarizations).index(pol)]
            p.value(f'run {name}: field {pol}', field)
            p.check(f'run {name}: {pol} is exact', worst(field, expected(kept)) < 4e-3, worst(field, expected(kept)))
p.finish()
