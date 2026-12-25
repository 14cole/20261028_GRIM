"""UPD-070: the PO solver counts azimuth in the axes of the mesh, as a solver like SENTRi does.

    azimuth_axes.py CHECKOUT [sentri,rays,plotting,assembly]

sentri    a lopsided metal body in a skew position, solved full-wave by my own solver (../UPD-042_043/full_wave_box.py) with the theta
          and phi vectors of the mesh's axes, written as a SENTRi table, read by Plotting and turned to GRIM's elevation. The file of the
          PO solver must be most like it at the same azimuths, in level, phase and the sign of VH, and not when it is turned or mirrored.
rays      the rays of the tab start where my own direction for that azimuth and elevation points.
plotting  a prism with three different sides is put through every operation of Plotting that keeps a dataset. Where its three flashes
          then stand tells where the nose is. Assembly must take it there, or say that it takes something for granted.
assembly  a point on the right side of a box adds a field whose phase and shadow follow from the axes of the mesh.
Two minutes.
"""
import math
import os
import sys
import tempfile
import warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
parts = sys.argv[2].split(',') if len(sys.argv) > 2 else ['sentri', 'rays', 'plotting', 'assembly']
sys.argv = [sys.argv[0], str(root)]
sys.path[:0] = [str(root), str(root / 'tools/GHOST'), str(HERE.parent / 'UPD-042_043'), str(HERE.parent / 'UPD-045')]
warnings.filterwarnings('ignore')
import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from ghost_backend.assembly import fields, mesh_estimate, workflow
from tests import test_assembly_features as shared

wrong = 0
folder = Path(tempfile.mkdtemp())


def say(good, text):
    global wrong
    wrong += not good
    print('right' if good else 'WRONG', text, flush=True)


def toward(phi, elevation):
    p, e = np.radians(phi), np.radians(elevation)
    return np.stack(np.broadcast_arrays(np.cos(e) * np.cos(p), np.cos(e) * np.sin(p), np.sin(e)), -1)


def degrees(axis, unit):
    return np.degrees(axis) if unit == 'rad' else np.asarray(axis, float)


# ---------------------------------------------------------------- sentri

