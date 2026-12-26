"""A SENTRi table (phi 0..355) and a PO run, both read from their files, side by side in Plotting: sentri_beside_po.py [signed]

The PO run has the azimuths that the tab proposes (0..355), or with "signed" -180..175.

The SENTRi table holds the PO levels, but 20 dB more for phi from 185 to 355 (one side of the body)."""
import os, sys
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
from window import *
from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh
d = str(work)
v = np.array([[x, y, z] for x in (-.5, .5) for y in (-1., 1.) for z in (-.2, .2)]); q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
with open(d+'/box.stl', 'w') as f:
    f.write('solid box\n')
    for a, b, c, e in q:
        for t in ((a, b, c), (a, c, e)):
            f.write(' facet normal 0 0 0\n  outer loop\n'+''.join('   vertex {} {} {}\n'.format(*v[i]) for i in t)+'  endloop\n endfacet\n')
    f.write('endsolid box\n')
az = np.arange(0, 360, 5.); fr = [1., 1.1]; SIGNED = 'signed' in sys.argv
estimate_body_from_mesh(d+'/box.stl', units='meters', output_grim=d+'/po.grim', frequencies_ghz=fr, azimuths_deg=az, elevations_deg=[0.])
po = RcsGrid.load(d+'/po.grim'); pols = [str(p) for p in po.polarizations]; field = np.asarray(po.rcs)
columns = {'pp': 'HH', 'tt': 'VV', 'pt': 'HV', 'tp': 'VH'}
lines = ['freq_MHz,theta_deg,phi_deg,'+','.join(f'rcs_{p}_dBsm,efield_phase_{p}_deg' for p in columns)]
for j, g in enumerate(fr):
    for i, phi in enumerate(az):
        cells = [1000*g, 90., phi]
        for name in columns.values():
            x = field[i, 0, j, pols.index(name if name in pols else 'VH')]*(10. if phi > 180 else 1.); x = x if abs(x) > 1e-9 else 1e-9
            cells += [20*np.log10(abs(x)), np.degrees(np.angle(x))]
        lines.append(','.join(repr(float(c)) for c in cells))
open(d+'/sentri.csv', 'w').write('\n'.join(lines)+'\n')
se = RcsGrid.read_SENTRi(d+'/sentri.csv').convert_sentri_elevation_to_grim()
if SIGNED:
    estimate_body_from_mesh(d+'/box.stl', units='meters', output_grim=d+'/signed.grim', frequencies_ghz=fr, azimuths_deg=az-180, elevations_deg=[0.]); po = RcsGrid.load(d+'/signed.grim')
for n, g in (('PO', po), ('SENTRi', se)): a = np.asarray(g.azimuths); print(n, 'azimuths', a[0], a[1], '...', a[-1], '| elevations', np.asarray(g.elevations), '| channels', list(g.polarizations))


def text_of(w):
    out = []
    for ax in w.plot_figure.axes: out += [ax.get_title()] + [t.get_text() for t in ax.texts]
    return ' / '.join(x.replace('\n', ' ; ') for x in out if x)


for first, second in ((0, 1), (1, 0)):
    names = ['SENTRi', 'PO']; w = open_window(); add(w, se, 'SENTRi'); add(w, po, 'PO'); choose_rows(w, first, second); w.table.setCurrentCell(first, 0, QItemSelectionModel.NoUpdate); settle(w)
    print(f'=== chosen first: {names[first]}; list of azimuths {w.list_az.item(0).text()} ... {w.list_az.item(w.list_az.count()-1).text()}')
    pick(w.list_pol, [0]); w.list_az.selectAll(); pick(w.list_freq, [0]); pick(w.list_elev, [0]); settle(w, .3)
    for name in ('_plot_azimuth_rect', '_plot_azimuth_polar'):
        w.status.clearMessage(); getattr(w, name)(); settle(w, .8)
        print(name, [(l.get_label()[:40], len(l.get_xdata()), 'finite', int(np.isfinite(np.asarray(l.get_ydata(), float)).sum())) for ax in w.plot_figure.axes for l in ax.lines if len(l.get_xdata()) > 2], '|', w.status.currentMessage()[:250])
    w.status.clearMessage(); w._plot_compare(); settle(w, .8); print('RF Compare |', text_of(w)[:400], '|', w.status.currentMessage()[:250])
    for i in range(w.list_freq.count()): w.list_freq.item(i).setSelected(True)
    settle(w, .3); w.status.clearMessage(); w._plot_delta_map(); settle(w, .8); print('Delta Map |', text_of(w)[:300], '|', w.status.currentMessage()[:250])
    w.close(); settle(w, .1)
sys.stdout.flush(); os._exit(0)
