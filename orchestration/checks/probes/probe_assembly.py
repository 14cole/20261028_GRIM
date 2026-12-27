"""Assembly: placed features, corners, wings, recipes, response trees and the Assembly tab."""
from probe_kit import Probe, point_targets
import base64
import contextlib
import io
import json
import pathlib
import re
import struct
import subprocess
import sys

import numpy as np
from scipy.special import hankel2, jv

p = Probe('assembly', paths=('tools/GHOST',))

from GRIM_Backend.datasets.grid import RcsGrid
from ghost_backend.assembly import fields
try:
    from GRIM_Backend.assembly.calculation import workflow
except ImportError:                     # a version from before UPD-122
    from ghost_backend.assembly import workflow
try:
    from ghost_backend.assembly.expand_wing_sections import expand_wing_sections
except ImportError:
    expand_wing_sections = None         # a wing belongs in the body's mesh since the wing part is gone

C0, INCH = 299792458., .0254
POLS = ('VV', 'HH', 'VH')
AZ, EL, GHZ = np.arange(5., 360., 10.), np.array([-20., 10., 35.]), np.array([3., 3.5])
SIGMA_3D = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')
POINT_COLUMNS = 'placement_id,dataset_id,x,y,z,nx,ny,nz,roll_x,roll_y,roll_z'
LINE_COLUMNS = 'line_id,dataset_id,segment_index,x1,y1,z1,x2,y2,z2,n1x,n1y,n1z,n2x,n2y,n2z'

# --- independent truth ------------------------------------------------------
# F with sigma = 4 pi |F|^2, phase exp(+2jk r.d), CAD axes +x right, +y nose, +z up, meters.


def looks(az, el, nose=(0, 0, 0)):
    """Directions to the radar and its V and H, in CAD axes. nose is the body's azimuth, elevation and roll."""
    a, e = np.meshgrid(np.radians(az), np.radians(el), indexing='ij')
    d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)
    h = np.stack([-np.sin(a), np.cos(a), 0 * a], -1)
    (c1, c2, c3), (s1, s2, s3) = np.cos(np.radians(nose)), np.sin(np.radians(nose))
    axes = (np.array([[c1, -s1, 0], [s1, c1, 0], [0, 0, 1]]) @ np.array([[c2, 0, -s2], [0, 1, 0], [s2, 0, c2]])
            @ np.array([[1, 0, 0], [0, c3, -s3], [0, s3, c3]]))
    forward, left, up = axes.T
    return [np.stack([-(u @ left), u @ forward, u @ up], -1) for u in (d, np.cross(h, d), h)]


def unit(v):
    return v / np.linalg.norm(v, axis=-1)[..., None]


def channels(e, v, h):
    """VV, HH and VH shares of a field that is sent and received along e."""
    along_v, along_h = np.sum(e * v, -1), np.sum(e * h, -1)
    return np.stack([along_v ** 2, along_h ** 2, along_v * along_h], -1)


def wavenumber(ghz):
    return 2 * np.pi * ghz * 1e9 / C0


def within(x, dx, low, high):
    """Stretch of the ray x + t dx that lies between low and high, as (enter, leave)."""
    with np.errstate(divide='ignore', invalid='ignore'):
        return np.sort([(low - x) / dx, (high - x) / dx], 0)


def stopped(stretches):
    """Whether a ray meets the convex solid that is the overlap of these stretches."""
    enter, leave = np.max([s[0] for s in stretches], 0), np.min([s[1] for s in stretches], 0)
    return leave > np.maximum(enter, 0) + 1e-9


def behind_block(r, d):
    """Rays from r (points, 3) toward d (az, el, 3) that the raised block of the deck body stops."""
    return stopped([within(r[:, None, None, i], d[..., i], *limits)
                    for i, limits in enumerate(((-.2, .2), (.2, .5), (.1, .4)))])


def behind_spindle(r, d):
    """The same for a closed cylinder along y with radius .1 and half length .3."""
    x, y, z = (r[:, None, None, i] for i in range(3))
    a, b, c = d[..., 0] ** 2 + d[..., 2] ** 2, x * d[..., 0] + z * d[..., 2], x ** 2 + z ** 2 - .1 ** 2
    with np.errstate(invalid='ignore'):
        half = np.sqrt(b ** 2 - a * c)
    return stopped([np.array([(-b - half) / a, (-b + half) / a]), within(y, d[..., 1], -.3, .3)])


# Since UPD-124 a part that is seen edge-on, or up to this many degrees below its own skin, counts with its response at elevation 0.
EDGE_ON = .25 if hasattr(fields, 'response_elevations') else 0.


def seen_from(d, at, normal, behind=None, all_around=False):
    """Which looks count for a part at a place, by the rule of the version: (lit, how far above its skin its response is read)."""
    rise = d @ normal
    lit = ((rise > 1e-9) | all_around) & (~behind(at[None], d)[0] if behind else True)
    if not EDGE_ON:
        return lit, rise
    level = np.abs(rise) <= np.sin(np.radians(EDGE_ON))
    if behind:                                                  # such a look passes level with the skin, 1/16 of the shortest wavelength above it
        clear = ~behind((at + C0 / (16e9 * max(GHZ)) * normal)[None], unit(d - rise[..., None] * normal))[0]
    else:
        clear = True
    return np.where(level, clear, lit), rise if all_around else np.where(level, np.maximum(rise, 0), rise)


def point_truth(view, ghz, places, behind=None, all_around=()):
    """Sum of placed point features. They light up only on their outer side, except the kinds in all_around."""
    d, v, h = view
    total = 0
    for kind, at, normal, roll in places:
        at, normal, roll = (np.array(w, float) for w in (at, normal, roll))
        normal = unit(normal)
        lit, rise = seen_from(d, at, normal, behind, kind in all_around)
        axis = unit(roll - (roll @ normal) * normal)
        shape = BALL(rise)[..., None] * np.array([1, 1, 0]) if kind == 'ball' else DIPOLE * channels(axis, v, h)
        total = total + shape * (lit * np.exp(2j * wavenumber(ghz) * (d @ at)))[..., None]
    return total


def line_truth(view, ghz, start, end, tm, te, behind=None, pieces=2000):
    """Straight line: 2-D amplitudes tm and te at each look times the exact phase integral over its lit part."""
    d, v, h = view
    start, end, k = np.array(start, float), np.array(end, float), wavenumber(ghz)
    length, t = np.linalg.norm(end - start), unit(end - start)
    if behind is None:
        path = length * np.sinc(k * length * (d @ t) / np.pi) * np.exp(1j * k * (d @ (start + end)))
    else:
        r = start + (np.arange(pieces) + .5)[:, None] / pieces * (end - start)
        path = length * np.mean(~behind(r, d) * np.exp(2j * k * np.einsum('pi,aei->pae', r, d)), 0)
    along, across = unit(t - (d @ t)[..., None] * d), unit(np.cross(t, d))
    return (te[..., None] * channels(across, v, h) - tm[..., None] * channels(along, v, h)) * path[..., None] / (4 * np.pi)


def seam_truth(view, ghz, start, end, normal, behind=None, fade_deg=10., tm_turn=1.):
    """A seam on the skin: read at the angle around the line, faded over the last degrees before edge-on."""
    d, normal = view[0], np.array(normal, float)
    t, rise = unit(np.subtract(end, start)), d @ normal
    around = np.arctan2(rise, d @ np.cross(t, normal))
    risen = np.clip(np.degrees(np.arcsin(rise)) / fade_deg, 0, 1) if fade_deg else 1.
    fade = np.where(rise > 0, .5 - .5 * np.cos(np.pi * risen), 0)
    tm, te = SEAM(around, ghz)
    return line_truth(view, ghz, start, end, tm * fade * tm_turn, te * fade, behind)


def rod_series(ka):
    """Exact 2-D amplitudes (TM, TE) of a round metal rod seen from any side."""
    n, ka = np.arange(20), np.asarray(ka)[..., None]
    sign = np.where(n == 0, 1, 2) * (-1.) ** n
    dj, dh = ((f(n - 1, ka) - f(n + 1, ka)) / 2 for f in (jv, hankel2))
    return 4j * np.sum(sign * jv(n, ka) / hankel2(n, ka), -1), 4j * np.sum(sign * dj / dh, -1)


def without_digests(text):
    """A message without file digests, which depend on how a version stores its files."""
    return re.sub('[0-9a-f]{12,64}', 'DIGEST', text)


def near(name, found, truth, share):
    """Check a field against the truth. share is the allowed error relative to the peak."""
    worst, peak = np.abs(found - truth).max(), np.abs(truth).max()
    p.check(name, worst <= share * peak, f'off by {worst / peak:.1e} of the peak, {share:.0e} allowed')


# --- the parts -------------------------------------------------------------

DIPOLE = .03 * np.exp(-.7j)


def BALL(rise):
    return .02 * np.exp(.4j) * (1 + .5 * rise)


def SEAM(around, ghz):
    """2-D amplitudes (TM, TE) of the seam at the angle around it."""
    return .02j * ghz * (1 + .3 * np.cos(around)), .5 * (1 - .4 * np.cos(around)) + 0j


# What a body file written by GHOST says about its field.
GHOST_FIELD = dict(time_convention='exp(+jwt)', complex_field_domain=fields.RADAR_COMPONENT_FIELD_DOMAIN,
                   phase_reference=fields.RADAR_COMPONENT_PHASE_REFERENCE, amplitude_convention=fields.PHYSICAL_3D_AMPLITUDE_CONVENTION)


