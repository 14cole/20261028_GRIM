"""Delete, Undo Delete and Delete again, with the bare table steps of the dataset table. Needs only PySide6.

clone: main today, dataset_actions.py line 3353. take: the row keeps its own items. Ends with an exit code other than 0 on a crash.
"""
import subprocess
import sys

STEPS = r'''
import sys
from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import QApplication, QTableWidget, QTableWidgetItem
app = QApplication(['x'])
table = QTableWidget(0, 3)
kind = sys.argv[1]
def remove():
    if kind == 'take':
        kept = [table.takeItem(0, column) for column in range(3)]
    else:
        kept = [table.item(0, column).clone() for column in range(3)]
    table.removeRow(0)
    return kept
for n in range(int(sys.argv[2])):
    table.insertRow(0)
    for column in range(3):
        item = QTableWidgetItem('a')
        item.setData(Qt.UserRole, {'data': [1, 2, 3]})
        table.setItem(0, column, item)
    kept = remove()
    table.insertRow(0)                     # Undo Delete
    for column, item in enumerate(kept):
        table.setItem(0, column, item)
    del kept, item
    remove()                               # delete again
    others = [QObject() for _ in range(20)]
'''
for kind in ('clone', 'take'):
    done = subprocess.run([sys.executable, '-c', STEPS, kind, '30000'], capture_output=True, text=True, timeout=300)
    print(f'{kind:6s} exit code {done.returncode}', done.stderr.strip().split('\n')[0][:120])
