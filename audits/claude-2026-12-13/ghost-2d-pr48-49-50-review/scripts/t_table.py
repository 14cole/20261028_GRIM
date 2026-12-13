import sys, numpy as np, csv
from gh import run; from scene import ghost_text
P49 = sys.argv[1]; M = P49 + '/ghost_backend/geometry/geometries/material_examples'
def table(path):
    rows = [r for r in csv.reader(l for l in open(path, encoding='utf-8-sig') if l.strip() and not l.startswith('#'))]
    return rows[0], np.array(rows[1:], float)
hz, z = table(M + '/surface_impedance.csv'); hm, m = table(M + '/radome_material.csv'); print(hz, hm)
B0 = (-.12, -.045, -.022, .032, 3.4-.08j, 1+0j); B1 = (.055, .115, -.025, .028, 2.2-.18j, 1.1-.015j)
ANG = [7., 46., 84., 171., 217.]; freqs = [.9, 1.0, 1.13]
base = ghost_text([B0, B1], [(-.045, .055, 120-35j)], 0., n=8)
tab = base.replace('10 constant 120 -35 0 0', '10 surface_impedance.csv').replace('1 3.4 -0.08 1 0', '1 radome_material.csv')
r = run(P49, tab, freqs, ANG, extra=dict(solve=dict(material_base_dir=M)))
print('multi-frequency table run:', r.get('error'), r.get('dense_largest_system'))
def interp(tbl, f):
    fx = tbl[:, 0]*(1e-9 if fx_hz else 1); return [np.interp(f, fx, tbl[:, i]) for i in range(1, tbl.shape[1])]
for i, f in enumerate(freqs):
    fx_hz = z[:, 0].max() > 1e3; zr, zi = interp(z, f); fx_hz = m[:, 0].max() > 1e3; er, ei, mr, mi = interp(m, f)
    one = ghost_text([B0[:4] + (complex(er, ei), complex(mr, mi)), B1], [(-.045, .055, complex(zr, zi))], 0., n=8)
    s = run(P49, one, f, ANG)
    print('%.2f GHz Zs=%.4g%+.4gj eps=%.4g%+.4gj mu=%.4g%+.4gj : table-vs-constant VV %.1e HH %.1e' % (f, zr, zi, er, ei, mr, mi,
          np.max(abs(r['VV'][i]-s['VV'][0]))/np.max(abs(s['VV'][0])), np.max(abs(r['HH'][i]-s['HH'][0]))/np.max(abs(s['HH'][0]))))
r2 = run(P49, tab, [1.5], ANG, extra=dict(solve=dict(material_base_dir=M))); print('outside table range:', (r2.get('error') or 'ACCEPTED')[:160])
