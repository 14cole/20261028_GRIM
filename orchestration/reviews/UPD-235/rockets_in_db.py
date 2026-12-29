"""rockets_in_db.py CHECKOUT SEED GHZ NUMBER... [trial]: rockets of rings_and_coatings.py by their number, bare metal, the assembly of touching solids against the same outline as one solid, without bounces.
Printed: share of looks within 3 dB of the one solid (91 looks, 0 to 180 degrees from the nose, VV and HH), and the difference of the averages (VV/HH) 0 to 30 degrees from the nose, 60 to 120, and 150 to 180."""
import sys, warnings; warnings.simplefilter('ignore')
import numpy as np, pathlib
args = [x for x in sys.argv[1:] if x != 'trial']; tree, seed, ghz, numbers = args[0], int(args[1]), float(args[2]), [int(x) for x in args[3:]]; trial = 'trial' in sys.argv
D = pathlib.Path(__file__).parent; sys.path.insert(0, str(D)); src = (D/'rings_and_coatings.py').read_text().split("\nif __name__ == '__main__':")[0]; sys.argv = ['x', tree, str(seed), '0']+(['trial'] if trial else []); exec(src)
a = np.radians(np.r_[np.arange(.7, 180., 2.)]); looks = np.stack([np.sin(a)*np.cos(.1), np.sin(a)*np.sin(.1), np.cos(a)], 1); deg = np.degrees(a)
for k in numbers:
    one, many, text = design(np.random.default_rng([seed, k])); got = []
    for t, c in (one, many): got.append(np.abs(MeshBody(MeshShape(t), bounces=1).fields(looks, np.array([ghz]), workers=1)[:, 0, :2])**2*4*np.pi)
    p, q = got; d = 10*np.log10(np.maximum(q, 1e-12)/np.maximum(p, 1e-12)); mean = lambda x, lo, hi: 10*np.log10(x[(deg >= lo) & (deg <= hi)].mean(0))
    print(f'{tree.rsplit("/", 1)[-1]}{" trial" if trial else ""}, {ghz:g} GHz, rocket {k}: {np.mean(np.abs(d) <= 3):4.0%} within 3 dB; '+'; '.join(f'{name} {" / ".join(f"{x:+.1f}" for x in mean(q, lo, hi)-mean(p, lo, hi))} dB (one solid {" / ".join(f"{x:.0f}" for x in mean(p, lo, hi))})' for name, lo, hi in (('nose', 0, 30), ('side', 60, 120), ('tail', 150, 180)))+f' | {text}', flush=True)
