"""The same in GRIM's window with its own Round tool: a clean 33.3 MHz sweep, frequencies rounded to two decimals, then ISAR."""
import sys
from plot_gui import *
import plot_kit as kit
t = 8 + np.arange(121)/30.; az = np.arange(-10, 10.01, .5)
g = kit.grid(az, t, kit.field([(0., 0., -10, 0.), (.2, 1.2, 0, .5)], az, t)); path = p.work/'clean.grim'; g.save(str(path)); load(path); rows(0)
print([n for n in dir(w) if 'round' in n.lower()])
def ok(d):
    for s in d.findChildren(QtWidgets.QSpinBox): print('   ', s.objectName(), s.value(), end=' ')
    print([c.text() for c in d.findChildren(QtWidgets.QCheckBox)], [c.itemText(i) for c in d.findChildren(QtWidgets.QComboBox) for i in range(c.count())])
    for c in d.findChildren(QtWidgets.QCheckBox): c.setChecked('req' in c.text())
    for s in d.findChildren(QtWidgets.QSpinBox): s.setValue(2)
    for s in d.findChildren(QtWidgets.QDoubleSpinBox): s.setValue(2)
    for s in d.findChildren(QtWidgets.QComboBox): s.setCurrentText('2')
    for s in d.findChildren(QtWidgets.QLineEdit): s.setText('2')
    print('   params', d.get_params()); return 1
p.on_dialog['RoundDialog'] = ok
n = w.table.rowCount(); w.btn_round.click() if hasattr(w, 'btn_round') else None; p.pump(lambda: w.table.rowCount() > n, what='round', timeout=20); wait()
print(names(), np.asarray(ds(n).frequencies)[:4], say()[:200])
w._show_isar_workspace(); choose(w.combo_isar_units, 'm')
for r in (0, n):
    rows(r); pick(); w._plot_isar_image(composite=False); wait(); print(names()[r], 'x', np.round(w.plot_ax.get_xlim(), 2), 'y', np.round(w.plot_ax.get_ylim(), 2), '|', say()[-140:])
end()
