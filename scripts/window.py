import os, sys, time, tempfile
from inputs import *
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
os.environ.setdefault("MPLCONFIGDIR",str(out/"mpl"))
os.environ.setdefault("XDG_CACHE_HOME",str(out/"cache"))
tempfile.tempdir=str(out)
sys.dont_write_bytecode=True
sys.path.insert(0, str(Path('grim').resolve()))
from PySide6.QtCore import QSettings,Qt,QTimer
from PySide6.QtWidgets import *
app=QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
tmp=tempfile.TemporaryDirectory(dir=out)
window=GrimCutWindow(settings=QSettings(str(Path(tmp.name)/'settings.ini'), QSettings.Format.IniFormat))
window.show()
ppt=window.ppt_workspace
def pump(t=.15):
    stop=time.monotonic()+t
    while time.monotonic()<stop:
        app.processEvents()
        time.sleep(.005)
def widgets(w=window):
    for b in w.findChildren(QWidget):
        if b.isVisible() and isinstance(b,(QAbstractButton,QComboBox,QLabel,QTabBar,QLineEdit,QListWidget,QTreeWidget)):
            if isinstance(b,QTabBar): print('tabs',[b.tabText(i) for i in range(b.count())])
            elif isinstance(b,QComboBox): print('combo',[b.itemText(i) for i in range(min(15,b.count()))])
            elif hasattr(b,'text') and b.text(): print(type(b).__name__, b.text()[:150])
            elif isinstance(b,QListWidget): print('list',b.count())
if __name__=='__main__':
    print(base())
    pump()
    widgets()

def button(name,w=window):
    return next(b for b in w.findChildren(QAbstractButton) if b.isVisible() and b.text().startswith(name))
def tab(name):
    for bar in window.findChildren(QTabBar):
        for i in range(bar.count()):
            if bar.tabText(i)==name:
                bar.setCurrentIndex(i)
                pump()
                return
    raise ValueError(name)
messages=[]
def dialogs():
    for d in app.topLevelWidgets():
        if isinstance(d,QDialog) and d.isVisible() and d.isModal():
            text=d.text() if isinstance(d,QMessageBox) else d.windowTitle()
            print('dialog',text,flush=True)
            messages.append(text)
            d.accept()
timer=QTimer()
timer.timeout.connect(dialogs)
timer.start(100)
def load(*paths):
    tab('Plotting')
    QFileDialog.getOpenFileNames=lambda *a,**k:([str(p) for p in paths],'')
    button('Load…').click()
    pump(1)
    tab('PPT')
def choose(prefix):
    for box in ppt.findChildren(QComboBox):
        if box.isVisible():
            for i in range(box.count()):
                if box.itemText(i).startswith(prefix):
                    box.setCurrentIndex(i)
                    pump()
                    return box
    raise ValueError(prefix)
def click(prefix):
    b=button(prefix,ppt)
    assert b.isEnabled(),prefix
    b.click()
    pump(.25)
def lists():
    return ppt.findChildren(QListWidget)
def checks(lst,indices):
    for i in range(lst.count()):
        lst.item(i).setCheckState(Qt.Checked if i in indices else Qt.Unchecked)
    pump()
def png():
    dest=Path(tempfile.mkdtemp(dir=out))
    QFileDialog.getExistingDirectory=lambda *a,**k:str(dest)
    click('Export PNG')
    for _ in range(600):
        files=list(dest.rglob('manifest.json'))
        if files: return files[0]
        pump(.1)
    raise RuntimeError(messages)
