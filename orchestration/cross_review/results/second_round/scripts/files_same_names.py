"""Compare with two saved results of the same name from two folders (v1/ship.grim, v2/ship.grim): can they be told apart? And what if the compared file is built again?"""
from files_kit import *
import files_kit as kit
panel, space = assembly(); kit.panel, kit.space = panel, space
rc = space.response_comparison
def quiet(): p.pump(lambda: rc._thread is None and not panel.job_is_running(), 60); time.sleep(.05); p.pump(lambda: rc._thread is None, 60)
def table(): return [[rc.table.item(r, c).text() for c in range(rc.table.columnCount()) if rc.table.item(r, c)] + [rc.table.item(r, 0).toolTip()] for r in range(rc.table.rowCount())]
place = vehicle('ex'); build(); quiet()
for v, factor in (('v1', 3.0), ('v2', 0.3)):
    (D / v).mkdir()
    with np.load(place / 'rocket_vehicle.grim', allow_pickle=False) as a: c = {k: a[k] for k in a.files}
    for k in c:
        if k == 'rcs_complex': c[k] = (c[k] * factor).astype(c[k].dtype)
        elif k == 'rcs_power': c[k] = (c[k] * factor ** 2).astype(c[k].dtype)
    with open(D / v / 'ship.grim', 'wb') as out: np.savez(out, **c)
from PySide6.QtWidgets import QFileDialog
was = QFileDialog.getOpenFileName
for v in ('v1', 'v2'):
    QFileDialog.getOpenFileName = staticmethod(lambda *a, v=v, **k: (str(D / v / 'ship.grim'), '')); rc.add_variant(); quiet()
QFileDialog.getOpenFileName = was
for r in table(): print(r)
rc.save_table.clicked  # there
window.resize(1500, 900); space.viewer_tabs.setCurrentWidget(rc); p.pump(); quiet(); window.grab().save('compare.png')
build('Yes'); quiet(); print('after another build:', [r[0] for r in table()])
done()