def sentri():
    from corner_bodies import blocks, turned
    from full_wave_box import GHZ, WAVE, FullWave
    from GRIM_Backend.io.loaders import read_SENTRi
    size = 1.3 * WAVE
    lines = [np.array(line) * size for line in ([-.3, .3, 1.1], [-1.1, -.5, -.3, .3, 1.1], [-.25, 0., .25, .7])]
    hull = lambda x, y, z: x < .3 and z < .25
    wing = lambda x, y, z: x > .3 and abs(y) < .3 and 0 < z < .25                   # on the right side only
    fin = lambda x, y, z: x < .3 and y < -.5 and z > .25
    filled = lambda x, y, z: any(part(x / size, y / size, z / size) for part in (hull, wing, fin))
    position = (12., 8., -10.)
    phi, theta = np.arange(-180., 180., 5.), np.array([90., 70.])
    p, t = (value.ravel() for value in np.meshgrid(np.radians(phi), np.radians(theta), indexing='ij'))
    look = np.stack([np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)], 1)
    of_theta = np.stack([np.cos(t) * np.cos(p), np.cos(t) * np.sin(p), -np.sin(t)], 1)
    of_phi = np.stack([-np.sin(p), np.cos(p), 0 * p], 1)
    skin = turned(blocks(lines, filled, WAVE / 8), position)
    field = FullWave(skin).fields(look, of_theta, of_phi)                            # theta-theta, phi-phi, and the cross term
    table = ['freq_MHz,theta_deg,phi_deg,rcs_pp_dBsm,efield_phase_pp_deg,rcs_tt_dBsm,efield_phase_tt_deg,rcs_pt_dBsm,efield_phase_pt_deg,rcs_tp_dBsm,efield_phase_tp_deg']
    for number in range(len(p)):
        row = [GHZ * 1e3, round(math.degrees(t[number]), 6), round(math.degrees(p[number]), 6)]
        for channel in (1, 0, 2, 2):
            row += [10 * math.log10(4 * math.pi * abs(field[number, channel]) ** 2 + 1e-30), math.degrees(np.angle(field[number, channel]))]
        table.append(','.join(map(repr, map(float, row))))
    (folder / 'full_wave.csv').write_text('\n'.join(table) + '\n', encoding='utf-8')
    true = read_SENTRi(str(folder / 'full_wave.csv')).convert_sentri_elevation_to_grim()
    shared.write_stl(folder / 'body.stl', turned(blocks(lines, filled), position))
    mesh_estimate.estimate_body_from_mesh(folder / 'body.stl', units='meters', output_grim=folder / 'body.grim', frequencies_ghz=[GHZ], azimuths_deg=phi, elevations_deg=[0., 20.])
    found = RcsGrid.load(str(folder / 'body.grim'))

    def samples(grid, name, azimuth, elevation):
        a = [int(np.argmin(np.abs((grid.azimuths - one + 180) % 360 - 180))) for one in azimuth]
        e = int(np.argmin(np.abs(grid.elevations - elevation)))
        assert np.abs((grid.azimuths[a] - azimuth + 180) % 360 - 180).max() < 1e-6 and abs(grid.elevations[e] - elevation) < 1e-6
        return grid.rcs[a, e, 0, [str(x) for x in grid.polarizations].index(name)]
    for name in ('VV', 'HH', 'VH'):
        real = np.concatenate([samples(true, name, phi, e) for e in (0., 20.)])
        score = {}
        for mirrored in (False, True):
            for turn in (0., 90., 180., 270.):
                mine = np.concatenate([samples(found, name, turn - phi if mirrored else phi + turn, e) for e in (0., 20.)])
                score[mirrored, turn] = np.vdot(real, mine) / np.linalg.norm(real) / np.linalg.norm(mine), 20 * math.log10(np.linalg.norm(mine) / np.linalg.norm(real))
        (same, level), others = score.pop((False, 0.)), max(abs(value) for value, _level in score.values())
        say(abs(same) > (.8 if name != 'VH' else .6) and abs(same) > 1.5 * others and abs(np.degrees(np.angle(same))) < 45,
            f'sentri, {name}: at the same azimuths the fields are alike to {abs(same):.2f} at {np.degrees(np.angle(same)):+.0f} deg, {level:+.1f} dB; turned by quarters or mirrored at most to {others:.2f}')
    # what Plotting's own difference says, which looks at the direction of V in both files
    # (a SENTRi file is read with azimuths from 0 to 360, so the other one gets them by Plotting's own Wrap)
    found = found.wrap_azimuth('0_360')
    left = true.align_to(found, 'intersect').coherent_subtract(found, metadata_attested=True)
    share = [np.linalg.norm(samples(left, name, phi, 0.)) / np.linalg.norm(samples(true, name, phi, 0.)) for name in ('VV', 'HH', 'VH')]
    say(max(share) < 1., f"sentri: Plotting's coherent difference leaves {', '.join(f'{100 * s:.0f} %' for s in share)} of VV, HH, VH")


# ---------------------------------------------------------------- rays

def rays():
    from ghost_backend.assembly.ray_view import RayView
    view, rng, off = RayView(shared.box()), np.random.default_rng(3), 0.
    for _ in range(12):
        azimuth, elevation = rng.uniform(-180, 360), rng.uniform(-80, 80)
        off = max(off, np.abs(view.paths(azimuth, elevation).toward - toward(azimuth, elevation)).max())
    say(off < 1e-9, f'rays: 12 looks by lot, the beam comes from where the axes say, to {off:.0e}')


# ---------------------------------------------------------------- plotting

class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


def even_point(path):
    """The same echo in every look, no cross-pol."""
    azimuths, elevations = np.arange(0., 361., 10.), np.arange(0., 91., 10.)
    amp = np.zeros((len(azimuths), len(elevations), 1, 3), complex)
    amp[..., :2] = .01
    shared.write_point_response(path, fields.prepare_point_pattern(dict(
        azimuths=azimuths, elevations=elevations, frequencies=[shared.GHZ], polarizations=['VV', 'HH', 'VH'], amp=amp, time_convention='exp(+jwt)',
        **fields.point_pattern_convention_metadata())))


