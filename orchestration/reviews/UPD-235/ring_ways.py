"""ring_ways.py CHECKOUT GHZ [mm ...]: one metal ring on a metal tube: how it touches (hole as wide as the tube, 0.3 or 0.9 mm wider, 5 mm narrower) and where it sits (on one tube; its rear face in line with the joint of two tube solids; over that joint; at the rear end), against the same shape as one solid, 0 to 30 degrees and all around."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
tree, ghz = sys.argv[1], float(sys.argv[2]); thick = [float(x)/1e3 for x in sys.argv[3:]] or [.4e-3, 1e-3, 2e-3, 5e-3, 15e-3]
src = pathlib.Path(__file__).with_name('rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; keep = sys.argv; sys.argv = ['x', tree, '0', '0']; exec(src); sys.argv = keep
L, R, H = 2., .1, 1.6; rho = (R*R+(L-H)**2)/(2*R); nose = [(0. if i == 0 else float(np.sqrt(max(rho*rho-(z-H)**2, 0))-(rho-R)), z) for i, z in enumerate(np.linspace(L, H, 13))]; nose[-1] = (R, H)
turn = 2*np.pi*(np.arange(48)+.25)/48; a = np.radians(np.r_[np.arange(.5, 30., .5), np.arange(30, 180, 2.)]); looks = np.stack([np.sin(a), 0*a, np.cos(a)], 1); deg = np.degrees(a); n = deg < 30
part = lambda t: MeshBody(MeshShape(t), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2]; level = lambda f: 10*np.log10(4*np.pi*(np.abs(f[n])**2).mean(0))
solid = lambda l: revolve(l, turn, .15)[0]
print(f'{tree.rsplit("/", 1)[-1]}, {ghz:g} GHz: average 0 to 30 degrees, both polarizations: two or three solids less one solid, and looks within 3 dB of it near the nose / all around')
for t in thick:
    print(f' ring {t*1e3:.1f} mm:')
    for place, (z1, z0), cut in (('on one tube', (.7, .6), None), ('rear face at the joint', (.7, .6), .6), ('front face at the joint', (.7, .6), .7), ('over the joint', (.7, .6), .65), ('at the rear end', (.1, 0.), None)):
        one = nose+[(R, z1), (R+t, z1), (R+t, z0)]+([(R, z0), (R, 0.)] if z0 else [])+[(0., 0.)]; f1 = part(solid(one)); said = []
        tubes = [solid(nose+[(R, 0.), (0., 0.)])] if cut is None else [solid(nose+[(R, cut), (0., cut)]), solid([(0., cut), (R, cut), (R, 0.), (0., 0.)])]
        for how, hole in (('touches', R), ('0.3 mm off', R+3e-4), ('0.9 mm off', R+9e-4), ('goes in 5 mm', R-5e-3)):
            if hole >= R+t-1e-7: continue
            f2 = part(np.concatenate(tubes+[solid([(hole, z1), (R+t, z1), (R+t, z0), (hole, z0), (hole, z1)])])); off = np.abs(20*np.log10(np.abs(f2)/np.abs(f1))); d = level(f2)-level(f1); said.append(f'{how} {d[0]:+.1f}/{d[1]:+.1f} dB {(off[n] < 3).mean():.0%}/{(off < 3).mean():.0%}')
        print(f'   {place}: '+'; '.join(said), flush=True)
