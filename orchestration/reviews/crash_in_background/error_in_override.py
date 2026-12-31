"""error_in_override.py [KIND]: an error in showEvent, a method that Qt calls. No line of GRIM in it.

Without KIND each kind runs in a process of its own, and how it ended is told. With Python 3.11, PySide6 ends the program without a
message if compiled code raised the error; an error of "raise" in Python code, and any error with Python 3.12 or later, is only told.
"""
import os
import subprocess
import sys

KINDS = {
    'raise in Python': "raise ValueError('told')",
    'attribute that is missing': "self.nothing_like_this",
    'division by zero': "1 / 0",
    'number that cannot be read': "int('abc')",
    'index beyond the end': "[][3]",
    'length of None': "len(None)",
    'widget that is deleted': "w = QWidget(); delete(w); w.width()",
}
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')


def one(kind):
    from PySide6.QtWidgets import QApplication, QWidget
    from shiboken6 import delete

    class Window(QWidget):
        def showEvent(self, event):
            exec(KINDS[kind], {'QWidget': QWidget, 'delete': delete, 'self': self})

    app, window = QApplication([]), Window()
    try:
        window.show()
    except Exception as error:              # Python called it here. In GRIM Qt does, and the error goes to the console
        print(f'told: {type(error).__name__}')
    app.processEvents()


def all_of_them():
    import PySide6
    print(f'PySide6 {PySide6.__version__}, Python {sys.version.split()[0]}, {sys.platform}')
    for kind in KINDS:
        ran = subprocess.run([sys.executable, os.path.abspath(__file__), kind], capture_output=True, text=True)
        told = [line for line in ran.stdout.splitlines() if line.startswith('told')]
        print(f'   {kind:28s}' + (told[0] if ran.returncode == 0 and told else f'CRASH, exit code {ran.returncode}'), flush=True)


if __name__ == '__main__':
    one(sys.argv[1]) if len(sys.argv) > 1 else all_of_them()
