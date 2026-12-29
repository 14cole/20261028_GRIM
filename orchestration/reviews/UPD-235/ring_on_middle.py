"""ring_on_middle.py CHECKOUT [trial]: a rocket of three solids that touch exactly (nose, tube, tail, flat faces), with a low metal ring exactly around the middle one. As one solid the ring's two rims are a low step and no edges.
For rings of several heights, places and numbers of sides: how much of the ring's two outer rims counts in the assembly at 1.5 GHz (0 = as in one solid, 1 = a whole edge), and the averages 0 to 30 degrees from the nose, assembly less one solid, at 1.5 and 4 GHz (VV, HH). trial: with ties_trial.py."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
tree = sys.argv[1]; keep = sys.argv; D = pathlib.Path(__file__).parent; sys.path.insert(0, str(D)); src = (D/'rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; sys.argv = ['x', tree, '1', '0']+(['trial'] if 'trial' in keep else []); exec(src)
R, H = .1, 1.6; nose = [(0., H+.4)]+[(R*(1-(1-t)**2), H+.4*(1-t)) for t in np.linspace(.1, .9, 9)]+[(R, H)]; a = np.radians(np.arange(.7, 30., 1.)); looks = np.stack([np.sin(a)*np.cos(.1), np.sin(a)*np.sin(.1), np.cos(a)], 1); wrong = count = 0
for sides in (24, 36, 48):
    turn = 2*np.pi*(np.arange(sides)+.25)/sides; f = lambda l: revolve(l, turn, .15)[0]
    for high in (.0015, .003, .006, .012):
        for z0, z1 in ((.9, .94), (.75, 1.05)):
            one = f(nose+[(R, z1), (R+high, z1), (R+high, z0), (R, z0), (R, 0.), (0., 0.)]); many = np.concatenate([f(nose+[(0., H)]), f([(0., H), (R, H), (R, .6), (0., .6)]), f([(0., .6), (R, .6), (R, 0.), (0., 0.)]), f([(R, z1), (R+high, z1), (R+high, z0), (R, z0), (R, z1)])])
            b, c = (MeshBody(MeshShape(t), bounces=1) for t in (one, many)); e = c.edges_at(np.array([1.5])); s = (e.share @ e.rungs)[:, 0]*e.length/2/np.pi/(R+high); r = np.hypot(*e.middle[:, :2].T); got = [float(s[(np.abs(e.middle[:, 2]-z) < 1e-3) & (np.abs(r-R-high) < 1.2e-3)].sum()) for z in (z1, z0)]
            x, y = (10*np.log10(np.mean(np.abs(m.fields(looks, np.array([1.5, 4.]), workers=1)[:, :, :2])**2, 0)) for m in (b, c)); bad = max(got) > .05; wrong += bad; count += 1
            print(f'{tree.rsplit("/", 1)[-1]}{" trial" if "trial" in keep else ""}: {sides} sides, ring {high*1e3:g} mm high, {1e3*(z1-z0):.0f} mm long: its rims count {got[0]:.2f} (front), {got[1]:.2f} (rear); assembly less one solid {" / ".join(f"{q[0]:+.1f}, {q[1]:+.1f}" for q in y-x)} dB', flush=True)
print(f'=== {wrong} of {count} with rims that one solid has not')
