"""a2_to_i3.py CHECKOUT: Codex's findings A1 (two lines of one CSV), A2, A3, A4, A5, I1, I2 and I3, each on the example rocket or in one call."""
from kit import *
import GRIM_Backend.assembly.vehicle_copy as vehicle_copy
from ghost_backend.assembly.fields import _pick_body, save_monostatic_grim
v = lambda path, pol='VV': field(path)[0][pol]


def parts(vehicle, name): return built(vehicle, name).features_only_output_path
def say(what, *lines): print(f'{what}:', *lines, sep='\n    ')


def a1():
    out = []
    for shared in (0., 1., 5., 9.):
        def lines(name, *pairs):
            path = WORK/f'{name}.csv'; path.write_text('line,x,y,z\n'+'\n'.join(f'side{i},3,{a:g},0\nside{i},3,{b:g},0' for i, (a, b) in enumerate(pairs))+'\n'); return path
        results = []
        for name, pairs in (('two', ((-10, 0), (-shared, 9.4))), ('one', ((-10, 9.4),))):
            vehicle = example(); vehicle.add_line(EXAMPLE/'seam.grim', lines(f'{name}{shared:g}', *pairs)); result = built(vehicle, f'a1_{name}{shared:g}'); results.append((field(result.output_path), field(result.features_only_output_path)))
        (whole, az, el, fr), (alone, *_), (whole_1, *_), (alone_1, *_) = *results[0], *results[1]
        off = {p: db(whole[p])-db(whole_1[p]) for p in ('VV', 'HH')}; side = [int(np.argmin(abs(az-0))), int(np.argmin(abs(el-0))), 0]
        out.append(f'the lines share {shared:g} in of 19.4: broadside, parts alone {db(alone["VV"][*side])-db(alone_1["VV"][*side]):+.2f} dB; the vehicle is off by up to {max(abs(off[p]).max() for p in off):.1f} dB, {sum(int((abs(off[p]) > 3).sum()) for p in off)} of {2*off["VV"].size} samples more than 3 dB')
    say('A1, two lines of one CSV that share a stretch, no Mirror, built without a word', *out)


def placed(name, azimuths, elevations, fields, pols=('VV', 'HH', 'VH')):
    """a part from a function (azimuth, elevation, GHz) -> one value per channel, placed as one bolt on the example rocket"""
    with np.load(EXAMPLE/'rocket.grim', allow_pickle=False) as held: fr = held['frequencies'].astype(float); az_name, el_name = 'azimuths', 'elevations'; kind = held['rcs_complex'].dtype
    data = np.array([[[fields(a, e, f) for f in fr] for e in elevations] for a in azimuths], dtype=complex).astype(kind)
    return edited(EXAMPLE/'rocket.grim', WORK/f'{name}.grim', azimuths=np.asarray(azimuths, float), elevations=np.asarray(elevations, float), rcs_complex=data, polarizations=np.array(pols))
def bolt(): path = WORK/'bolt.csv'; path.write_text('name,x,y,z\nbolt,3,13,0\n'); return path


def a2():
    out = []
    for name, start, strong in (('sweep from -90, 2 GHz strong', -90, 1.), ('sweep from 0, 2 GHz strong', 0, 1.), ('sweep from -90, 2 GHz weak', -90, .001)):
        def fields(a, e, f):
            c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); return [strong, strong, 0] if abs(f-2) < .1 else [1e-4*(4*c*c+s*s), 1e-4*(c*c+4*s*s), -3e-4*c*s]
        vehicle = example(); vehicle.add_3d_part(placed(f'a2_{start}_{strong}', range(start, start+360), (0, 45, 90), fields), bolt()); held, az, el, fr = field(parts(vehicle, f'a2_{start}_{strong}_built'))
        at = int(np.argmin(abs(az))), int(np.argmin(abs(el))), int(np.argmin(abs(fr-3))); out.append(f'{name}: at 0/0/3 GHz VV {abs(held["VV"][at]):.5f}, HH {abs(held["HH"][at]):.5f}')
    say('A2, a part seen along its outward direction', *out)


def a3():
    from GRIM_Backend.assembly.calculation import ring_gaps
    say('A3', *(f'files at 2 GHz and {step*1e6:g} kHz above: asked for the upper one, got {_pick_body({2.: "the lower", 2.+step: "the upper"}, 2.+step)}' for step in (5e-7, 2e-6)))


