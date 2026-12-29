"""variants.py CHECKOUT: the three variants of Codex's follow-up (comment 8196827043): a shallow groove with ramps in a build, two solutions of one look that differ at the weak frequency only, and files of another program that appear during a copy."""
from kit import *
import os
import GRIM_Backend.assembly.vehicle_copy as vehicle_copy
from ghost_backend.assembly.fields import save_monostatic_grim
wrong = 0
def told(what, good, text):
    global wrong; wrong += not good; print(('right ' if good else 'WRONG ')+what+': '+str(text)[:230], flush=True)


def outline(shallow, deep, ramp):
    r = lambda a, b, d, w: [(1., a), (1.-d, a+w), (1.-d, b-w), (1., b)] if d else []
    return np.array([(0, 0), (1, 0), *r(.2, .3, deep, 0.), *r(.6, .7, shallow, ramp), (1, 1), (0, 1)], float)
def body(name, shape, level):
    aspects = np.arange(181.); one = dict(theta_deg=aspects, amp_vv=np.full(181, level, complex), amp_hh=np.full(181, level, complex)); path = WORK/f'{name}.grim'
    save_monostatic_grim({2.: one}, shape, str(path), azimuths_deg=[0., 90., 180.], elevations_deg=[0.]); return path
for ramp, depth in ((0., .0009), (.01, .0009), (.03, .0009), (.01, .0003), (.01, .002)):
    tag = f'{ramp:g}_{depth:g}'; clean, both, base = body(f'clean{tag}', outline(0, 0, 0), 1.), body(f'both{tag}', outline(depth, .01, ramp), 5.), body(f'base{tag}', outline(depth, 0, ramp), 4.)
    try: vehicle = Vehicle(base); vehicle.values.rings.append(dict(name='ring', with_gap=str(both), without_gap=str(clean), enabled=True)); built(vehicle, f'ring{tag}'); told(f'groove {1e3*depth:g} mm deep, ramps {1e3*ramp:g} mm long, already in the body', False, 'built, so it counts twice')
    except Exception as error: told(f'groove {1e3*depth:g} mm deep, ramps {1e3*ramp:g} mm long, already in the body', 'already in the shape' in str(error), f'{type(error).__name__}: {error}')

with np.load(EXAMPLE/'rocket.grim', allow_pickle=False) as held: el, fr, kind = held['elevations'], held['frequencies'], held['rcs_complex'].dtype
for weak, last, refuse in ((.001, .001, False), (.001, .00100005, False), (.001, .004, True), (.001, .0011, True)):
    az = np.arange(361.); data = np.zeros((361, len(el), len(fr), 3), kind); data[..., :2] = 1; data[:, :, 1, :2] = weak; data[-1, :, 1, :2] = last
    path = edited(EXAMPLE/'rocket.grim', WORK/f'weak_{last:g}.grim', azimuths=az, rcs_complex=data, polarizations=np.array(['VV', 'HH', 'VH']))
    try: vehicle = example(); vehicle.add_3d_part(path); built(vehicle, f'weak_{last:g}_built'); told(f'1 at {fr[0]:g} GHz, {weak:g} at {fr[1]:g} GHz and {last:g} in its row at 360 deg', not refuse, 'built')
    except Exception as error: told(f'1 at {fr[0]:g} GHz, {weak:g} at {fr[1]:g} GHz and {last:g} in its row at 360 deg', refuse, f'{type(error).__name__}: {error}')

real = vehicle_copy._copy
def copying(name, during, expected):
    """copy the example vehicle while another program does ``during(folder, source, target)`` before each copied file"""
    folder = WORK/name; seen = []
    def other(source, target): during(folder, source, Path(target)) if not seen else None; seen.append(target); return real(source, target)
    vehicle_copy._copy = other
    try: vehicle_copy.copy_with_files(example().values, folder, 'test'); said = 'copied'
    except Exception as error: said = f'{type(error).__name__}: {error}'
    finally: vehicle_copy._copy = real
    expected(folder, said)
def json_first(folder, source, target): (folder/'test.assembly.json').write_text('mine')
copying('json', json_first, lambda folder, said: told('test.assembly.json of another program appears during the copy', (folder/'test.assembly.json').exists() and (folder/'test.assembly.json').read_text() == 'mine', said))
state = {}
def replaced(folder, source, target): state['first'] = target; real(source, target); mine = target.with_name('mine.tmp'); mine.write_text('mine'); os.replace(mine, target); (folder/'test.assembly.json').write_text('mine too')
copying('replaced', replaced, lambda folder, said: told('another program replaces a file of the copy, then the copy fails', all(p.exists() for p in (state['first'], folder/'test.assembly.json')), said+f"; left: {sorted(str(p.relative_to(folder)) for p in folder.rglob('*') if p.is_file())}"))
copying('plain', lambda *_: None, lambda folder, said: told('a copy that nothing disturbs', said == 'copied' and (folder/'test.assembly.json').exists(), said))
print(f'=== {TREE.name if "TREE" in globals() else sys.argv[1]}: {wrong} WRONG')