def body_file(name, az=AZ, el=EL, pols=POLS, scale=1., **extra):
    """A clean body with a known field."""
    RcsGrid(az, el, GHZ, list(pols), rcs=scale * point_targets(az, el, GHZ, pols), units=SIGMA_3D, extra=extra).save(name)


def point_file(name, kind, pols=POLS):
    """The response of a point feature around its own normal, with x along its roll direction."""
    az, el = np.arange(0., 361., 3.), np.arange(-90., 91., 3.)
    a, e = np.meshgrid(np.radians(az), np.radians(el), indexing='ij')
    a[:, [0, -1]] = 0                            # a pole has one field, whatever the azimuth
    theta = np.stack([np.sin(e) * np.cos(a), np.sin(e) * np.sin(a), -np.cos(e)], -1)
    phi = np.stack([-np.sin(a), np.cos(a), 0 * a], -1)
    shape = (BALL(np.sin(e))[..., None] * np.array([1, 1, 0]) if kind == 'ball'
             else DIPOLE * channels(np.array([1., 0, 0]), theta, phi))
    field = np.repeat(shape[:, :, None], len(GHZ), 2)[..., :len(pols)]
    RcsGrid(az, el, GHZ, list(pols), rcs=np.sqrt(4 * np.pi) * field, units=SIGMA_3D,
            extra={**fields.point_pattern_convention_metadata(), 'time_convention': 'exp(+jwt)'}).save(name)


def seam_file(name):
    """The 2-D response of a line feature, VV for TE and HH for TM."""
    angles = np.arange(0., 181., 3.)
    tm, te = np.moveaxis([SEAM(np.radians(angles), f) for f in GHZ], 0, -1)
    RcsGrid(angles, [0.], GHZ, ['VV', 'HH'], rcs=np.stack([te, tm], -1)[:, None] / (2 * np.sqrt(wavenumber(GHZ)))[:, None],
            units={**SIGMA_3D, 'rcs_linear_quantity': 'sigma_2d'},
            extra=dict(time_convention='exp(+jwt)', complex_field_domain=fields.PHYSICAL_2D_FIELD_DOMAIN,
                       phase_reference=fields.PHYSICAL_2D_PHASE_REFERENCE,
                       amplitude_convention=fields.PHYSICAL_2D_AMPLITUDE_CONVENTION)).save(name)


def write_stl(name, triangles):
    normals = unit(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]))
    with open(name, 'wb') as out:
        out.write(bytes(80) + struct.pack('<I', len(triangles)))
        for normal, corners in zip(normals, triangles):
            out.write(np.concatenate([normal, corners.ravel()]).astype('<f4').tobytes() + bytes(2))


def write_facet(name, triangles):
    """The same mesh as an indexed text file."""
    corners, index = np.unique(np.round(triangles.reshape(-1, 3), 12), axis=0, return_inverse=True)
    lines = [f'{len(corners)} {len(triangles)}'] + [f'{i} {x!r} {y!r} {z!r}' for i, (x, y, z) in enumerate(corners.tolist(), 1)]
    lines += [f'{i} {a} {b} {c}' for i, (a, b, c) in enumerate((index.reshape(-1, 3) + 1).tolist(), 1)]
    (p.work / name).write_text('\n'.join(lines) + '\n')


def deck_body():
    """A flat deck with a raised block at the nose: an L seen from the side, .4 m wide."""
    side = np.array([[-.5, -.1], [.5, -.1], [.5, .4], [.2, .4], [.2, .1], [-.5, .1]])
    left, right = (np.column_stack([np.full(6, x), side]) for x in (-.2, .2))
    faces = [face for i, j in zip(range(6), (1, 2, 3, 4, 5, 0))
             for face in ([left[i], right[j], right[i]], [left[i], left[j], right[j]])]
    for a, b in ((5, 0), (0, 1), (1, 2), (2, 3)):
        faces += [[right[4], right[a], right[b]], [left[4], left[b], left[a]]]
    return np.array(faces)


def tube_body(radius=.2, half=.5, sides=72):
    """A closed cylinder along y made of flat strips."""
    a = 2 * np.pi * np.arange(sides + 1) / sides
    back, front = (np.column_stack([radius * np.sin(a), np.full(sides + 1, y), radius * np.cos(a)]) for y in (-half, half))
    return np.array([face for i in range(sides) for face in (
        [back[i + 1], front[i + 1], front[i]], [back[i + 1], front[i], back[i]],
        [back[i], (0, -half, 0), back[i + 1]], [front[i + 1], (0, half, 0), front[i]])], float)


# name -> response, position in meters, outward normal, roll reference
PLACES = {'deck': ('ball', (.05, -.1, .1), (0, 0, 1), (0, 1, 0)),
          'left': ('ball', (-.2, -.3, .02), (-1, 0, 0), (0, 1, 0)),
          'antenna': ('wire', (.1, .35, .4), (0, 0, 1), (.6, .8, 0))}
JOINT = ((-.05, -.45, .1), (.1, -.2, .1), (-.1, .12, .1))       # a bent seam on the deck
UP = (0., 0., 1.)


def write_points(name, places=PLACES, unit_m=INCH):
    rows = [','.join([key, kind, *(repr(float(v)) for v in (*np.divide(at, unit_m), *normal, *roll))])
            for key, (kind, at, normal, roll) in places.items()]
    (p.work / name).write_text('\n'.join([POINT_COLUMNS, *rows]) + '\n')


def line_rows(name, kind, points, normals, unit_m=INCH):
    ends = zip(points[:-1], points[1:], normals[:-1], normals[1:])
    return [','.join([name, kind, str(i), *(repr(float(v)) for v in (*np.divide(a, unit_m), *np.divide(b, unit_m), *n1, *n2))])
            for i, (a, b, n1, n2) in enumerate(ends, 1)]


def write_lines(name, rows):
    (p.work / name).write_text('\n'.join([LINE_COLUMNS, *rows]) + '\n')


def vehicle_truth(parts=('deck', 'left', 'antenna', 'joint'), shadow=True, az=AZ, el=EL, ghz=GHZ):
    """Exact field of the features on the deck body, shaped (az, el, f, pol)."""
    view, behind = looks(az, el), behind_block if shadow else None
    legs = list(zip(JOINT[:-1], JOINT[1:])) if 'joint' in parts else []
    places = [PLACES[name] for name in parts if name != 'joint']
    return np.stack([point_truth(view, f, places, behind) + sum(seam_truth(view, f, a, b, UP, behind) for a, b in legs)
                     for f in ghz], 2)


def field(path):
    """F of a saved response."""
    return RcsGrid.load(str(path)).rcs / np.sqrt(4 * np.pi)


def request(output, **options):
    return workflow.FeatureAssemblyRequest(**{**dict(
        base_grim='body.grim', output_grim=output, coordinate_units='inches', surface_mesh='body.stl',
        surface_units='meters', shadow=True, base_dir=str(p.work),
        nose_azimuth_deg=0.), **options})                 # these files count azimuth from +y and don't say so


def place(output, **options):
    """Place features through the GHOST workflow. Returns the plan, the added field and the total field."""
    plan = workflow.prepare_feature_assembly(request(output, **options))
    workflow.execute_feature_assembly(plan)
    return plan, field(plan.features_only_output_path), field(plan.output_path)


POINTS = dict(point_locations_csv='points.csv', point_datasets={'ball': 'ball.grim', 'wire': 'wire.grim'})
LINES = dict(line_locations_csv='lines.csv', line_datasets={'seam': 'seam.grim'})

with p.step('write the parts'):
    body_file('body.grim')
    point_file('ball.grim', 'ball')
    point_file('wire.grim', 'wire')
    seam_file('seam.grim')
    write_stl('body.stl', deck_body())
    write_facet('tube.facet', tube_body())
    write_points('points.csv')
    write_lines('lines.csv', line_rows('joint', 'seam', JOINT, [UP] * 3))
    BODY = field('body.grim')

# --- features placed from CSV files ----------------------------------------
for shadow in (False, True):
    word = 'shadowed' if shadow else 'in the open'
    with p.step(f'points {word}'):
        plan, added, total = place(f'points{shadow}.grim', shadow=shadow, **POINTS)
        p.value(f'points {word}, added field', added)
        near(f'points {word}: phase, turn and lit side are exact', added, vehicle_truth(('deck', 'left', 'antenna'), shadow), 1e-3)
        near(f'points {word}: total is body plus parts', total - BODY, added, 1e-9)
        p.text(f'points {word}, advice', '\n'.join(plan.validation_warnings))
    with p.step(f'lines {word}'):
        plan, added, total = place(f'lines{shadow}.grim', shadow=shadow, **LINES)
        p.value(f'lines {word}, added field', added)
        near(f'lines {word}: sin x / x and bend are exact', added, vehicle_truth(('joint',), shadow), 1e-3)
        near(f'lines {word}: total is body plus parts', total - BODY, added, 1e-9)

with p.step('the block hides the deck'):
    # Level looks from the nose: the block stands between the radar and the deck point.
    lit = vehicle_truth(('deck',), False)
    p.check('some looks at the deck point are blocked', np.any((np.abs(vehicle_truth(('deck',))) == 0) & (np.abs(lit) > 0)))
    p.value('placement distances from the skin', [r['skin_offset_m'] for r in place('again.grim', **POINTS)[0].point_records])

