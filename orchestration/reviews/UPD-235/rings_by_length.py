"""rings_by_length.py CHECKOUT [GHZ=1.5,4] [LONG=30,60,100,200,400,800] [THICK=.5] [OHM=377] [EXACT=FOLDER]: a rocket body 2 m long, 0.2 m across, with ONE thin ring or sleeve of another coating on its tube, as a solid of its own that touches the tube and as one solid, against GHOST's exact solution of the outline.
LONG: the ring's length in mm. For each length, metal ring on a coated tube and coated ring on a metal tube: how much of the ring's two ends counts as an edge (assembled), then for one solid / two solids the average level less the exact one in dB (VV HH) by sectors from the nose, and the share of all levels within 40 dB of the peak that are within 3 dB of exact.
FOLDER keeps the exact solutions for the next version."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
tree = sys.argv[1]; opt = dict(x.split('=', 1) for x in sys.argv[2:]); bands = [float(x) for x in opt.get('GHZ', '1.5,4').split(',')]; longs = [float(x) / 1e3 for x in opt.get('LONG', '30,60,100,200,400,800').split(',')]; t = float(opt.get('THICK', .5)) / 1e3; ohm = complex(opt.get('OHM', '377'))
src = pathlib.Path(__file__).with_name('rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; keep = sys.argv; sys.argv = ['x', tree, '0', '0']; exec(src); sys.argv = keep
from GRIM_Backend.po.calculation import round_body as rb
Z = np.array([[ohm / 376.730313668]]); L, R, H = 2., .1, 1.6; rho = (R*R+(L-H)**2)/(2*R); nose = [(0. if i == 0 else float(np.sqrt(max(rho*rho-(z-H)**2, 0))-(rho-R)), z) for i, z in enumerate(np.linspace(L, H, 13))]; nose[-1] = (R, H)
turn = 2*np.pi*(np.arange(48)+.25)/48; deg = np.r_[np.arange(.5, 30., .5), np.arange(30, 180.1, 1.5)]; a = np.radians(deg); looks = np.stack([np.sin(a), 0*a, np.cos(a)], 1); sectors = ((0, 30), (30, 60), (60, 120), (120, 181))
db = lambda f: 20*np.log10(np.abs(f)+1e-12)+10*np.log10(4*np.pi); body = lambda q, c: MeshBody(MeshShape(q, skin=c), bounces=1); field = lambda b, g: b.fields(looks, [g], workers=1, impedance=Z)[:, 0, :2]
print(f'{tree.rstrip("/").rsplit("/", 1)[-1]}: ring {t*1e3:g} mm thick, {opt.get("OHM", "377")} ohm; average level less exact, dB, VV HH, at {", ".join(f"{x[0]}-{min(x[1], 180)}" for x in sectors)} degrees from the nose')
for g in bands:
    for cb, cr in ((1, 0), (0, 1)):
        for w in longs:
            z1, z0 = .9 + w/2, .9 - w/2; line = nose+[(R, z1), (R+t, z1), (R+t, z0), (R, z0), (R, 0.), (0., 0.)]; skin = [cb]*(len(nose)-1)+[cb, cr, cr, cr, cb, cb]; one, no = revolve(line, turn, .15); tube = revolve(nose+[(R, 0.), (0., 0.)], turn, .15)[0]; ring = revolve([(R, z1), (R+t, z1), (R+t, z0), (R, z0), (R, z1)], turn, .15)[0]
            kept = pathlib.Path(opt['EXACT'])/f'ring_{t*1e3:g}_{opt.get("OHM", "377")}_{cb}{cr}_{w*1e3:g}_{g:g}.npy' if 'EXACT' in opt else None
            if kept and kept.exists(): E = np.load(kept)
            else:
                E = db(np.asarray(rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), np.array(line, float), np.array(skin), 1., 0., 48), looks, [g], impedance=np.r_[np.zeros((1, 1)), Z].astype(complex)))[:, 0, :2])
                if kept: np.save(kept, E)
            two = body(np.concatenate([tube, ring]), np.r_[np.full(len(tube), cb), np.full(len(ring), cr)]); e = two.edges_at(np.array([g])); there = (e.share @ e.rungs)[:, 0]*e.length*(np.abs(e.along[:, 2]) < .12); ends = [there[np.abs(e.middle[:, 2]-z) < 3e-3].sum()/(96*(R+t)*np.sin(np.pi/48)) for z in (z1, z0)]
            q = E > E.max(axis=0) - 40; mean = lambda f, s: 10*np.log10((10**(f[s]/10)).mean(axis=0)); say = []
            for f in (db(field(body(one, np.array(skin)[no]), g)), db(field(two, g))): say.append('  '.join('{:+5.1f} {:+5.1f}'.format(*(mean(f, s)-mean(E, s))) for s in ((deg >= x) & (deg < y) for x, y in sectors)) + f' | {100*(np.abs(f-E)[q] <= 3).mean():3.0f}%')
            print(f'  {g:g} GHz, tube {"coated" if cb else "metal "}, ring {"coated" if cr else "metal "}, {w*1e3:4.0f} mm = {w*g/.299792458:5.2f} wavelengths, ends {ends[0]:.2f} {ends[1]:.2f}: {say[0]}  /  {say[1]}', flush=True)
