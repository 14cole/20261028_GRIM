"""one_ring.py CHECKOUT [GHZ] [mm ...]: a rocket body with ONE ring of its own on the tube, against the same shape as one solid and against GHOST's exact solution of the outline, 0 to 30 degrees from the nose. The ring touches the tube; metal or 377 ohm on either."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
tree = sys.argv[1]; ghz = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; thick = [float(x)/1e3 for x in sys.argv[3:]] or [.5e-3, 2e-3, 5e-3, 13e-3, 25e-3]
src = pathlib.Path(__file__).with_name('rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; keep = sys.argv; sys.argv = ['x', tree, '0', '0']; exec(src); sys.argv = keep
from GRIM_Backend.po.calculation import round_body as rb
Z = np.array([[1.]]); L, R, H = 2., .1, 1.6; rho = (R*R+(L-H)**2)/(2*R); nose = [(0. if i == 0 else float(np.sqrt(max(rho*rho-(z-H)**2, 0))-(rho-R)), z) for i, z in enumerate(np.linspace(L, H, 13))]; nose[-1] = (R, H)
turn = 2*np.pi*(np.arange(48)+.25)/48; a = np.radians(np.r_[np.arange(.5, 30., .5), np.arange(30, 180, 2.)]); looks = np.stack([np.sin(a), 0*a, np.cos(a)], 1); deg = np.degrees(a)
part = lambda t, c: MeshBody(MeshShape(t, skin=c), bounces=1).fields(looks, [ghz], workers=1, impedance=Z)[:, 0, :2]
level = lambda f, s: 10*np.log10(4*np.pi*(np.abs(f[s])**2).mean(0))
print(f'{tree.rsplit("/", 1)[-1]}, {ghz:g} GHz. Average 0 to 30 degrees from the nose, dBsm, both polarizations')
for t in thick:
    for cb, cr in ((0, 0), (1, 0), (0, 1)):
        z1, z0 = .7, .6; line = nose+[(R, z1), (R+t, z1), (R+t, z0), (R, z0), (R, 0.), (0., 0.)]; skin = [cb]*(len(nose)-1)+[cb, cr, cr, cr, cb, cb]; one, no = revolve(line, turn, .15); tube = revolve(nose+[(R, 0.), (0., 0.)], turn, .15)[0]; ring = revolve([(R, z1), (R+t, z1), (R+t, z0), (R, z0), (R, z1)], turn, .15)[0]
        f1, f2 = part(one, np.array(skin)[no]), part(np.concatenate([tube, ring]), np.r_[np.full(len(tube), cb), np.full(len(ring), cr)]); n = deg < 30
        ex = rb.solved_fields(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), np.array(line, float), np.array(skin), 1., 0., 48), looks, [ghz], impedance=np.r_[np.zeros((1, 1)), Z].astype(complex))[:, 0, :2]; to = lambda f: f'{(np.abs(20*np.log10(np.abs(f[n])/np.abs(ex[n]))) < 3).mean():.0%}'
        off = np.abs(20*np.log10(np.abs(f2)/np.abs(f1))); print(f'  ring {t*1e3:5.1f} mm, tube {"377 ohm" if cb else "metal  "}, ring {"377 ohm" if cr else "metal  "}: exact {level(ex, n).round(1)}; one solid {level(f1, n).round(1)} {to(f1)}, two solids {level(f2, n).round(1)} {to(f2)} of the looks within 3 dB of it; two against one {(off[n] < 3).mean():.0%}', flush=True)