with p.step('the same parts in other units'):
    write_points('mm.csv', unit_m=1e-3)
    write_stl('inches.stl', deck_body() / INCH)
    metric = place('mm.grim', coordinate_units='millimeters', surface_mesh='inches.stl', surface_units='inches',
                   **{**POINTS, 'point_locations_csv': 'mm.csv'})[1]
    near('points in millimeters on a mesh in inches are exact', metric, vehicle_truth(('deck', 'left', 'antenna')), 1e-3)
    write_stl('inside_out.stl', deck_body()[:, ::-1])
    flipped = place('flipped.grim', surface_mesh='inside_out.stl', flip_surface_normals=True, **POINTS)[1]
    near('points on an inside-out mesh with its normals flipped are exact', flipped, vehicle_truth(('deck', 'left', 'antenna')), 1e-3)

with p.step('a body stored with V pointing up'):
    # GRIM's wedge conversion stores V this way up and GHOST the other, so VH differs in sign.
    # Recorded, not judged: main adds the parts without converting and without a message.
    body_file('v_up.grim', polarization_basis='grim_conic_spherical_vh_v1')
    plan, added, total = place('v_up_total.grim', base_grim='v_up.grim', **POINTS)
    p.value('body with V pointing up, total field', total)
    p.text('body with V pointing up, advice', '\n'.join(plan.validation_warnings))
    near('body with V pointing up: VV and HH need no conversion', total[..., :2], (BODY + vehicle_truth(('deck', 'left', 'antenna')))[..., :2], 1e-3)

with p.step('placements to refuse and to accept'):
    def answer(**options):
        """The message when these placements are refused, or an empty text."""
        try:
            workflow.prepare_feature_assembly(request('refused.grim', **options))
        except Exception as refused:
            return f'{type(refused).__name__}: {refused}'
        return ''

    def point(at=(.05, -.1, .1), normal=UP, roll=(0, 1, 0), kind='ball'):
        write_points('try.csv', {'part': (kind, at, normal, roll)})
        return (p.work / 'try.csv').read_text()

    def seam(*ends, z=.1, order=(1, 2)):
        rows = [row for a, b in ends for row in line_rows('part', 'seam', [(*a, z), (*b, z)], [UP, UP])]
        return '\n'.join([LINE_COLUMNS, *(row.replace('seam,1,', f'seam,{i},') for i, row in zip(order, rows))])

    good, tip = (p.work / 'points.csv').read_text(), lambda deg: (0, np.sin(np.radians(deg)), np.cos(np.radians(deg)))
    bad_points = {
        'point 3 mm above the skin': point(at=(.05, -.1, .103)), 'point with an inward normal': point(normal=(0, 0, -1)),
        'point with its normal 20 deg off': point(normal=tip(20)), 'point rolled about its normal': point(roll=UP),
        'point with an unmapped response': point(kind='bolt'), 'point file without its last column': good.replace(',roll_z', ''),
        'point file with a word for a number': good.replace(',1.0,', ',up,', 1), 'two points with one name': good.replace('left,', 'deck,')}
    a, b, c = (0., -.4), (0., -.2), (.1, -.1)
    bad_lines = {
        'line 3 mm above the skin': seam((a, b), z=.103), 'line with a gap': seam((a, b), (c, (.1, 0.))),
        'line with a missing segment number': seam((a, b), (b, c), order=(1, 3)), 'line that doubles back': seam((a, b), (b, (0., -.3)))}
    for word, text in {**bad_points, **bad_lines}.items():
        (p.work / 'try.csv').write_text(text)
        message = answer(**({**POINTS, 'point_locations_csv': 'try.csv'} if word in bad_points else {**LINES, 'line_locations_csv': 'try.csv'}))
        p.check(f'{word} is refused', message)
        p.text(f'{word}, message', message)
    near_skin = ('ball', (.05, -.1, .1005), tip(10), (0, 1, 0))
    write_points('try.csv', {'part': near_skin})
    near('a point half a millimeter off the skin stays where it was put',
         place('near.grim', **{**POINTS, 'point_locations_csv': 'try.csv'})[1],
         np.stack([point_truth(looks(AZ, EL), f, [near_skin], behind_block) for f in GHZ], 2), 1e-3)

with p.step('seam around a tube'):
    # The tube is convex, so it cannot hide a seam on its own lit side.
    angle = np.radians(np.arange(-57.5, 63, 5.))
    ring = np.column_stack([np.sin(angle), 0 * angle, np.cos(angle)])
    write_lines('ring.csv', line_rows('ring', 'seam', .2 * ring, ring))
    body_file('few.grim', az=AZ[::3], el=[10.])
    ring_field = {shadow: place(f'ring{shadow}.grim', base_grim='few.grim', shadow=shadow, surface_mesh='tube.facet',
                                line_locations_csv='ring.csv', line_datasets={'seam': 'seam.grim'})[1] for shadow in (False, True)}
    p.value('seam around a tube in the open', ring_field[False])
    p.value('seam around a tube shadowed', ring_field[True])
    p.value('seam around a tube, power kept with shadowing, dB',
            10 * np.log10(np.sum(np.abs(ring_field[True]) ** 2) / np.sum(np.abs(ring_field[False]) ** 2)))

# --- a body of revolution that carries its own shape, at an attitude --------
NOSE = (20., 10., 30.)                            # azimuth, elevation, roll
ROUND = lambda y, a, r=1.: (r * np.sin(np.radians(a)), y, r * np.cos(np.radians(a)))
SPOTS = {'top': ('wire', ROUND(.2, 0, .1), ROUND(0, 0), (0, 1, .4)),
         'side': ('wire', ROUND(-.1, 77, .1), ROUND(0, 77), (1, 1, 0)),
         'belly': ('ball', ROUND(.05, 200, .1), ROUND(0, 200), (0, 1, 0))}

with p.step('body of revolution at an attitude'):
    aspects, blank = np.arange(0., 181., 30.), np.zeros((7, 2))
    body_file('spindle.grim', **GHOST_FIELD, body_profile_rho_m=np.array([0, .1, .1, 0]), body_profile_z_m=np.array([.3, .3, -.3, -.3]),
              body_profile_kind='outer_boundary', body_model_aspects_deg=aspects,
              **{f'body_model_amp_{pol}_{part}': blank for pol in ('vv', 'hh') for part in ('real', 'imag')},
              requested_radar_grid_json=json.dumps(dict(
                  schema='ghost.workflow.requested-radar-grid.v1', frequencies_ghz=list(GHZ), azimuths_deg=list(AZ),
                  elevations_deg=list(EL), axis_az_deg=NOSE[0], axis_el_deg=NOSE[1], roll_deg=NOSE[2])))
    write_points('spots.csv', SPOTS)
    plan, added, total = place('turned.grim', base_grim='spindle.grim', surface_mesh=None, nose_azimuth_deg=None,
                               **{**POINTS, 'point_locations_csv': 'spots.csv'})
    p.value('points on a turned body, added field', added)
    near('points on a turned body are exact', added,
         np.stack([point_truth(looks(AZ, EL, NOSE), f, SPOTS.values()) for f in GHZ], 2), 1e-3)
    p.text('points on a turned body, advice', '\n'.join(plan.validation_warnings))

with p.step('looks exactly along the skin'):
    # Points have a rule there since UPD-124. Lines have no lit side in theory, so their result is recorded, not judged.
    body_file('square.grim', az=np.array([0., 90., 180., 270.]), el=np.array([0.]))
    level = place('edge.grim', base_grim='square.grim', **POINTS)[1]
    p.value('added size at looks along the skin', np.abs(level))
    near('points seen exactly along their skin follow the rule', level, vehicle_truth(('deck', 'left', 'antenna'), az=np.array([0., 90., 180., 270.]), el=np.array([0.])), 1e-3)
    p.value('added size of a seam at looks along the skin', np.abs(place('edge_seam.grim', base_grim='square.grim', **LINES)[1]))

# --- wings made of 2-D sections, and the corner where they meet a body ------
ROD_RADIUS = .02
ROD = dict(root=(.12, -.2, .03), tip=(.4, -.1, .03), normal=UP)


def section_file(name, outline):
    """A closed metal outline in meters, listed clockwise."""
    ends = np.roll(outline, -1, 0)
    (p.work / name).write_text('title: section\nsegment: skin\nproperties: 2 -20 0 0 0\n' + ''.join(
        f'{x1:.9f} {y1:.9f} {x2:.9f} {y2:.9f}\n' for (x1, y1), (x2, y2) in zip(outline, ends)))


def wing(output, sections, az=AZ, el=EL, **options):
    """Expand 2-D sections at 3 GHz, or on the grid of body_grim. Returns the field and the messages."""
    grid = {} if 'body_grim' in options else dict(frequencies_ghz=[3.], azimuths_deg=list(az), elevations_deg=list(el))
    done = expand_wing_sections(sections, **{**dict(output_grim=output, coordinate_units='meters', geometry_units='meters',
                                                    section_angle_step_deg=5., base_dir=str(p.work)), **grid, **options})
    return field(done['output']), '\n'.join(done['warnings'])


def rod_truth(view, ghz, behind=None, slanted=False, side=1):
    """A round metal rod: the exact 2-D series times the line integral. side=-1 is its mirror image.

    For a slanted look the exact transverse problem is the same rod at the frequency f cos(tilt).
    """
    root, tip = (np.multiply(ROD[key], (side, 1, 1)) for key in ('root', 'tip'))
    along = view[0] @ unit(tip - root)
    tm, te = rod_series(wavenumber(ghz) * ROD_RADIUS * (np.sqrt(1 - along ** 2) if slanted else np.ones(along.shape)))
    return line_truth(view, ghz, root, tip, tm, te, behind)


