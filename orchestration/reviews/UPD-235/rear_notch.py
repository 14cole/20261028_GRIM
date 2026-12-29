"""rear_notch.py CHECKOUT [GHZ] [trial]: a rocket of touching solids whose rear corner is a small notch of two solids: a ring that ends a little before the rear face, or a motor case that stands a little out of the tube. Both corners of the notch lie closer than a tenth of a wavelength, so one solid counts them as one edge.
For several depths and heights: how much of the rear edge counts in one solid and in the assembly (1 = a whole edge), and the averages 0 to 30 degrees from the nose, assembly less one solid (VV, HH), and the looks 0 to 180 degrees within 3 dB. trial: with notch_trial.py."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
trial = 'trial' in sys.argv; tree, *rest = [x for x in sys.argv[1:] if x != 'trial']; ghz = float(rest[0]) if rest else 1.5; D = pathlib.Path(__file__).parent; sys.path.insert(0, str(D)); src = (D/'rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; sys.argv = ['x', tree, '1', '0']; exec(src)
if trial: import notch_trial; from GRIM_Backend.po.calculation import joints; notch_trial.apply(joints)
R, H = .1, 1.6; turn = 2*np.pi*(np.arange(36)+.25)/36; f = lambda l: revolve(l, turn, .15)[0]; tip = [(0., H+.4)]+[(R*(1-(1-t)**2), H+.4*(1-t)) for t in np.linspace(.1, .9, 9)]+[(R, H)]
a = np.radians(np.arange(.7, 180., 2.)); deg = np.degrees(a); looks = np.stack([np.sin(a)*np.cos(.1), np.sin(a)*np.sin(.1), np.cos(a)], 1); lost = count = 0
for kind in ('ring before the rear', 'motor stands out'):
    for depth in (.0002, .0005, .002, .005, .01, .015, .03):
        for high in (.002, .008, .015):
            if kind.startswith('ring'): one = tip+[(R, .1+depth), (R+high, .1+depth), (R+high, depth), (R, depth), (R, 0.), (0., 0.)]; parts = [tip+[(0., H)], [(0., H), (R, H), (R, 0.), (0., 0.)], [(R, .1+depth), (R+high, .1+depth), (R+high, depth), (R, depth), (R, .1+depth)]]
            else: r = R-high; one = tip+[(R, 0.), (r, 0.), (r, -depth), (0., -depth)]; parts = [tip+[(0., H)], [(0., H), (R, H), (R, 0.), (r, 0.), (r, .5), (0., .5)], [(0., .5), (r, .5), (r, -depth), (0., -depth)]]
            got, level = [], []
            for t in (f(one), np.concatenate([f(l) for l in parts])):
                b = MeshBody(MeshShape(t), bounces=1); e = b.edges_at(np.array([ghz])); s = (e.share @ e.rungs)[:, 0]; near = (e.middle[:, 2] < depth+.001) & (np.hypot(*e.middle[:, :2].T) > R-high-.002); got.append(float((s*e.length/np.hypot(*e.middle[:, :2].T))[near].sum()/2/np.pi)); level.append(np.abs(b.fields(looks, np.array([ghz]), workers=1)[:, 0, :2])**2)
            nose = 10*np.log10(level[1][deg < 30].mean(0)/level[0][deg < 30].mean(0)); off = np.abs(10*np.log10(np.maximum(level[1], 1e-12)/np.maximum(level[0], 1e-12))); bad = abs(got[1]-got[0]) > .2; lost += bad; count += 1
            print(f'{tree.rsplit("/", 1)[-1]}, {ghz:g} GHz, {kind}, {depth*1e3:g} mm deep, {high*1e3:g} mm high: rear edge {got[0]:.2f} in one solid, {got[1]:.2f} in the assembly; nose {nose[0]:+.1f} / {nose[1]:+.1f} dB, {np.mean(off <= 3):.0%} within 3 dB{"   <--" if bad else ""}', flush=True)
print(f'=== {tree.rsplit("/", 1)[-1]}: another rear edge than in one solid in {lost} of {count}')
