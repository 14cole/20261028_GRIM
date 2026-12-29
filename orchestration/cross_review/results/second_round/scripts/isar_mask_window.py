"""In the window: a 0.5 deg sweep joined with a 0.1 deg sweep of 10..20 deg; ISAR, Mask Cut, rectangle, Finish Cut. Level of the masked 0 dBsm target in the new dataset."""
import sys
from isar_gui import *
from isar_kit import *
from GRIM_Backend.datasets.grid import RcsGrid
A, B = [(.3, .2, 0., .3)], [(-.35, -.3, 0., 1.)]
f = np.arange(9, 10.001, .04)
def ch(az): return grid(az, 0., f, field_canon(A + B, az, f), pols=('VV',))
window._show_isar_workspace(); choose(window.combo_isar_units, 'm')
C_, N_ = ch(np.arange(-20, 20.01, .5)), ch(np.arange(10, 20.01, .1))
add('coarse', C_); add('coarse and fine', RcsGrid.join_many(C_, N_))
for r_ in (0, 1):
    for b, view in ((window.btn_isar_image, 'ISAR'), (window.btn_isar_composite, 'Composite')):
        for inc in (True, False):
            rows(r_); sel(window.list_freq, None); sel(window.list_az, None); sel(window.list_elev, [0]); sel(window.list_pol, [0])
            window._isar_meshes = []; b.click(); p.pump(ready, what='image'); p.pump()
            con = window._isar_meshes[0]._grim_image_record.metadata['band']['image_contract']; bx, by = np.array(con['cross_range_basis'][:2]), np.array(con['range_basis'][:2])
            x, y = bx @ A[0][:2], by @ A[0][:2]; window.btn_mask_cut.click(); panel = window._mask_cut_panel; p.pump(lambda: not panel.runner.busy, what='source')
            panel.operation.setCurrentIndex(0 if inc else 1); panel.shape.setCurrentIndex(1); p.pump(); ev = lambda x, y: type('E', (), dict(xdata=x, ydata=y))()
            panel._rectangle(ev(x - .25, y - .25), ev(x + .25, y + .25)); note = panel.message.text(); n = window.table.rowCount(); panel._finish(); p.pump(lambda: not panel.runner.busy, what='cut'); p.pump()
            rows(n); ds = window.active_dataset; az = np.asarray(ds.azimuths); G = np.asarray(ds.rcs)[:, 0, :, 0]/np.sqrt(4*np.pi); a, w = field_canon(A, az, f), field_canon(B, az, f)
            out = []
            for lo, hi in ((-17, -5), (-5, 9), (11, 17)):
                k = (az >= lo) & (az <= hi); s = (slice(None), slice(4, -4)); c = np.linalg.lstsq(np.stack([a[k][s].ravel(), w[k][s].ravel()], 1), G[k][s].ravel(), rcond=None)[0]; out.append(f'{lo}..{hi} deg {20*np.log10(abs(c[0]) + 1e-9):+.1f} dB')
            print(f'{window.table.item(n, 0).text()[:60]:60s} from {view}: masked target reads {", ".join(out)} | panel says {note!r} / {panel.message.text()!r} | {status()[:200]}', flush=True)
            if r_ and inc and view == 'ISAR':
                sel(window.list_az, None); sel(window.list_freq, [12]); window._plot_controls_by_tab['plotting']['azimuth_rect'].click(); p.pump(lambda: not window._ordinary_plot_pending); window.grab().save('mask_win_include.png'); window._show_isar_workspace(); p.pump()
p.problems.clear(); p.finish()