if expand_wing_sections:
    with p.step('write the wing sections'):
        turn = -2 * np.pi * np.arange(48) / 48
        # A 48-sided polygon with the area of the circle.
        grow = np.sqrt(2 * np.pi / 48 / np.sin(2 * np.pi / 48))
        section_file('rod.geo', ROD_RADIUS * grow * np.column_stack([np.cos(turn), np.sin(turn)]))
        section_file('fin.geo', np.array([[-.05, 0], [-.02, .012], [.05, 0], [-.02, -.004]]))

    with p.step('rod wing'):
        found, _ = wing('rod.grim', [dict(ROD, geometry='rod.geo')])
        p.value('rod wing, field', found)
        near('rod wing matches the exact cylinder series', found[:, :, 0], rod_truth(looks(AZ, EL), 3.), 1e-3)
        inches, _ = wing('rod_inches.grim', [dict(geometry='rod.geo', normal=UP, **{key: np.divide(ROD[key], INCH) for key in ('root', 'tip')})],
                         coordinate_units='inches')
        near('rod wing placed in inches is the same', inches, found, 1e-9)
        turned, _ = wing('rod_turned.grim', [dict(ROD, geometry='rod.geo')],
                         **dict(zip(('axis_az_deg', 'axis_el_deg', 'roll_deg'), NOSE)))
        near('rod wing at an attitude is exact', turned[:, :, 0], rod_truth(looks(AZ, EL, NOSE), 3.), 1e-3)

    with p.step('rod wing behind a body of revolution'):
        found, advice = wing('rod_hidden.grim', [dict(ROD, geometry='rod.geo')], body_grim='spindle.grim')
        added = found - field('spindle.grim')
        p.value('rod wing behind a body, added field', added)
        near('rod wing behind a body: only the visible length adds', added[:, :, 0],
             rod_truth(looks(AZ, EL, NOSE), 3., behind_spindle), 5e-3)
        p.text('rod wing behind a body, advice', advice)
        p.text('rod wing on a body without a shape, advice', wing('rod_deck.grim', [dict(ROD, geometry='rod.geo')], body_grim='body.grim')[1])

    with p.step('rod wing with the slant correction'):
        # The suite reads solves half a radian apart linearly, good to 1 %. Leaving the correction out is 10 % off.
        found, _ = wing('rod_slanted.grim', [dict(ROD, geometry='rod.geo')], az=AZ[::2], el=[10.], oblique=True, oblique_max_tilt_deg=85.)
        p.value('rod wing with the slant correction, field', found)
        near('slant correction matches the exact series', found[:, :, 0], rod_truth(looks(AZ[::2], [10.]), 3., slanted=True), 1e-2)

    with p.step('mirrored tapered wing with corners'):
        stations = [dict(geometry='fin.geo', root=(.1, -.1, 0), tip=(.25, -.12, .01), normal=UP),
                    dict(geometry='fin.geo', root=(.25, -.12, .01), tip=(.4, -.2, .03), normal=UP)]
        root_corner = dict(fold_start=(.1, -.05, 0), fold_end=(.1, .15, 0), n_wing=UP, n_body=(1, 0, 0), face_width=.08)
        az = np.arange(0., 360., 15.)
        plain, _ = wing('fins.grim', stations, az=az, el=[0., 30.], mirror=True, section_angle_step_deg=1.)
        both, advice = wing('fins_corner.grim', stations, az=az, el=[0., 30.], mirror=True, section_angle_step_deg=1., corners=[root_corner])
        p.value('mirrored wing, field', plain)
        p.value('corners of a mirrored wing, field', both - plain)
        p.text('mirrored wing with corners, advice', advice)
        near('a mirrored wing looks the same from left and right', both, both[-np.arange(len(az))] * [1, 1, -1], 1e-6)
        p.check('looking from the left gives another field without the mirror image',
                np.abs(plain - wing('fin.grim', stations, az=az, el=[0., 30.], section_angle_step_deg=1.)[0]).max() > .1 * np.abs(plain).max())


def corner(twist=0., open_by=0., at=(.3, .1, .2), length=.4, width=.1):
    """A corner that faces az 300, el 40. twist turns the fold off horizontal, open_by takes it off square."""
    d, v, h = (w[0, 0] for w in looks([300.], [40.]))
    t = np.radians(twist)
    fold = np.cos(t) * h + np.sin(t) * v
    across, half = np.cross(d, fold), np.radians(45 - open_by / 2)
    return dict(fold_start=at - length / 2 * fold, fold_end=at + length / 2 * fold, face_width=width,
                n_wing=np.cos(half) * d + np.sin(half) * across, n_body=np.cos(half) * d - np.sin(half) * across)


if expand_wing_sections:
    with p.step('corner reflector'):
        az, el = np.arange(260., 341., 10.), np.array([10., 25., 40., 55., 70.])
        stub = [dict(geometry='rod.geo', root=(0, 0, 0), tip=(0, .1, 0), normal=UP)]

        def with_stub(**options):
            """The corners are added to the field of a short rod, which is taken off again. It need not be fine."""
            return wing('corner.grim', stub, az=az, el=el, section_angle_step_deg=20., **options)

        without, _ = with_stub()
        peak = np.sqrt(2) * .1 * .4 / (C0 / 3e9)                 # sigma = 8 pi a^2 L^2 / lambda^2
        for word, options in (('square', {}), ('twisted 45 deg', dict(twist=45.)), ('twisted 20 deg', dict(twist=20.)), ('open by 8 deg', dict(open_by=8.))):
            found, advice = with_stub(corners=[corner(**options)])
            added = found - without
            p.value(f'corner {word}, field', added)
            p.text(f'corner {word}, advice', advice)
            if 'open_by' not in options:
                # Two bounces flip the field across the fold: VV = -HH, and VH appears as the fold twists.
                t = 2 * np.radians(options.get('twist', 0.))
                truth = peak * np.array([-np.cos(t), np.cos(t), np.sin(t)])
                seen = added[4, 2, 0]
                turn = np.vdot(truth, seen) / peak ** 2             # main leaves the absolute phase open
                near(f'corner {word}: size and polarization at the bisector', seen, turn / abs(turn) * truth, 1e-3)
        moved = with_stub(corners=[corner(at=np.array([.1, .25, .3]))])[0] - without
        step = np.exp(2j * wavenumber(3.) * (looks(az, el)[0] @ [-.2, .15, .1]))
        square = with_stub(corners=[corner()])[0] - without
        near('moving a corner turns its phase', moved[:, :, 0], square[:, :, 0] * step[..., None], 1e-6)


# --- a recipe saved by main, from the command line ---------------------------
# Written by main's Assembly tab, recipe version 7. Later versions must keep reading it.
# Size and time in the source record are those of an older points.csv, the checksum is that of the present one: only that counts.
OLD_RECIPE = '''{
  "schema": "grim.feature-assembly-recipe", "version": 7, "name": "deck study", "variant": "open",
  "path_policy": "relative-to-recipe",
  "values": {
    "point_response_settings": {"wire": {"one_sided": false}},
    "line_response_settings": {"seam": {"psi_tm_deg": 90.0, "psi_te_deg": 0.0, "grazing_taper_deg": 0.0}},
    "study_frequencies_ghz": null, "study_azimuths_deg": [15.0, 45.0, 125.0, 235.0], "study_elevations_deg": null,
    "base_grim": "body.grim", "output_grim": "old.grim", "coordinate_units": "inches",
    "surface_mesh": "body.stl", "surface_units": "meters", "flip_surface_normals": false,
    "shadow": false, "shadow_bias_m": null,
    "point_locations_csv": "points.csv", "line_locations_csv": "lines.csv",
    "skin_tol_m": 0.000999999999996, "skin_phase_tol_deg": 15.0, "normal_tol_deg": 15.0,
    "allow_legacy_base_metadata": true, "require_feature_manifests": false, "require_body_mesh_certification": false,
    "base_dir": ".",
    "point_datasets": {"ball": "ball.grim", "wire": "wire.grim"}, "line_datasets": {"seam": "seam.grim"},
    "excluded_point_placement_ids": ["left"], "excluded_line_ids": []
  },
  "source_manifest": [
    {"role": "point_locations_csv", "path": "points.csv", "exists": true, "size": 300, "mtime_ns": 1798070825970873107,
     "sha256": "558224c0ea215bc67fba1215fa2ee361e0069863f1b6e88ea2726e7dfe9ecb94"}
  ]
}'''
OLD_AZ = [15., 45., 125., 235.]


def old_truth():
    """No shadows, "left" left out, the wire seen from all sides, the seam without fade and its TM part turned by -90 deg."""
    view = looks(OLD_AZ, EL)
    return np.stack([point_truth(view, f, [PLACES['deck'], PLACES['antenna']], all_around=('wire',))
                     + sum(seam_truth(view, f, a, b, UP, fade_deg=0, tm_turn=-1j) for a, b in zip(JOINT[:-1], JOINT[1:]))
                     for f in GHZ], 2)


def command(*words):
    """Run the Assembly command line. Returns its exit code and what it printed."""
    done = subprocess.run([sys.executable, '-m', 'GRIM_Backend.assembly.headless', '--quiet', *map(str, words)],
                          cwd=p.tree, capture_output=True, text=True, encoding='utf-8')
    return done.returncode, without_digests(done.stdout + done.stderr)


