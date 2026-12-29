"""A straight seam on top of a tube, with a block on one side of it: is it seen from everywhere, and hidden by the block only?

usage: assembly_seam_blocked.py CHECKOUT OUT SEED SECONDS [lifted]
Random tubes (24 to 180 flat sides, turned at random), seams and blocks; looks square to the seam from both sides, 0 to 40 degrees up.
Every sample of the seam is seen or not, so the field is the open length of the seam times a constant. The round tube never hides
its own seam. Looks that pass the top of the block closely are left out, and those less than 0.7 degrees up are counted apart.
"lifted" checks this script itself: it lets the shadow rays start on the round tube, and nothing may be wrong then
but exactly level looks at tubes with few sides.
"""
import sys, time
from collections import Counter
from assembly_lab import *
from GRIM_Backend.assembly.headless import Vehicle

rng = np.random.default_rng(int(sys.argv[3])); end = time.time() + float(sys.argv[4]); d = fresh('blocked'); ghz = 3.; k = 2*np.pi*ghz*1e9/C0; INCH = .0254
el = np.array([0., .3, .5, .75, 1., 1.5, 2., 3., 4., 5., 7., 10., 15., 25., 40.]); az = np.array([90., 270.]); body(d/'b.grim', az, el, [ghz])
flat = lambda p, f=3: 0.4 + 0*p; line2d(d/'g.grim', [ghz], flat, flat, 1.); count, wrong, shown = Counter(), Counter(), Counter(); builds, spent = 0, 0.

if 'lifted' in sys.argv:
    import GRIM_Backend.assembly.calculation.workflow as workflow
    usual = workflow._line_shadow_origins

    def lifted(*args, **options):
        size, points = usual(*args, **options); points = np.array(points); points[:, ::2] = radius*INCH+1e-7, 0.       # up, along the tube, across
        return size, points
    workflow._line_shadow_origins = lifted


def turned(tri, angle):
    c, s = np.cos(angle), np.sin(angle); return tri @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T


while time.time() < end:
    radius, sides, length = rng.uniform(1.5, 10.), int(rng.choice([24, 36, 48, 72, 120, 180])), rng.uniform(4., 24.); share = rng.random()
    tube = turned(revolve([(-20, 0), (-20, radius), (20, radius), (20, 0)], sides), share*2*np.pi/sides); blocked = rng.random() < .6
    sag = radius*(1-np.cos(np.pi/sides)); start = rng.uniform(-18, 18-length)
    if sag > .035: continue            # GRIM asks for points within 1 mm of the skin
    if blocked:
        y1 = radius*rng.uniform(.15, .7); y2 = y1+radius*rng.uniform(.05, .3); top = radius+radius*rng.uniform(-.1, .35); x1 = rng.uniform(-19, 10); x2 = x1+rng.uniform(1, 9)
        foot = np.sqrt(max(radius**2-y2**2, 0.))*.5
        if top <= np.sqrt(radius**2-y1**2)+2*sag: continue
        tube = np.concatenate([tube, box([x1, y1, foot], [x2, y2, top])])
        overlap = max(0., min(x2, start+length)-max(x1, start))
    stl(d/'m.stl', tube); csv(d/'l.csv', [('a', [(start, 0, radius), (start+length, 0, radius)])])
    v = Vehicle(d/'b.grim', d/'m.stl', units='inches'); v.add_line(d/'g.grim', d/'l.csv')
    begun = time.time(); v.build(d/'v.grim'); spent += time.time()-begun; builds += 1
    F = np.abs(field(d/'v_parts.grim')[4][:, :, 0, :2]).max(axis=2)/(length*INCH*np.sqrt(4*k)/(4*np.pi)*.4)
    for i, side in enumerate(('with the block', 'free')):
        for j, up in enumerate(el):
            open_length = 1.
            if blocked and i == 0:
                over = radius+y1*np.tan(np.radians(up))-top
                rise = C0/ghz/1e9/16/INCH if up < .7 else 0.
                if -.02*radius-2*sag-rise < over < .02*radius+2*sag: continue
                if over < 0: open_length = 1-overlap/length
            kind = ('less than 0.7 degrees up' if up < .7 else 'from 0.75 degrees up') + (', behind a block' if open_length < .999 else ', nothing in the way')
            count[kind] += 1
            if abs(F[i, j]-open_length) > .03:
                wrong[kind] += 1; shown[kind] += 1
                if shown[kind] <= 2: print(f'  {kind}: radius {radius:.2f} in, {sides} sides, turned {share:.2f} of one, seam {length:.1f} in, side {side}, {up:g} degrees up: open share {open_length:.2f}, GRIM {F[i, j]:.2f}')
for kind in sorted(count):
    print(f'{kind:50s} {wrong[kind]:5d} wrong of {count[kind]}')
print(f'{builds} builds, {spent/builds:.3f} s each')
