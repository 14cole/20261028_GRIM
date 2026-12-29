"""Findings P17, P21, P22 of the second Codex report on PPT, repeated in GRIM's window. p17.py CHECKOUT OUT"""
from win import *
from GRIM_Backend.datasets.grid import RcsGrid as _Grid
units = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'Hz', 'rcs_log_unit': 'dBsm', 'rcs_linear_quantity': 'sigma_3d'}
def make(name, f, power): _Grid(np.arange(0., 360., 30.), [0.], np.asarray(f, float), ['VV'], np.sqrt(np.tile(np.asarray(power, float), (12, 1)))[:, None, :, None] + 0j, units=units).save(str(FILES / f'{name}.grim'))
f, g = 10e9, 11e9; make('dense', [f, f + 500, g], [1, 100, 1e4]); make('sparse', [f, g], [1, 1e4]); make('S', [f, g], [1, 1]); make('O', [f + 800, g], [1, 1]); make('T', [f, f + 1200, g], [1, 1, 1])
load(*[FILES / f'{n}.grim' for n in ('sparse', 'dense', 'S', 'O', 'T')]); tab = W.main_tabs; tab.setCurrentIndex([tab.tabText(k) for k in range(tab.count())].index('PPT')); p.pump(); wait(); ppt = W.ppt_workspace
ids = {ppt._catalog[k].name if hasattr(ppt._catalog[k], 'name') else str(k): k for k in ppt._catalog} if hasattr(ppt, '_catalog') else {}; print('datasets', list(ids))
rows = {ppt.dataset_list.item(i).text().split('\n')[0].strip(): i for i in range(ppt.dataset_list.count())}; print('list', list(rows))
def order(*names):
    """These datasets are checked, in this order from the top."""
    q = ppt.dataset_list; q.blockSignals(True)
    for k, n in enumerate(names):
        i = [i for i in range(q.count()) if n == q.item(i).text().split('\n')[0].strip().removesuffix('.grim')][0]; q.insertItem(k, q.takeItem(i))
    q.blockSignals(False)
    for i in range(q.count()): q.item(i).setCheckState(Qt.Checked if i < len(names) else Qt.Unchecked)
    p.pump(); wait()
def chosen(): return [ppt.frequency_list.item(i).text() for i in range(ppt.frequency_list.count()) if ppt.frequency_list.item(i).checkState() == Qt.Checked]
def listed(): return ppt.frequency_list.count()
def levels():
    ok = ppt.build_preview(); p.pump(); out = []
    def plots(thing, depth=0):
        if hasattr(thing, 'series') and hasattr(thing, 'x_limits'): yield thing; return
        if isinstance(thing, (tuple, list)):
            for part in thing: yield from plots(part, depth + 1)
        elif depth < 6 and hasattr(thing, '__dataclass_fields__'):
            for name in thing.__dataclass_fields__: yield from plots(getattr(thing, name), depth + 1)
    return ok, [[round(float(s.y[0]), 1) for s in q.series] for q in plots(ppt._preview_plan)]
def notice(): return [l.text()[:160] for l in ppt.findChildren(QtWidgets.QLabel) if 'requenc' in l.text() and ('left out' in l.text() or 'not in' in l.text() or 'hidden' in l.text() or 'share' in l.text())]
ppt.set_plot_kind('azimuth_rect'); order('dense'); [ppt.frequency_list.item(i).setCheckState(Qt.Checked if i else Qt.Unchecked) for i in range(listed())]; p.pump(); print('P21 dense alone', chosen(), levels()); order('sparse', 'dense'); print('   sparse above it', chosen(), levels(), notice()); order('dense', 'sparse'); print('   dense above it', chosen(), levels(), notice())
for names in (('S', 'O', 'T'), ('O', 'S', 'T'), ('T', 'O', 'S')): order(*names); [ppt.frequency_list.item(i).setCheckState(Qt.Checked) for i in range(listed())]; p.pump(); print('P22', names, 'offered', listed())
path = [e for e in ppt.findChildren(QtWidgets.QLineEdit) if 'pptx' in e.text().lower() or 'potx' in e.text().lower()]; print('P17 template fields', [(e.objectName(), e.text()[-40:]) for e in path][:4])
done()