with p.step('recipes from the command line'):
    (p.work / 'old.assembly.json').write_text(OLD_RECIPE)
    (p.work / 'headless.assembly.json').write_text(OLD_RECIPE.replace('old.grim', 'headless.grim'))
    bare = json.loads(OLD_RECIPE.replace('old.grim', 'bare.grim'))
    bare['values'].update(point_locations_csv='', line_locations_csv='', point_datasets={}, line_datasets={})
    (p.work / 'bare.assembly.json').write_text(json.dumps(bare))
    codes = []
    for word, arguments in (('checking a vehicle', ('validate', p.work / 'headless.assembly.json')),
                            ('building a vehicle', ('run', p.work / 'headless.assembly.json')),
                            ('building a body alone', ('run', p.work / 'bare.assembly.json')),
                            ('a missing recipe', ('validate', p.work / 'none.assembly.json'))):
        code, printed = command(*arguments)
        codes.append(code)
        p.text(f'command line, {word}', printed)
    p.value('command line, exit codes', codes)
    near('command line: a body alone comes out unchanged', field('bare.grim'), BODY[[1, 4, 12, 23]], 1e-12)
    p.check('command line: a missing recipe is an error', codes[3] != 0)
    if (p.work / 'headless.grim').exists():         # main refuses every recipe that has a placement CSV
        near('command line: the built vehicle is exact', field('headless.grim') - BODY[[1, 4, 12, 23]], old_truth(), 1e-3)

# --- the Assembly tab -------------------------------------------------------
# Main has one page per kind of part; a later layout has one parts list. The steps
# use widgets that both have, and pick the one that exists where they differ.


def settle(done=lambda: True):
    """Let the tab finish its timers and worker threads. One may start another, hence twice."""
    for _ in range(2):
        p.pump(lambda: done() and panel._thread is None and not panel._geometry_preview_timer.isActive(),
               timeout=20, what='the Assembly tab')


def press_browse(button):
    """Press Browse…, a button of its own or, since UPD-096, a line in the list of a Choose… button."""
    if button.menu() is None:
        button.click()
    else:
        next(a for a in button.menu().actions() if a.text().startswith('Browse')).trigger()


def browse(picker, name):
    p.files.append(p.work / name)
    press_browse(picker.button)
    settle()


def choose(combo, data):
    combo.setCurrentIndex(combo.findData(data))
    settle()


def add_from_csv(kind, name):
    if kind == 'line' and hasattr(panel, 'use_line_points'):    # since UPD-118 lines are added in a window of their own
        def answer(dialog):
            dialog.csv.set_path(str(p.work / name))
            dialog.csv.editing_finished.emit()
            p.text(f'tab, window for {name}', dialog.check.text())
            dialog.accept()
            return dialog.result()

        p.on_dialog['LineDialog'] = answer
        panel.add_part_actions[kind].trigger()
        settle()
        return
    p.files.append(p.work / name)
    if hasattr(panel, 'add_part_actions'):
        panel.add_part_actions[kind].trigger()
    else:
        panel.vehicle_feature_controls[kind]['import'].click()
    settle()


def add_line(name, line, corners, response=None):
    """Since UPD-119 the only way to add a line: a CSV of its points, here in inches, and a 2-D file.

    Without a response the window has to find the one that is named like the CSV and lies beside it.
    """
    (p.work / f'{name}.csv').write_text('line,x,y,z\n' + ''.join(
        ','.join([line, *(repr(float(v)) for v in np.divide(corner, INCH))]) + '\n' for corner in corners))

    def answer(dialog):
        dialog.csv.set_path(str(p.work / f'{name}.csv'))
        dialog.csv.editing_finished.emit()
        if response is not None:
            dialog.pickers['response'].set_path(str(p.work / response))
            dialog.pickers['response'].editing_finished.emit()
        p.text(f'tab, window for {name}.csv', f"{dialog.check.text()} {pathlib.Path(dialog.pickers['response'].path()).name}")
        dialog.accept()
        return dialog.result()

    p.on_dialog['LineDialog'] = answer
    panel.add_part_actions['line'].trigger()
    settle()


def copy_rows(places, kind=None):
    """Rows with a name, position in inches, outward normal and roll reference, of all places or of those of one response."""
    return [','.join([key, *(repr(float(v)) for v in (*np.divide(at, INCH), *normal, *roll))])
            for key, (what, at, normal, roll) in places.items() if kind in (None, what)]


def add_copies(name, response, rows, columns='name,x,y,z,nx,ny,nz,roll_x,roll_y,roll_z'):
    """Since UPD-123 points are the copies of one 3-D part: its response and a CSV of the places."""
    (p.work / f'{name}_copies.csv').write_text('\n'.join([columns, *rows]) + '\n')

    def answer(dialog):
        dialog.pickers['response'].set_path(str(p.work / response))
        dialog.pickers['response'].editing_finished.emit()
        dialog.csv.set_path(str(p.work / f'{name}_copies.csv'))
        dialog.csv.editing_finished.emit()
        dialog.name_edit.setText(name)
        said.append(dialog.check.text())
        dialog.accept()
        said.append(dialog.problem.text())
        return dialog.result()

    said = []
    p.on_dialog['SolidDialog'] = answer
    panel.add_part_actions['piece'].trigger()
    settle()
    return ' '.join(filter(None, said))


def set_response(kind, name, file):
    """Press Browse in the table row of one response."""
    table = (panel.point_mapping if kind == 'point' else panel.line_mapping).table
    row = [table.item(r, 0).text() for r in range(table.rowCount())].index(name)
    buttons = [table.cellWidget(row, c) for c in range(table.columnCount())]
    p.files.append(p.work / file)
    press_browse(next(b for b in buttons if b is not None and b.text().startswith(('Browse', 'Choose'))))
    settle()


def cells(table):
    return [[table.item(r, c).text() if table.item(r, c) else '' for c in range(table.columnCount())]
            for r in range(table.rowCount())]


def advice():
    """What the tab says about a checked vehicle."""
    if hasattr(panel, 'validation_warning_text'):
        return panel.validation_warning_text.toPlainText()
    return panel.validation_warning_label.text() + '\n' + panel.record_notes_label.text()


def dataset_names():
    return [window.table.item(row, 0).text() for row in range(window.table.rowCount())]


def build(output, press=None):
    """Press the build button. Returns the field that arrives in the dataset table under this name."""
    name = output.removesuffix('.grim')
    if press is None:
        browse(panel.output_picker, output)
    failures.clear()
    (press or panel.build_button).click()
    settle(lambda: name in dataset_names() or failures)
    if failures:
        raise RuntimeError(failures[-1])
    return window.table.item(dataset_names().index(name), 0).data(Qt.UserRole).rcs / np.sqrt(4 * np.pi)


def start_vehicle(mesh='body.stl'):
    panel.clear_all()
    settle()
    browse(panel.base_picker, 'body.grim')
    if hasattr(panel, 'body_turn'):         # since UPD-129 a file has the axes of its mesh if nothing is entered
        panel.body_turn.setText('-90')
    if mesh:
        browse(panel.surface_picker, mesh)
        choose(panel.surface_units, 'meters')
    choose(panel.coordinate_units, 'inches')


def open_recipe(name):
    panel.clear_all()                       # opening over unsaved changes asks first
    settle()
    p.files.append(p.work / name)
    panel.load_recipe_button.click()
    settle()


with p.step('open the tab'):
    from PySide6.QtCore import Qt
    window = p.window()
    tabs = window.main_tabs
    tabs.setCurrentIndex(next(i for i in range(tabs.count()) if 'Assembly' in tabs.tabText(i)))
    p.pump()
    space, panel, failures = window.assembly_workspace, window.feature_assembly_panel, []
    panel.build_failed.connect(lambda message: failures.append(message))
    COPIES_FROM_POINTS = hasattr(panel, 'add_copies')       # since UPD-123
    LINES_FROM_POINTS = COPIES_FROM_POINTS or hasattr(panel, 'use_line_points') and not hasattr(panel, 'line_csv_picker')      # since UPD-119

with p.step('a vehicle built in the tab'):
    start_vehicle()
    p.check('choosing a mesh turns shadowing on', panel.shadow.isChecked())
    if COPIES_FROM_POINTS:
        for name in ('ball', 'wire'):
            p.text(f'tab, window for the copies of {name}', add_copies(name, f'{name}.grim', copy_rows(PLACES, name)))
    else:
        add_from_csv('point', 'points.csv')
    if LINES_FROM_POINTS:
        add_line('seam', 'joint', JOINT)
    else:
        add_from_csv('line', 'lines.csv')
        set_response('line', 'seam', 'seam.grim')
    if not COPIES_FROM_POINTS:
        for name in ('ball', 'wire'):
            set_response('point', name, f'{name}.grim')
    browse(panel.output_picker, 'vehicle.grim')
    panel.preview_button.click()
    settle()
    p.text('tab, status after checking', panel.status_label.text())
    p.text('tab, placement checks', '\n'.join(' | '.join(row) for row in cells(panel.validation_qa_table)))
    p.text('tab, advice', advice())
    groups = [space.scene_model.group(name) for name in space.scene_model.group_ids]
    p.text('tab, drawn groups', '\n'.join(f'{name}: {g.source_count} {g.kind}' for name, g in zip(space.scene_model.group_ids, groups)))
    p.value('tab, extent of the drawn groups, m', [g.bounds_m for g in groups])
    total = build('vehicle.grim')
    p.value('tab, total field', total)
    near('tab: the built vehicle is exact', total - BODY, vehicle_truth(), 1e-3)
    PARTS = next(name for name in ('vehicle_parts.grim', 'vehicle_features_only.grim') if (p.work / name).is_file())      # the new name and the old one
    near('tab: the features-only file is the total less the body', field(PARTS), total - BODY, 1e-9)

