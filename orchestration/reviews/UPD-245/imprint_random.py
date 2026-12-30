"""imprint_random.py CHECKOUT SEED COUNT: the Image Imprinter with a simulated PowerPoint (sizes rounded to 1/12,700 point in single precision, aspect lock, crops, groups, placeholders) that refuses single reads and writes, or leaves out a write without an error. Afterward every picture has all new values, or is as it was, or is named in the message."""
import collections, os, sys
from types import SimpleNamespace as Obj
sys.dont_write_bytecode = True; tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree]; os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np
from GRIM_Backend.reports.image_imprinter import ApplyOptions, PowerPointBridge
rng = np.random.default_rng(seed); point = lambda x: float(np.float32(round(float(x)*12700)/12700))
SIDES = ('CropLeft', 'CropTop', 'CropRight', 'CropBottom'); KEPT = ('Left', 'Top', 'Width', 'Height', *SIDES, 'LockAspectRatio')
class Pic:
    def __init__(self, name, kind=13):
        v = self.__dict__; v['Name'], v['Type'], v['Parent'] = name, kind, Obj(SlideIndex=int(rng.integers(1, 9))); v['own'] = [rng.uniform(80, 400), rng.uniform(80, 300)]; v['scale'] = [rng.uniform(.4, 2), rng.uniform(.4, 2)]
        v['at'] = [point(rng.uniform(0, 500)), point(rng.uniform(0, 300))]; v['crop'] = [point(rng.uniform(0, .2)*v['own'][i % 2]) if rng.random() < .6 else 0. for i in range(4)]; v['lock'] = int(rng.choice([-1, 0])); v['faults'] = {}; v['PlaceholderFormat'] = Obj(ContainedType=13)
    def size(self, i): return (self.own[i]-self.crop[i]-self.crop[i+2])*self.scale[i]
    def __getattr__(self, key):
        v = self.__dict__
        if key in ('PictureFormat',): return self
        if v['faults'].get(('read', key), 0) > 0: v['faults'][('read', key)] -= 1; raise RuntimeError(f'{key} could not be read')
        if key in ('Left', 'Top'): return v['at'][key == 'Top']
        if key in ('Width', 'Height'): return point(self.size(int(key == 'Height')))
        if key in SIDES: return v['crop'][SIDES.index(key)]
        if key == 'LockAspectRatio': return v['lock']
        raise AttributeError(key)
    def __setattr__(self, key, value):
        v = self.__dict__
        for way in ('write', 'ignore'):
            if v['faults'].get((way, key), 0) > 0:
                v['faults'][(way, key)] -= 1
                if way == 'write': raise RuntimeError(f'{key} was refused')
                return
        if key in ('Left', 'Top'): v['at'][key == 'Top'] = point(value)
        elif key in SIDES:
            i = SIDES.index(key); old = v['crop'][i]; v['crop'][i] = point(value)
            if i < 2: v['at'][i] = point(v['at'][i]+(value-old)*v['scale'][i])
        elif key in ('Width', 'Height'):
            i = int(key == 'Height'); ratio = value/self.size(i); v['scale'][i] *= ratio
            if v['lock']: v['scale'][1-i] *= ratio
        elif key == 'LockAspectRatio': v['lock'] = int(value)
        else: raise AttributeError(key)
    def state(self): return {'Left': self.at[0], 'Top': self.at[1], 'Width': point(self.size(0)), 'Height': point(self.size(1)), **dict(zip(SIDES, self.crop)), 'LockAspectRatio': self.lock}
class Shape:
    def __init__(self, name, kind, items=None): self.Name, self.kind, self.items, self.refuse = name, kind, items, 0
    @property
    def Type(self):
        if self.refuse: self.refuse -= 1; raise RuntimeError('Type could not be read')
        return self.kind
    @property
    def GroupItems(self): return several(self.items)
def several(items): return Obj(Count=len(items), Item=lambda i: items[i-1])
def same(a, b, keys=KEPT): return all(abs(a[k]-b[k]) <= (.05 if k != 'LockAspectRatio' else 0) for k in keys)
seen, shown = collections.Counter(), []
for number in range(count):
    n = int(rng.integers(1, 6)); sources = [Pic(f's{k}') for k in range(int(rng.choice([1, n])))]; targets = [Pic(f't{k}', int(rng.choice([13, 11, 14]))) for k in range(n)]; shapes = []; k = 0
    while k < n:
        if rng.random() < .3 and k+1 < n: shapes.append(Shape(f'g{k}', 6, [targets[k], Shape('text', 17), targets[k+1]] if rng.random() < .5 else [Shape('inner', 6, [targets[k]]), targets[k+1]])); k += 2
        else: shapes.append(targets[k]); k += 1
        if rng.random() < .2: shapes.append(Shape('box', 1))
    bridge = PowerPointBridge(); bridge.get_selected_shapes = lambda: several(sources); profiles, _ = bridge.capture_selected(); bridge.get_selected_shapes = lambda: several(shapes)
    options = ApplyOptions(*[bool(x) for x in rng.random(3) < .7]); before = [t.state() for t in targets]
    if not options.any_enabled(): continue
    fault = rng.choice(['none', 'write', 'ignore', 'read', 'Type']); where = targets[int(rng.integers(n))]; key = str(rng.choice(KEPT)); times = int(rng.choice([1, 1, 2, 99]))
    if fault in ('write', 'ignore', 'read'): where.faults[(str(fault), key)] = times
    if fault == 'Type': where.faults[('read', 'Type')] = times; where.__dict__.pop('Type') if rng.random() < .7 else None; key = ''
    try: bridge.apply_to_selected(profiles, options); error = ''
    except Exception as e: error = str(e)
    for t in targets: t.faults.clear()
    after = [t.state() for t in targets]; left = where.faults
    if error:
        off = [t.Name for t, a, b in zip(targets, after, before) if not same(a, b)]; named = [name for name in off if name in error]; result = 'refused, all as before' if not off else 'refused, the changed ones are named' if named == off else 'REFUSED, CHANGED WITHOUT A NAME'
    else:
        wanted = [profiles[0]]*n if len(profiles) != n else profiles; bad = []
        for t, p, a, b in zip(targets, wanted, after, before):
            want = {}
            if options.location: want |= {'Left': p.left, 'Top': p.top}
            if options.size: want |= {'Width': p.width, 'Height': p.height}
            if options.crop: want |= dict(zip(SIDES, (p.crop.left, p.crop.top, p.crop.right, p.crop.bottom)))
            want['LockAspectRatio'] = b['LockAspectRatio']; bad += [k for k in want if not same(a, want | {k: want[k]}, (k,))]
        result = 'done' if not bad else 'DONE, BUT WRONG: '+', '.join(sorted(set(bad)))
    seen[(str(fault), result)] += 1
    if 'WITHOUT' in result or 'WRONG' in result: shown.append(f'   {number}: {fault} {key} x{times} on {where.Name}, {options}: {result}; {error[:160]}')
print(tree.rsplit('/', 1)[-1]); [print(f'  {k[0]:7s} {k[1]:60s} {v}') for k, v in sorted(seen.items())]; print('\n'.join(shown[:6]))
