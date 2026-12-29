"""thin_layers.py CHECKOUT GHZ [mm ...]: a metal tube with a thin layer of its own that ends flush with the rear face, 0.1 m long at the rear or over the whole tube, against the same shape as one solid. The layer touches the tube, or its hole is a little wider."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
tree, ghz = sys.argv[1], float(sys.argv[2]); thick = [float(x)/1e3 for x in sys.argv[3:]] or [.2e-3, .5e-3, 1e-3, 1.5e-3, 2e-3, 3e-3]
src = pathlib.Path(__file__).with_name('rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; keep = sys.argv; sys.argv = ['x', tree, '0', '0']; exec(src); sys.argv = keep
L, R, H = 2., .1, 1.6; rho = (R*R+(L-H)**2)/(2*R); nose = [(0. if i == 0 else float(np.sqrt(max(rho*rho-(z-H)**2, 0))-(rho-R)), z) for i, z in enumerate(np.linspace(L, H, 13))]; nose[-1] = (R, H)
turn = 2*np.pi*(np.arange(36)+.25)/36; a = np.radians(np.r_[np.arange(.5, 30., 1.), np.arange(30, 180, 4.)]); looks = np.stack([np.sin(a), 0*a, np.cos(a)], 1); deg = np.degrees(a); n = deg < 30
part = lambda t: MeshBody(MeshShape(t), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2]; level = lambda f: 10*np.log10(4*np.pi*(np.abs(f[n])**2).mean(0)); solid = lambda l: revolve(l, turn, .2)[0]
tube = solid(nose+[(R, 0.), (0., 0.)]); print(f'{tree.rsplit("/", 1)[-1]}, {ghz:g} GHz: average 0 to 30 degrees from the nose, two solids less one solid, both polarizations, and looks within 3 dB of it there')
for t in thick:
    for place, z1 in (('0.1 m long', .1), ('whole tube', H)):
        f1 = part(solid(nose+([(R, z1)] if z1 < H else [])+[(R+t, z1), (R+t, 0.), (0., 0.)])); said = []
        for off in (0., 1e-4, 3e-4, 1e-3):
            if off > .8*t: continue
            f2 = part(np.concatenate([tube, solid([(R+off, z1), (R+t, z1), (R+t, 0.), (R+off, 0.), (R+off, z1)])])); d = level(f2)-level(f1); said.append(f'{off*1e3:.1f} mm off {d[0]:+.1f}/{d[1]:+.1f} dB {(np.abs(20*np.log10(np.abs(f2)/np.abs(f1)))[n] < 3).mean():.0%}')
        print(f'  {t*1e3:.1f} mm, {place}: '+'; '.join(said), flush=True)