with p.step('response comparison'):
    page = space.response_comparison

    def drawn():
        p.pump(lambda: page._thread is None and page._pending is None, timeout=20, what='the comparison')
        return {line.get_label(): line for line in page.axes.get_lines()}

    for combo, value in ((page.frequency, 3.5), (page.elevation, 10.), (page.polarization, 'HH')):
        drawn()
        combo.setCurrentIndex(combo.findData(value))
    whole = next(line for label, line in drawn().items() if label in ('Coherent total', 'Whole vehicle'))
    p.value('comparison, plotted total, dBsm', whole.get_ydata())
    p.text('comparison, axis labels', f'{page.axes.get_xlabel()} | {page.axes.get_ylabel()}')
    p.check('comparison: the azimuths are those of the file', np.array_equal(whole.get_xdata(), AZ))
    near('comparison: the plotted total is exact', 10 ** (whole.get_ydata() / 20),
         np.sqrt(4 * np.pi) * np.abs(BODY + vehicle_truth())[:, 1, 1, 1], 1e-3)

with p.step('interference inspector'):
    page = space.interference_inspector

    def inspect():
        page.evaluate.click()
        p.pump(lambda: page._thread is None, timeout=20, what='the inspector')

    def preview_total():
        return float(re.search(r'Preview total: (\S+) m2', page.total.text())[1])

    inspect()
    p.value('inspector, features at the first look', len(cells(page.table)))
    for combo, value in ((page.frequency, 3.5), (page.azimuth, 135.), (page.elevation, 35.)):
        combo.setCurrentIndex(combo.findData(value))
    inspect()
    p.value('inspector, features at a second look', len(cells(page.table)))
    p.text('inspector, status at a second look', page.status.text())
    if not cells(page.table):
        # Main refuses a second look until the placements are checked again.
        panel.preview_button.click()
        settle()
        inspect()
    page.polarization.setCurrentIndex(page.polarization.findText('HH'))
    names = [row[1] for row in cells(page.table)]
    parts = np.array([vehicle_truth((name.split()[-1],), az=[135.], el=[35.], ghz=[3.5])[0, 0, 0, 1] for name in names])
    whole = BODY[13, 2, 1, 1] + parts.sum()
    rest = whole - parts
    interference = 8 * np.pi * (rest.conj() * parts).real
    truth = np.column_stack([np.abs(parts), np.degrees(np.angle(parts / rest)), interference,
                             4 * np.pi * np.abs(parts) ** 2 + interference, 8 * np.pi * (whole.conj() * parts).real])
    shown = np.array([[float(text) for text in row[4:]] for row in cells(page.table)])
    p.text('inspector, parts', '\n'.join(names))
    p.value('inspector, table', shown)
    for column, word in enumerate(('size', 'phase against the rest', 'interference', 'effect of leaving it out', 'change with gain')):
        near(f'inspector: {word}', shown[:, column], truth[:, column], 1e-2)
    near('inspector: total', preview_total(), 4 * np.pi * np.abs(whole) ** 2, 3e-3)
    page.table.item(0, 0).setCheckState(Qt.Unchecked)
    page.table.item(1, 2).setText('2')
    page.table.item(1, 3).setText('90')
    near('inspector: total with one part off and one doubled and turned', preview_total(),
         4 * np.pi * np.abs(whole - parts[0] - parts[1] + 2j * parts[1]) ** 2, 3e-3)

with p.step('a variant with a part off and fewer looks'):
    left = panel.spatial_feature_tree.findItems('left', Qt.MatchExactly | Qt.MatchRecursive)[0]
    left.setCheckState(2, Qt.Unchecked)
    settle()
    panel.study_fields['study_azimuths_deg'].setText('15, 45, 125')
    panel.study_fields['study_azimuths_deg'].editingFinished.emit()
    settle()
    variant = build('variant.grim')
    near('tab: a variant is exact', variant - BODY[[1, 4, 12]],
         vehicle_truth(('deck', 'antenna', 'joint'), az=[15., 45., 125.]), 1e-3)

with p.step('save the recipe and open it again'):
    p.files.append(p.work / 'variant.assembly.json')
    panel.save_recipe_as_button.click()
    settle()
    panel.clear_all()
    settle()
    p.check('clearing the vehicle empties the tab', not panel.base_picker.path() and not (
        panel.model.values.point_locations_csv if COPIES_FROM_POINTS else panel.point_csv_picker.path()))
    open_recipe('variant.assembly.json')
    near('tab: a reopened recipe builds the same field', build('reopened.grim'), variant, 1e-12)

with p.step('open a recipe saved by main'):
    open_recipe('old.assembly.json')
    p.text('tab, status after opening an old recipe', panel.status_label.text())
    total = build('old.grim')
    p.value('old recipe, total field', total)
    near('tab: a recipe saved by main builds what it asks for', total - BODY[[1, 4, 12, 23]], old_truth(), 1e-3)


def type_in(edits, values):
    for edit, value in zip(edits, values):
        edit.setText(repr(float(value)))


def add_by_hand(kind, fill):
    """Fill in the dialog that adds points or a line without a CSV."""
    def answer(dialog):
        fill(dialog)
        dialog.accept()
        return dialog.result()

    p.on_dialog['AddFeatureDialog'] = answer
    if hasattr(panel, 'add_part_actions'):
        panel.add_part_actions[f'{kind} by hand'].trigger()
    else:
        panel.vehicle_feature_controls[kind]['add'].click()
    settle()


def hand_truth(points, legs):
    view = looks(AZ, EL)
    places = [('ball', at, UP, (1, 0, 0)) for at in points]
    return np.stack([point_truth(view, f, places, behind_block)
                     + sum(seam_truth(view, f, a, b, UP, behind_block) for a, b in legs) for f in GHZ], 2)


with p.step('parts added by hand'):
    def rivets(dialog):
        dialog.name_edit.setText('rivets')
        dialog.response_edit.setText(str(p.work / 'ball.grim'))
        type_in(dialog.position_fields, np.divide((-.1, -.4, .1), INCH))
        dialog.count_spin.setValue(3)
        type_in(dialog.spacing_fields, np.divide((.06, .05, 0), INCH))

    def hatch(dialog):
        dialog.name_edit.setText('hatch')
        dialog.response_edit.setText(str(p.work / 'seam.grim'))
        for row, corner in enumerate(((-.1, -.2, .1), (.1, -.2, .1))):
            for column, value in enumerate(np.divide(corner, INCH)):
                dialog.vertices_table.item(row, column).setText(repr(float(value)))
        dialog._append_vertex([*np.divide((0, .1, .1), INCH).tolist(), *UP])
        dialog.close_loop.setChecked(True)

    start_vehicle()
    if COPIES_FROM_POINTS:
        add_copies('rivets', 'ball.grim', [','.join(map(repr, np.divide(np.add((-.1, -.4, .1), np.multiply(i, (.06, .05, 0))), INCH).tolist()))
                                           for i in range(3)], 'x,y,z')
    else:
        add_by_hand('point', rivets)
    corners = [(-.1, -.2, .1), (.1, -.2, .1), (0, .1, .1)]
    if LINES_FROM_POINTS:
        add_line('hatch', 'hatch', corners + corners[:1], 'seam.grim')
    else:
        add_by_hand('line', hatch)
    legs = list(zip(corners, corners[1:] + corners[:1]))
    row = [np.add((-.1, -.4, .1), np.multiply(i, (.06, .05, 0))) for i in range(3)]
    total = build('by_hand.grim')
    near('tab: a row of points and a closed line are exact', total - BODY, hand_truth(row, legs), 1e-3)

if COPIES_FROM_POINTS:
    with p.step('a changed CSV of copies'):
        # A circle in place of the first rivet, and the CSV is read again.
        turn = 2 * np.pi * np.arange(5) / 5
        circle = row[0] + 1.5 * INCH * np.column_stack([np.cos(turn), np.sin(turn), 0 * turn])
        places = [*circle, *row[1:]]
        (p.work / 'rivets_copies.csv').write_text('x,y,z\n' + ''.join(','.join(map(repr, np.divide(at, INCH).tolist())) + '\n' for at in places))
        panel.show_part('point', 'rivets')
        panel._update_workflow_readiness()
        controls = panel.vehicle_feature_controls['point']
        p.text('tab, a changed CSV of copies', f"{controls['notice'].text()} {controls['fix'].text()}")
        controls['fix'].click()
        settle()
        near('tab: the copies of a changed CSV are exact', build('edited.grim') - BODY, hand_truth(places, legs), 1e-3)

with p.step('placement editor') if not COPIES_FROM_POINTS else contextlib.suppress(StopIteration):
    if COPIES_FROM_POINTS:
        raise StopIteration             # there is no editor any more: copies change with their CSV
    panel.point_edit_button.click()
    editor = panel._placement_editors['point']
    editor.table.selectRow(0)
    p.inputs.extend([5, 1.5])                               # points, radius in inches
    editor.buttons['Point circle…'].click()
    drawn_circle = [np.array(line[2:5], float) for line in editor.rows()[:5]]
    editor.table.item(0, 4).setText(repr(.1005 / INCH))     # half a millimeter off, with a crooked normal
    editor.table.item(0, 6).setText('.2')
    editor.table.selectRow(0)
    editor.buttons['Snap + normals'].click()
    p.pump(lambda: editor._thread is None, timeout=20, what='the placement editor')
    p.text('placement editor, status after snapping', editor.status.text())
    p.value('placement editor, position and normal after snapping', np.array(editor.rows()[0][2:8], float))
    editor.table.selectRow(6)
    editor.buttons['Delete'].click()
    editor.buttons['Undo'].click()
    p.check('placement editor: undo brings a deleted row back', len(editor.rows()) == 7)
    from PySide6.QtWidgets import QDialogButtonBox
    editor.dialog_buttons.button(QDialogButtonBox.Save).click()
    settle()
    forgotten = panel.point_mapping.missing_ids()           # main asks for the response again
    p.text('placement editor, responses to choose again', ', '.join(forgotten))
    for name in forgotten:
        set_response('point', name, 'ball.grim')
    turn = 2 * np.pi * np.arange(5) / 5
    circle = row[0] + 1.5 * INCH * np.column_stack([np.cos(turn), np.sin(turn), 0 * turn])
    near('placement editor: the circle is where it should be', np.multiply(drawn_circle, INCH), circle, 1e-12)
    near('tab: points on an edited circle are exact', build('edited.grim') - BODY, hand_truth([*circle, *row[1:]], legs), 1e-3)

