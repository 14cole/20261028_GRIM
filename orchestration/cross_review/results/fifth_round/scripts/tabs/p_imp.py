"""Image Imprinter with my own model of a PowerPoint picture: a write fails at a random place; is what GRIM then says true?"""
import itertools, collections, numpy as np
from GRIM_Backend.reports import image_imprinter as im
rng = np.random.default_rng(1)
class Refuse(Exception): pass
class World: count = 0; fail_at = None; stuck = False
def write(kind):
    World.count += 1
    if World.fail_at is not None and (World.count == World.fail_at or (World.stuck and World.count > World.fail_at and kind == World.kind)):
        World.kind = kind; raise Refuse(f'cannot set {kind}')
class Picture:
    """Original size, scale of each direction, crop in points of the original, position. Cropping keeps the scale and moves the edge."""
    Type = 13
    def __init__(s, name, slide):
        d = s.__dict__; d.update(Name=name, Parent=type('S', (), dict(SlideIndex=slide))(), ow=rng.uniform(200, 900), oh=rng.uniform(150, 700), LockAspectRatio=int(rng.choice([-1, 0])), left=rng.uniform(0, 400), top=rng.uniform(0, 300), sx=rng.uniform(.2, 1), c=dict(Left=0., Top=0., Right=0., Bottom=0.)); d['sy'] = s.sx if s.LockAspectRatio else rng.uniform(.2, 1)
        if rng.random() < .6: d['c'] = {k: rng.uniform(0, .3)*(s.ow if k in ('Left', 'Right') else s.oh) for k in d['c']}
    PictureFormat = property(lambda s: Format(s))
    Width = property(lambda s: float(np.float32((s.ow - s.c['Left'] - s.c['Right'])*s.sx))); Height = property(lambda s: float(np.float32((s.oh - s.c['Top'] - s.c['Bottom'])*s.sy)))
    Left = property(lambda s: float(np.float32(s.left))); Top = property(lambda s: float(np.float32(s.top)))
    def __setattr__(s, k, v):
        write(k); d = s.__dict__
        if k == 'Width': r = v/s.Width; d['sx'] *= r; d['sy'] *= r if s.LockAspectRatio else 1
        elif k == 'Height': r = v/s.Height; d['sy'] *= r; d['sx'] *= r if s.LockAspectRatio else 1
        elif k in ('Left', 'Top'): d[k.lower()] = v
        else: d[k] = v
class Format:
    def __init__(s, p): s.__dict__['p'] = p
    def __getattr__(s, k): return s.p.c[k[4:]]
    def __setattr__(s, k, v):
        write(k); p = s.p; side = k[4:]; dv = v - p.c[side]; p.c[side] = v
        if side == 'Left': p.__dict__['left'] += dv*p.sx
        if side == 'Top': p.__dict__['top'] += dv*p.sy
def snap(p): return np.array([p.Left, p.Top, p.Width, p.Height, *p.c.values(), p.LockAspectRatio])
stats = collections.Counter(); wrong = []
for t in range(4000):
    World.fail_at = None; pics = [Picture(f'Picture {i}', 1 + i//2) for i in range(rng.integers(1, 5))]; src = [im.capture_profile_from_shape(Picture(f'src {i}', 9)) for i in range(len(pics) if rng.random() < .6 else 1)]
    o = im.ApplyOptions(*[bool(b) for b in rng.integers(0, 2, 3)])
    if not o.any_enabled(): continue
    b = im.PowerPointBridge.__new__(im.PowerPointBridge); b.selected_picture_shapes = lambda: (pics, 0)
    before = [snap(p) for p in pics]; World.count = 0; World.fail_at = int(rng.integers(1, 30)); World.stuck = bool(rng.random() < .5); World.kind = None
    try: b.apply_to_selected(src, o); said = None
    except RuntimeError as e: said = str(e)
    World.fail_at = None; changed = [i for i, p in enumerate(pics) if abs(snap(p) - before[i])[:8].max() > .051]; lock = [i for i, p in enumerate(pics) if snap(p)[8] != before[i][8]]
    if said is None:
        ok = True
        for (prof, p) in im.map_profiles_to_targets(src, pics):
            if o.size: ok &= abs(p.Width - prof.width) < .05 and abs(p.Height - prof.height) < .05
            if o.location: ok &= abs(p.Left - prof.left) < .05 and abs(p.Top - prof.top) < .05
            if o.crop: ok &= all(abs(p.c[k] - getattr(prof.crop, k.lower())) < 1e-6 for k in p.c)
        stats['done right' if ok else 'done WRONG'] += 1; stats['lock changed though done'] += bool(lock)
    else:
        named = 'could not be put back' in said; true = named == bool(changed) and all(f"'Picture {i}'" in said for i in changed[:3])
        stats[('says put back' if not named else 'names pictures') + (' - true' if true else ' - FALSE')] += 1; stats['aspect lock changed, not said'] += bool(lock and not named)
        if not true and len(wrong) < 4: wrong.append((o, said[:200], changed))
print(dict(stats)); [print(x) for x in wrong]