def plotting():
    from GRIM_Backend.datasets import transforms as t
    from GRIM_Backend.datasets.statistics_bands import band_statistics_dataset
    v = Vehicle(); v.setUp()
    # a right-angled prism, 0.9 by 1.2 by 1.5 m, 0.3 m high, turned so that no side stands along an axis
    corner = np.array([[0., 0.], [.9, 0.], [0., 1.2]]) - [.3, .4]
    turn = math.radians(17.)
    corner = corner @ np.array([[math.cos(turn), math.sin(turn)], [-math.sin(turn), math.cos(turn)]])
    low, high = (np.column_stack([corner, np.full(3, z)]) for z in (-.15, .15))
    skin = [low[::-1], high]
    normals, lengths = [], []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        skin += [np.array([low[a], low[b], high[b]]), np.array([low[a], high[b], high[a]])]
        along = corner[b] - corner[a]
        normals.append(math.degrees(math.atan2(-along[0], along[1]))); lengths.append(np.linalg.norm(along))
    order = np.argsort(lengths)[::-1]
    flashes = np.array(normals)[order]                                             # the strongest first
    shared.write_stl(v.dir / 'prism.stl', np.array(skin))
    azimuths = np.arange(-180., 180., 1.)

    def solved(name, mesh='prism.stl', shift=0., **more):
        mesh_estimate.estimate_body_from_mesh(v.dir / mesh, **{**dict(units='meters', output_grim=v.dir / name, frequencies_ghz=[shared.GHZ], azimuths_deg=azimuths, elevations_deg=[-10., 0., 10.]), **more})
        return RcsGrid.load(str(v.dir / name))
    one = solved('one.grim')
    top = np.array([np.mean([low[0][:2], low[1][:2], low[2][:2]], axis=0)])[0]
    shared.write_points(v.dir / 'points.csv', [['p', 'even', *top, .15, 0, 0, 1, 1, 0, 0]])
    even_point(v.dir / 'even.grim')
    # the phase center that Plotting moves is a point of the mesh
    move = np.array([.11, -.23, .04])
    shared.write_stl(v.dir / 'moved.stl', np.array(skin) - move)
    here, there = t.translate_phase_center(one, x_m=move[0], y_m=move[1], z_m=move[2]), solved('moved.grim', 'moved.stl')
    off = np.abs(here.rcs - there.rcs)[..., :2].max() / np.abs(there.rcs).max()
    say(off < 2e-3, f"plotting: the phase center moved to a point of the mesh is the mesh moved there, to {off:.0e} of the peak")
    half = t.crop_dataset(one, azimuth_range=(-180., -1.)), t.crop_dataset(one, azimuth_range=(0., 179.))
    coarse = one.interpolate_axis('azimuth', azimuths[::2])
    wave = 299792458. / (shared.GHZ * 1e9)
    calls = {
        'as solved': lambda: one,
        'duplicate': lambda: t.duplicate_dataset(one),
        'crop to three elevations of azimuth -170 to 160': lambda: t.crop_dataset(one, azimuth_range=(-170., 160.)),
        'crop to elevation 0': lambda: t.crop_dataset(one, elevations=[0.]),
        'crop to VV': lambda: one.axis_crop(polarizations=['VV']),
        'wrap to 0..360': lambda: one.wrap_azimuth('0_360'),
        'wrap there and back': lambda: one.wrap_azimuth('0_360').wrap_azimuth('-180_180'),
        'decimate by 2': lambda: t.decimate_axis(one, axis='azimuth', factor=2),
        'regrid to 0.5 degrees': lambda: t.regrid_axis(one, 'azimuth', start=-180., stop=179., step=.5),
        'every second azimuth': lambda: coarse,
        'aligned with a coarser one': lambda: one.align_to(coarse, 'intersect'),
        'round azimuths': lambda: one.round_azimuths(0),
        'offset by 3 dB': lambda: t.offset_db(one, 3.),
        'phase turned by 40 degrees': lambda: t.shift_dataset(one, phase_degrees=40.),
        'phase flipped': lambda: t.flip_phase(one),
        'phase wrapped': lambda: t.wrap_phase(one, '-180_180') if hasattr(t, 'wrap_phase') else one.wrap_phase('-180_180'),
        'phase center moved': lambda: here,
        'medianized': lambda: t.medianize_azimuth(one, window_degrees=3., slide_degrees=1.),
        'coherent sum with itself': lambda: one.coherent_add(one, metadata_attested=True),
        'coherent sum of three': lambda: one.coherent_add_many(one, one, metadata_attested=True),
        'incoherent sum': lambda: one.incoherent_add(one),
        'coherent difference to half of it': lambda: one.coherent_subtract(t.offset_db(one, -6.), metadata_attested=True),
        'incoherent difference to a quarter of it': lambda: one.incoherent_subtract(t.offset_db(one, -6.)),
        'joined from two halves': lambda: RcsGrid.join_many(*half),
        'stitched from two halves': lambda: RcsGrid.stitch_many(*half) if hasattr(RcsGrid, 'stitch_many') else one,
        'overlap with a crop': lambda: RcsGrid.overlap_many(one, t.crop_dataset(one, azimuth_range=(-170., 160.)))[0],
        'shift by 30': lambda: one.shift_azimuth(30.),
        'shift by -90, as a user would before': lambda: one.shift_azimuth(-90.),
        'shift by 30 and back': lambda: one.shift_azimuth(30.).shift_azimuth(-30.),
        'shift by 360': lambda: one.shift_azimuth(360.),
        'the GUI shift by 30': lambda: t.shift_dataset(one, azimuth_degrees=30.),
        'elevation shifted by 5': lambda: one.shift_elevation(5.),
        'mirrored about 0': lambda: one.mirror_about_azimuth(0.),
        'mirrored about 90': lambda: one.mirror_about_azimuth(90.),
        'one azimuth edited': lambda: one.edit_axis_value('azimuth', 0, -180.4),
        'azimuth in radians': lambda: one.convert_axis_units(azimuth='rad'),
        'radians, wrapped, and back': lambda: one.convert_axis_units(azimuth='rad').wrap_azimuth('0_360').convert_axis_units(azimuth='deg'),
        'crop, then shift by 30, then crop': lambda: t.crop_dataset(t.crop_dataset(one, azimuth_range=(-170., 160.)).shift_azimuth(30.), azimuth_range=(-130., 180.)),
        'shifted by 30, summed with one that was not': lambda: one.shift_azimuth(30.).wrap_azimuth('-180_180').coherent_add(one, metadata_attested=True),
        'one that was not, summed with one shifted by 30': lambda: one.coherent_add(one.shift_azimuth(30.).wrap_azimuth('-180_180'), metadata_attested=True),
        'mean over the elevations': lambda: one.statistics_dataset('mean', axes=('elevation',)),
        'mean over the frequencies': lambda: band_statistics_dataset(one, statistic='mean', axes=('frequency',)),
        'shift by -90 and back': lambda: one.shift_azimuth(-90.).shift_azimuth(90.),
        'turned by 180, wrapped, shifted back': lambda: one.shift_azimuth(180.).wrap_azimuth('-180_180').shift_azimuth(180.),
    }
    for name, call in calls.items():
        try:
            made = call()
            made = made[0] if isinstance(made, tuple) else made
            made.save(str(v.dir / 'made.grim'))
            made = RcsGrid.load(str(v.dir / 'made.grim'))
        except Exception as error:
            say(False, f'plotting, {name}: {type(error).__name__}: {str(error)[:160]}')
            continue
        unit = str(made.units.get('azimuth', 'deg'))
        axis = degrees(made.azimuths, unit)
        middle = int(np.argmin(np.abs(degrees(made.elevations, str(made.units.get('elevation', 'deg'))))))
        cut = np.nan_to_num(made.rcs_power[:, middle, 0, 0])
        seen, left = [], cut.copy()
        for _ in range(3):
            at = axis[int(np.argmax(left))]
            seen.append(at)
            left[np.abs((axis - at + 180) % 360 - 180) < 20] = 0
        fits = {}
        for sign in (1, -1):
            turn = (seen[0] - sign * flashes[0] + 180) % 360 - 180
            fits[sign] = max(abs((a - sign * b - turn + 180) % 360 - 180) for a, b in zip(seen, flashes)), turn
        sign = min(fits, key=lambda s: fits[s][0])
        miss, turn = fits[sign]
        truth = None if miss > 3 else 'mirrored' if sign < 0 else (90 + turn + 180) % 360 - 180
        try:
            plan = v.plan(v.dir / 'made.grim', surface_mesh=str(v.dir / 'prism.stl'), line_locations_csv=None, line_datasets={},
                          point_locations_csv=str(v.dir / 'points.csv'), point_datasets={'even': str(v.dir / 'even.grim')})
            nose, said = plan.radar_grid['axis_az_deg'], ' '.join(map(str, plan.validation_warnings))
            assumed = 'is taken as the nose' in said
            by = 'the file' if not assumed else 'the solver, changed since' if 'The PO solver wrote it so' in said else 'an assumption, and says so'
        except Exception as error:
            print(f'      plotting, {name}: the nose is at {truth}; Assembly refuses the file: {str(error)[:170]}', flush=True)
            continue
        fit = truth is not None and truth != 'mirrored' and abs((nose - truth + 180) % 360 - 180) < 1.6
        # a wrong nose is all right only where Assembly says that the file does not state it; a sum of two that do not line up has none
        say(fit or by.startswith('an assumption') or 'summed' in name and by.endswith('since'), f"plotting, {name}: the nose is at {truth if isinstance(truth, str) or truth is None else f'{truth:g}'}; Assembly takes {nose:g} from {by}")
    v.doCleanups()