with p.step('a point off the skin in the tab'):
    off = ('ball', (.05, -.1, .103), UP, (0, 1, 0))
    write_points('off.csv', {'part': off})
    start_vehicle()
    if COPIES_FROM_POINTS:
        p.text('tab, window for a point off the skin', add_copies('ball', 'ball.grim', copy_rows({'part': off})))
    else:
        add_from_csv('point', 'off.csv')
        set_response('point', 'ball', 'ball.grim')
    browse(panel.output_picker, 'off.grim')
    panel.preview_button.click()
    settle()
    said = panel.status_label.text()
    if hasattr(panel, 'surface_offsets'):       # since UPD-118 told as soon as the CSV is read, before any check
        said = panel.next_step_label.text()
        p.check('tab: a vehicle with a floating point is not built', not panel.build_button.isEnabled())
    p.text('tab, status for a point off the skin', said)
    p.check('tab: a point 3 mm off the skin is refused', 'off the skin' in said or 'above the surface' in said)
    panel.skin_tol.setValue(.2)
    panel.phase_tol.setValue(60.)
    settle()
    near('tab: wider tolerances let it through where it stands', build('off.grim') - BODY,
         np.stack([point_truth(looks(AZ, EL), f, [off], behind_block) for f in GHZ], 2), 1e-3)

if expand_wing_sections:
    with p.step('a mirrored wing in the tab'):
        start_vehicle(mesh=None)
        p.files.append([p.work / 'rod.geo'])
        ends = [np.divide(ROD[key], INCH) for key in ('root', 'tip')]
        if hasattr(panel, 'wing_page'):
            panel.add_part_actions['wing'].trigger()
            page = panel.wing_page
            for column, end in enumerate(ends, 1):
                page.table.item(0, column).setText(', '.join(repr(float(v)) for v in end))
            choose(page.geometry_units, 'meters')
            page.mirror.setChecked(True)
            settle()
            total = build('wing.grim')
        else:
            next(a for a in panel.more_tools_button.menu().actions() if a.text().startswith('Wing')).trigger()
            panel.wing_add_button.click()
            for column, value in enumerate(np.concatenate(ends), 1):
                panel.wing_table.item(0, column).setText(repr(float(value)))
            choose(panel.wing_geometry_units, 'meters')
            panel.wing_mirror.setChecked(True)
            browse(panel.wing_output_picker, 'wing.grim')
            total = build('wing.grim', press=panel.wing_build_button)
            p.text('tab, wing messages', panel.wing_result_label.text())
        p.value('tab, total field with a mirrored wing', total)
        near('tab: a mirrored rod wing is exact', total - BODY,
             np.stack([sum(rod_truth(looks(AZ, EL), f, side=side) for side in (1, -1)) for f in GHZ], 2), 1e-3)

# --- the tree that adds whole responses --------------------------------------
# Response files are dropped on a root. Each one is added as a field or as a power.
MODES = {'field': 'Set Add Mode: Pre-aligned coherent field', 'power': 'Set Add Mode: Incoherent power'}


def body_field(az=AZ, el=EL, pols=POLS):
    return point_targets(az, el, GHZ, pols)


def pod_field(az=AZ, el=EL, pols=POLS):
    """The same targets, weaker and .4 m further along +z: one known phase at each elevation and frequency."""
    path = 2 * wavenumber(GHZ) * .4 * np.sin(np.radians(el))[:, None]
    return .6 * np.exp(1j * path)[None, :, :, None] * body_field(az, el, pols)


def rain_power(az=AZ, el=EL):
    """A power that is linear along each axis, so that reading between samples is exact."""
    return (1 + np.add(az, 200) / 90)[:, None, None, None] * (2 + np.divide(el, 50))[:, None, None] * GHZ[:, None] * np.ones(3)


def response_file(name, samples, az=AZ, el=EL, pols=POLS, **extra):
    """Save a complex field, or a power without phase."""
    kind = 'rcs' if np.iscomplexobj(samples) else 'rcs_power'
    RcsGrid(az, el, GHZ, list(pols), **{kind: samples}, units=SIGMA_3D, extra=extra).save(name)


def drop(item, names):
    """Drop response files on a node, as from the file explorer. They also open in the dataset table."""
    files = QMimeData()
    files.setUrls([QUrl.fromLocalFile(str(p.work / name)) for name in names])
    spot = QPointF(tree.viewport().mapTo(tree, tree.visualItemRect(item).center()))
    rows = window.table.rowCount() + len(names)
    tree.dropEvent(QDropEvent(spot, Qt.CopyAction, files, Qt.LeftButton, Qt.NoModifier))
    p.pump(lambda: window.table.rowCount() == rows, timeout=20, what='dropped files')


def pick(item, words):
    """Pick a line of the node's context menu."""
    class Menu(QMenu):                              # exec cannot be replaced on QMenu itself
        def exec(self, *place):
            return next(line for line in self.actions() if line.text().startswith(words) and line.isEnabled())

    assembly_tree.QMenu = Menu
    tree._on_context_menu(tree.visualItemRect(item).center())


def new_node(button, name):
    """Press + Root or + Branch and type a name."""
    button.click()
    p.pump()
    editor = tree.findChild(QLineEdit)
    editor.setText(name)
    QTest.keyClick(editor, Qt.Key_Return)
    p.pump()
    return tree.findItems(name, Qt.MatchExactly | Qt.MatchRecursive)[0]


def fill(item, parts):
    """Drop files on a node and set how each is added. parts maps a file name to field or power."""
    before = item.childCount()
    drop(item, parts)
    for i, mode in enumerate(parts.values(), before):
        pick(item.child(i), MODES[mode])
    return item


def combine(item, alignment='Strict'):
    """Press Build Platform. Returns the result and the notes shown, or None and the reason it was refused."""
    def answer(dialog):
        next(b for b in dialog.findChildren(QRadioButton) if b.text().startswith(alignment)).setChecked(True)
        return QDialog.Accepted

    p.on_dialog['BuildDialog'] = answer
    rows, printed, shown = window.table.rowCount(), io.StringIO(), []
    window.status.messageChanged.connect(shown.append)
    tree.setCurrentItem(item)
    with contextlib.redirect_stdout(printed):
        tree_panel.btn_build.click()
        p.pump(lambda: tree_panel._build_thread is None, timeout=20, what='the tree')
    window.status.messageChanged.disconnect(shown.append)
    if window.table.rowCount() == rows:
        # Main prints the reason to the console and shows nothing in the window.
        refusals.append('console' if printed.getvalue() else 'window')
        return None, printed.getvalue() or '\n'.join(text for text in shown if text.startswith('Build failed'))
    notes = [box for box in tree_panel.findChildren(QMessageBox) if box.isVisible()]
    for box in notes:
        box.close()
    return window.table.item(rows, 0).data(Qt.UserRole), '\n'.join(box.text() for box in notes)


def try_parts(name, parts, alignment='Strict'):
    """Combine files under a new root and record the notes."""
    result, notes = combine(fill(new_node(tree_panel.btn_add_root, name), parts), alignment)
    p.text(f'tree, {name}, notes', without_digests(notes))
    return result


with p.step('tree: fields and powers'):
    from GRIM_Backend.assembly import tree as assembly_tree
    from GRIM_Backend.datasets.transforms import translate_phase_center
    from PySide6.QtCore import QMimeData, QPointF, QUrl
    from PySide6.QtGui import QDropEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog, QLineEdit, QMenu, QMessageBox, QRadioButton
    tree_panel, refusals = space.assembly_tree_panel, []
    tree = tree_panel.tree
    space.btn_preview_layers.click()                    # opens the window that holds the tree
    p.pump()
    A, B, R = body_field(), pod_field(), rain_power()
    response_file('hull.grim', A)
    response_file('pod.grim', B)
    response_file('rain.grim', R)
    result = try_parts('two fields', {'hull.grim': 'field', 'pod.grim': 'field'})
    p.value('tree, sum of two fields', result.rcs)
    near('tree: fields add with their phases', result.rcs, A + B, 1e-6)
    result = try_parts('two powers', {'hull.grim': 'power', 'pod.grim': 'power'})
    near('tree: powers add without phases', result.power, abs(A) ** 2 + abs(B) ** 2, 1e-6)
    p.check('tree: a sum of powers has no phase', np.isnan(result.phase).all())
    result = try_parts('fields and a power', {'hull.grim': 'field', 'pod.grim': 'field', 'rain.grim': 'power'})
    p.value('tree, power of two fields and a power', result.power)
    near('tree: a power adds to the size of the field sum', result.power, abs(A + B) ** 2 + R, 1e-6)
    root = fill(new_node(tree_panel.btn_add_root, 'wet pod on a hull'), {'hull.grim': 'field'})
    tree.setCurrentItem(root)
    fill(new_node(tree_panel.btn_add_branch, 'wet pod'), {'pod.grim': 'field', 'rain.grim': 'power'})
    result, notes = combine(root)
    p.text('tree, wet pod on a hull, history', result.history)
    near('tree: a branch without phase is added as a power', result.power, abs(A) ** 2 + abs(B) ** 2 + R, 1e-6)
    # Recorded, not judged: main adds a branch with a single field in it as a power, without a note.
    tree.findItems('rain', Qt.MatchExactly | Qt.MatchRecursive)[-1].setCheckState(2, Qt.Unchecked)
    result, notes = combine(root)
    p.value('tree, power of a field and a branch with one field', result.power)
    p.text('tree, a field and a branch with one field, history', result.history)