def a4():
    from GRIM_Backend.assembly.calculation.ring_gaps import RingGap
    out = []
    def outline(shallow, deep): r = lambda *g: [(1., g[0]), (1.-g[2], g[0]), (1.-g[2], g[1]), (1., g[1])] if g[2] else []; return np.array([(0, 0), (1, 0), *r(.2, .3, deep), *r(.6, .7, shallow), (1, 1), (0, 1)], float)
    def body(name, shape, level): aspects = np.arange(181.); one = dict(theta_deg=aspects, amp_vv=np.full(181, level, complex), amp_hh=np.full(181, level, complex)); path = WORK/f'{name}.grim'; save_monostatic_grim({2.: one}, shape, str(path), azimuths_deg=[0., 45., 90.], elevations_deg=[0.]); return path
    for shallow in (.0009, .0011):
        clean, both, base = body(f'clean{shallow}', outline(0, 0), 1.), body(f'both{shallow}', outline(shallow, .01), 5.), body(f'base{shallow}', outline(shallow, 0), 4.)
        try: vehicle = Vehicle(base); vehicle.values.rings.append(dict(name='ring', with_gap=str(both), without_gap=str(clean), enabled=True)); result = built(vehicle, f'a4_{shallow}'); out.append(f'groove {shallow*1e3:g} mm deep beside one of 10 mm, already in the body: built, total {abs(v(result.output_path)).ravel()[0]/np.sqrt(4*np.pi):.2f} (right: 5)')
        except Exception as error: out.append(f'groove {shallow*1e3:g} mm: {type(error).__name__}: {str(error)[:150]}')
    say('A4', *out)


def a5():
    out = []
    with np.load(EXAMPLE/'rocket.grim', allow_pickle=False) as held: el, fr, kind = held['elevations'], held['frequencies'], held['rcs_complex'].dtype
    for last in (1., 4.):
        az = np.arange(361.); data = np.zeros((361, len(el), len(fr), 3), kind); data[..., :2] = 1; data[-1, ..., :2] = last; path = edited(EXAMPLE/'rocket.grim', WORK/f'a5_{last:g}.grim', azimuths=az, rcs_complex=data, polarizations=np.array(['VV', 'HH', 'VH']))
        try: vehicle = example(); vehicle.add_3d_part(path, None) if 'points=None' in str(__import__('inspect').signature(vehicle.add_3d_part)) else vehicle.add_3d_part(path); held, azs, *_ = field(parts(vehicle, f'a5_{last:g}_built')); out.append(f'1 at 0 to 359 deg, {last:g} at 360 deg: used at 0, 1, 359 deg: '+', '.join(f'{abs(held["VV"][int(np.argmin(abs(azs-a))), 0, 0]):.2f}' for a in (0, 1, 359)))
        except Exception as error: out.append(f'{last:g} at 360 deg: {type(error).__name__}: {str(error)[:200]}')
    say('A5, a 3-D part in place', *out)


def i1():
    folder = WORK/'copy'; folder.mkdir(); real = vehicle_copy._copy
    def fails(source, target): (folder/'someone_elses.txt').write_text('hello'); raise OSError(28, 'No space left on device')
    vehicle_copy._copy = fails
    try: vehicle_copy.copy_with_files(example().values, folder, 'test')
    except OSError as error: say('I1, a copy that fails', f'{error}; the other file in the folder is there afterward: {(folder/"someone_elses.txt").exists()}')
    finally: vehicle_copy._copy = real


def i2():
    out = []
    for hv in (1., -.5):
        path = placed(f'i2_{hv}', range(0, 360), (0, 15, 30, 45, 90), lambda a, e, f: [1, 1, 0, 0] if e == 90 else [1, 1, 1, hv], ('VV', 'HH', 'VH', 'HV')); vehicle = example(); vehicle.add_3d_part(path, bolt()); result = built(vehicle, f'i2_{hv}_built'); held, az, el, fr = field(result.features_only_output_path)
        notes = [str(n) for n in (*getattr(result, 'validation_warnings', ()), *getattr(getattr(result, 'plan', None), 'validation_warnings', ()), *getattr(getattr(result, 'plan', None), 'record_notes', ())) if 'HV' in str(n)]
        out.append(f'HV = {hv:g} VH: VH of the parts at 60/0/2 GHz {abs(held["VH"][int(np.argmin(abs(az-60))), int(np.argmin(abs(el))), 0]):.3f}; notes that name HV: {notes}')
    say('I2, a placed part whose HV is not its VH', *out)


def i3():
    path = edited(EXAMPLE/'rocket.grim', WORK/'near.grim', frequencies=lambda f: np.asarray(f, float)+2e-6)
    try: vehicle = example(); vehicle.add_3d_part(path); built(vehicle, 'i3'); print('I3: built')
    except Exception as error: say('I3, the part holds 2.000002 GHz', str(error)[:260])


for part in sys.argv[2:] or ('a1', 'a2', 'a3', 'a4', 'a5', 'i1', 'i2', 'i3'):
    try: globals()[part]()
    except Exception as error: import traceback; print(part, 'FAILED:'); traceback.print_exc(limit=3)