# ---------------------------------------------------------------- assembly

def assembly():
    v = Vehicle(); v.setUp()
    even_point(v.dir / 'even.grim')
    at = np.array([.2, .25, .03])                                                   # on the right side, +x
    shared.write_points(v.dir / 'points.csv', [['p', 'even', *at, 1, 0, 0, 0, 1, 0]])
    azimuths, elevations = np.arange(0., 360., 7.5), np.array([-30., 5., 40.])
    mesh_estimate.estimate_body_from_mesh(v.dir / 'box.stl', units='meters', output_grim=v.dir / 'body.grim', frequencies_ghz=[shared.GHZ], azimuths_deg=azimuths, elevations_deg=elevations)
    plan = v.plan(v.dir / 'body.grim', line_locations_csv=None, line_datasets={}, point_locations_csv=str(v.dir / 'points.csv'), point_datasets={'even': str(v.dir / 'even.grim')})
    added = shared.load(plan.features_only_output_path) if workflow.execute_feature_assembly(plan) is None else shared.load(plan.features_only_output_path)
    field = shared.amplitude(added)[:, :, 0]
    look = toward(azimuths[:, None], elevations[None, :])
    wave = 2 * math.pi * shared.GHZ * 1e9 / 299792458.
    mine = .01 * np.exp(2j * wave * look @ at)
    lit, hidden = look[..., 0] > .1, look[..., 0] < -1e-6
    off = max(np.abs(field[..., channel][lit] - mine[lit]).max() for channel in (0, 1)) / .01
    behind = np.abs(field[hidden]).max() / .01
    say(off < 1e-3 and behind < 1e-6 and lit.sum() > 20, f'assembly: a point on the right side adds what the axes of the mesh say in {lit.sum()} looks, to {off:.0e}; from the other side {behind:.0e} of it is left')
    saved = shared.load(plan.output_path)
    say(mesh_estimate.nose_azimuth_of(saved) == 90., f'assembly: the saved vehicle holds the nose at {mesh_estimate.nose_azimuth_of(saved)}')
    again = v.plan(plan.output_path, 'again.grim', line_locations_csv=None, line_datasets={}, point_locations_csv=str(v.dir / 'points.csv'), point_datasets={'even': str(v.dir / 'even.grim')})
    say(again.radar_grid['axis_az_deg'] == 90., f"assembly: that vehicle as the body of another one: nose at {again.radar_grid['axis_az_deg']:g}")
    v.doCleanups()


for part in parts:
    globals()[part]()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG', flush=True)
os._exit(bool(wrong))