with p.step('tree: a part turned and moved'):
    turned = RcsGrid.load('hull.grim').shift_azimuth(90.).wrap_azimuth('0_360')
    translate_phase_center(turned, x_m=-.35, y_m=.2, z_m=-.1).save('moved.grim')
    result = try_parts('a part turned and moved', {'hull.grim': 'field', 'moved.grim': 'field'})
    d, k = looks(AZ, EL)[0], wavenumber(GHZ)
    path = d @ [.2, .35, .1]                            # .35 m to the nose, .2 m to the right, .1 m up
    near('tree: a part turned by 90 deg and moved is exact', result.rcs,
         A + np.roll(A, 9, 0) * np.exp(2j * k * path[..., None])[..., None], 1e-6)

with p.step('tree: alignment'):
    fine_az, fine_el, swapped = np.arange(5., 185., 5.), np.array([10., 20., 35.]), ('HH', 'VV')
    response_file('fine.grim', pod_field(fine_az, fine_el, swapped), fine_az, fine_el, swapped)
    parts = {'hull.grim': 'field', 'fine.grim': 'field'}
    for alignment in ('Strict', 'Interpolate'):
        p.check(f'tree: {alignment} refuses fields on other samples', try_parts(f'other samples, {alignment}', parts, alignment) is None)
    result = try_parts('other samples, Intersect', parts, 'Intersect')
    p.value('tree, sum at the shared samples', result.rcs)
    p.check('tree: Intersect keeps the shared samples', np.array_equal(result.azimuths, AZ[:18])
            and np.array_equal(result.elevations, EL[1:]) and sorted(result.polarizations) == ['HH', 'VV'])
    near('tree: Intersect adds the matching samples', result.rcs, (A + B)[:18, 1:][..., [POLS.index(q) for q in result.polarizations]], 1e-6)
    coarse_az, coarse_el = np.arange(0., 361., 24.), np.array([-30., 40.])
    response_file('coarse.grim', rain_power(coarse_az, coarse_el), coarse_az, coarse_el)
    result = try_parts('powers, Interpolate', {'rain.grim': 'power', 'coarse.grim': 'power'}, 'Interpolate')
    p.value('tree, sum of powers read between samples', result.power)
    near('tree: Interpolate is exact for a linear power', result.power, 2 * R, 1e-6)
    # The next two are recorded, not judged: main fills the hole, and keeps half of the turn.
    holed = coarse_az[(coarse_az < 100) | (coarse_az > 260)]
    response_file('holed.grim', rain_power(holed, coarse_el), holed, coarse_el)
    result = try_parts('a sweep with a hole, Interpolate', {'rain.grim': 'power', 'holed.grim': 'power'}, 'Interpolate')
    p.value('tree, azimuths kept beside a sweep with a hole', result.azimuths)
    signed = np.arange(-175., 180., 10.)
    response_file('signed.grim', pod_field(signed), signed)
    result = try_parts('0 to 360 beside -180 to 180, Intersect', {'hull.grim': 'field', 'signed.grim': 'field'}, 'Intersect')
    p.value('tree, azimuths kept beside a sweep from -180 to 180', result.azimuths)
    near('tree: a sweep from -180 to 180 adds at the right looks', result.rcs, (A + B)[np.isin(AZ, result.azimuths)], 1e-6)

with p.step('tree: labels and conventions'):
    response_file('hv.grim', B, pols=('VV', 'HH', 'HV'))
    result = try_parts('HV beside VH, Intersect', {'hull.grim': 'field', 'hv.grim': 'field'}, 'Intersect')
    near('tree: HV and VH are one channel', result.rcs, A + B, 1e-6)
    for name, extra in (('time plus', dict(time_convention='exp(+jwt)')), ('time minus', dict(time_convention='exp(-jwt)')),
                        ('origin at the nose', dict(phase_reference='nose', time_convention='exp(+jwt)')),
                        ('V up', dict(polarization_basis='grim_conic_spherical_vh_v1')), ('V down', dict(polarization_basis='radar earth-frame V/H'))):
        response_file(f'{name}.grim', B, **extra)
    p.check('tree: fields with opposite time conventions are refused',
            try_parts('opposite time conventions', {'time plus.grim': 'field', 'time minus.grim': 'field'}) is None)
    near('tree: parts with other phase origins add as they are',
         try_parts('other phase origins', {'time plus.grim': 'field', 'origin at the nose.grim': 'field'}).rcs, 2 * B, 1e-6)
    result = try_parts('opposite V directions', {'V down.grim': 'field', 'V up.grim': 'field'})
    p.value('tree, sum of fields with opposite V directions', result.rcs)
    near('tree: the V direction does not change VV and HH', result.rcs[..., :2], 2 * B[..., :2], 1e-6)

with p.step('tree: whole vehicles'):
    result = try_parts('body and parts', {'body.grim': 'field', PARTS: 'field'})
    near('tree: a body and its parts give the vehicle', result.rcs, field('vehicle.grim') * np.sqrt(4 * np.pi), 1e-6)
    # A GHOST body without cross-pol, whose zeros are stored as +0 or as -0.
    for sign, word in ((1, 'plus'), (-1, 'minus')):
        raw = np.concatenate([BODY[..., :2], np.zeros((*BODY.shape[:3], 1))], -1)
        real = raw.real * [1, 1, sign]
        body_file(f'{word}.grim', scale=np.array([1, 1, 0]), **GHOST_FIELD, rcs_amp_real=real, rcs_amp_imag=raw.imag)
        place(f'{word}_vehicle.grim', base_grim=f'{word}.grim', **POINTS)
    for name, parts in (('two vehicles with one body', ('vehicle.grim', 'variant.grim')), ('a vehicle and its own body', ('plus_vehicle.grim', 'plus.grim')),
                        ('the same parts twice', ('vehicle.grim', PARTS))):
        p.check(f'tree: {name} is refused', try_parts(name, dict.fromkeys(parts, 'field'), 'Intersect') is None)
    # Recorded, not judged: main lets the same body in twice when its zeros are negative.
    p.value('tree, a vehicle and its own body with negative zeros is accepted',
            try_parts('a body with negative zeros', dict.fromkeys(('minus_vehicle.grim', 'minus.grim'), 'field')) is not None)
    p.text('tree, where a refused build says why', ', '.join(sorted(set(refusals))))

with p.step('tree: leave out, copy, save and open'):
    root = tree.findItems('fields and a power', Qt.MatchExactly)[0]
    pick(root, 'Duplicate')
    copy = tree.findItems('fields and a power Copy', Qt.MatchExactly)[0]
    copy.child(1).setCheckState(2, Qt.Unchecked)
    near('tree: a part without Use is left out', combine(copy)[0].power, abs(A) ** 2 + R, 1e-6)
    near('tree: the original of a copy is unchanged', combine(root)[0].power, abs(A + B) ** 2 + R, 1e-6)

    def outline(item, depth=0):
        yield '  ' * depth + ' | '.join([item.text(0), item.text(1), str(item.checkState(2).name)])
        for i in range(item.childCount()):
            yield from outline(item.child(i), depth + 1)

    def outlines():
        """Every response in the tree. The tree also lists the parts drawn in 3-D, which are not saved."""
        roots = [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]
        return '\n'.join(line for root in roots if assembly_tree._preview_key(root) is None for line in outline(root))

    before = outlines()
    p.text('tree, all nodes', before)
    p.files.append(p.work / 'vehicle.asy')
    tree_panel.btn_save.click()
    tree.clear()
    p.files.append(p.work / 'vehicle.asy')
    tree_panel.btn_load.click()
    p.pump()
    p.check('tree: a saved tree opens with the same nodes', outlines() == before)
    near('tree: a saved tree builds the same power', combine(tree.findItems('fields and a power Copy', Qt.MatchExactly)[0])[0].power, abs(A) ** 2 + R, 1e-6)
    (p.work / 'broken.asy').write_text((p.work / 'vehicle.asy').read_text().replace('"version": 5', '"version": 99'))
    p.files.append(p.work / 'broken.asy')
    tree_panel.btn_load.click()
    p.pump()
    p.check('tree: a file that cannot be read leaves the tree alone', outlines() == before)

    # The layout of a tree saved by main, version 5. A response is stored as a whole .grim file.
    def leaf(name, **more):
        data = base64.b64encode((p.work / f'{name}.grim').read_bytes()).decode()
        return {**dict(name=name, type='leaf', included=True, visible=True, mode='coh', dataset=name, children=[], data=data), **more}

    aft = dict(name='aft', type='branch', included=True, visible=True, mode='coh', children=[leaf('pod'), leaf('hull', included=False)])
    old = dict(name='old', type='root', included=True, visible=True, children=[leaf('hull'), leaf('rain', mode='incoh'), aft])
    (p.work / 'old.asy').write_text(json.dumps(dict(version=5, tree=[old])))
    p.files.append(p.work / 'old.asy')
    tree_panel.btn_load.click()
    p.pump()
    near('tree: a tree saved by main builds what it asks for', combine(tree.findItems('old', Qt.MatchExactly)[0])[0].power, abs(A + B) ** 2 + R, 1e-6)

p.finish()
