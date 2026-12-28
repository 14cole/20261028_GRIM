"""Another program with files to drag, for explorer_drag.py: a list of the files of a folder, which are copied, moved, or linked as the target
asks. As Explorer does, it removes a file that was moved. drag_source.py FOLDER LEFT ANSWER"""
import sys
from pathlib import Path

from PySide6.QtCore import QMimeData, Qt, QTimer, QUrl
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import QApplication, QListWidget

folder, left, answer = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])


class Files(QListWidget):
    def startDrag(self, _actions):
        file = folder / self.currentItem().text()
        drag, data = QDrag(self), QMimeData()
        data.setUrls([QUrl.fromLocalFile(str(file))])
        drag.setMimeData(data)
        done = drag.exec(Qt.DropAction.CopyAction | Qt.DropAction.MoveAction | Qt.DropAction.LinkAction, Qt.DropAction.CopyAction)
        if done == Qt.DropAction.MoveAction:
            file.unlink(missing_ok=True)


app = QApplication(sys.argv[:1])
files = Files()
files.setDragEnabled(True)
files.addItems(sorted(each.name for each in folder.iterdir()))
files.setGeometry(left, 60, 300, 300)
files.show()


def tell():
    rows = []
    for number in range(files.count()):
        at = files.viewport().mapToGlobal(files.visualItemRect(files.item(number)).center())
        rows.append(f'{files.item(number).text()}|{left + 30}|{at.y()}')
    answer.write_text('\n'.join([*rows, 'ready']))


QTimer.singleShot(800, tell)
app.exec()
