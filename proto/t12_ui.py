"""Offscreen FREDDY only. Inspect visible widgets, no private state."""
import sys,time,os
from pathlib import Path
os.environ.update(XDG_CACHE_HOME=str(Path('home').resolve()), MPLCONFIGDIR=str(Path('home/mpl').resolve()))
sys.path.insert(0,'src/tools/FREDDY')
import ibc.compute
print(ibc.compute.__file__)
assert Path(ibc.compute.__file__).resolve()==Path('src/tools/FREDDY/ibc/compute.py').resolve()
from ibc.ui import ImpedanceGui
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtTest import QTest
app=QApplication([])
w=ImpedanceGui()
w.show()
w.resize(1550,1000)
def tick(s=.2):
    end=time.monotonic()+s
    while time.monotonic()<end:
        app.processEvents()
        time.sleep(.01)
def inspect_page(win=None,labels=True):
    tick()
    win=win or app.activeModalWidget() or w
    ids[:]=[]
    print(win.windowTitle())
    for x in win.findChildren(QWidget):
        if not x.isVisible():continue
        desc=None
        if isinstance(x,QAbstractButton):desc=x.text() or x.toolTip()
        elif isinstance(x,QLineEdit):desc=x.text() or x.placeholderText()
        elif isinstance(x,QComboBox):desc=x.currentText()
        elif isinstance(x,QLabel) and labels:desc=x.text()
        elif isinstance(x,(QListWidget,QTableWidget,QTextEdit,QPlainTextEdit)):desc=type(x).__name__
        elif isinstance(x,QTabBar):desc=[x.tabText(i) for i in range(x.count())]
        elif isinstance(x,QGroupBox):desc=x.title()
        if desc is None:continue
        ids.append(x)
        print(len(ids)-1,type(x).__name__[:6],('*' if x.isEnabled() else '-'),str(desc)[:120])
ids=[]
def hit(i):
    x=ids[i]
    if isinstance(x,QAbstractButton):x.click()
    elif isinstance(x,QListWidget):x.setCurrentRow(0)
    tick()
def enter(i,t):
    x=ids[i]
    assert x.isEnabled()
    x.setFocus()
    if isinstance(x,QLineEdit):
        x.selectAll()
        QTest.keyClicks(x,str(t))
        QTest.keyClick(x,Qt.Key_Tab)
    elif isinstance(x,QComboBox):x.setCurrentText(t)
    elif isinstance(x,QTabBar):x.setCurrentIndex(t)
    elif isinstance(x,QListWidget):x.setCurrentRow(t)
    tick()
def choices(i):
    x=ids[i]
    print([x.itemText(j) if isinstance(x,QComboBox) else x.item(j).text() for j in range(x.count())])
def wait_for_results():
    end = time.monotonic()+180
    while not any(x.isVisible() and x.text()=='Run details' for x in w.findChildren(QAbstractButton)):
        tick(.2)
        assert time.monotonic()<end
    tick(.5)

def export_enabled():
    return next(x.isEnabled() for x in w.findChildren(QAbstractButton)
                if x.isVisible() and x.text()=='Export IBC CSV')

tick()
# Replay at the same Qt window size. Numeric IDs are visible labels only, rebuilt
# on each page via inspect_page. Modal interactions are scheduled via QTimer.
inspect_page()
hit(8)
inspect_page()
choices(13)
guide=ids[12]
topics=ids[13]
texts={}
for j in range(topics.count()):
    topics.setCurrentRow(j)
    tick(.03)
    texts[j]=guide.toPlainText()
for j in [1,6,7,9,12]:print(texts[j])
hit(1)
inspect_page()
enter(11,'8')
enter(13,'12')
def add():
    inspect_page()
    ids[1].setCurrentIndex(1)
    inspect_page()
    for j,v in [(3,'6'),(5,'-1.5'),(7,'1.8'),(9,'-0.8'),(12,'0.100')]:enter(j,v)
    hit(21)

inspect_page();QTimer.singleShot(100,add);hit(24);inspect_page();hit(19);wait_for_results();inspect_page()
QMessageBox.information=lambda win,title,body,*a:print(title,body)
choices(10);hit(27);enter(10,'Frequency curves');hit(15);inspect_page()
def dump(t):
    print([t.horizontalHeaderItem(j).text() for j in range(t.columnCount())])
    print([[t.item(i,j).text() if t.item(i,j) else '-' for j in range(t.columnCount())] for i in range(min(t.rowCount(),3))])

dump(ids[17]);enter(29,0);inspect_page();hit(18);inspect_page()
hit(20);inspect_page();enter(24,'0');enter(26,'0');hit(27);wait_for_results();inspect_page()
dump(ids[18]);hit(29);print(texts[9][3950:]);print(texts[12][-2000:])
enter(10,'Tolerance envelope');inspect_page();dump(ids[18]);choices(13)
enter(10,'Frequency curves');enter(13,'Upper analyzed bound');dump(ids[18]);print(texts[12][1250:2700])
QFileDialog.getSaveFileName=lambda *a,**kw:(str(Path('out/t12_replay_ibc.csv').resolve()),'CSV')
hit(27);tick(1);print(list(Path('out').glob('t12*')))
enter(10,'Tolerance envelope');dump(ids[18]);print(ids[13].currentText(),ids[13].isEnabled());print(texts[12][2650:3520]);enter(30,0);inspect_page();hit(28);wait_for_results();inspect_page()
print("Coating vs angle, export enabled?",export_enabled())
hit(28);choices(10);enter(10,'Coating error map');print('export enabled?',export_enabled());hit(6);inspect_page()
def mix_component(name):
    inspect_page()
    def choose():
        inspect_page()
        enter(4,str(Path(f'cases/t12_{name}.csv').resolve()))
        hit(21)
    QTimer.singleShot(100,choose)
    hit(19)

mix_component('host');mix_component('filler');inspect_page();choices(18)
enter(26,'8');enter(28,'12');enter(30,'2');enter(16,'Wiener parallel — arithmetic laminate');hit(34);tick(2);inspect_page()
choices(32);QFileDialog.getSaveFileName=lambda *a,**kw:(str(Path('out/t12_replay_mix.csv').resolve()),'CSV')
hit(39);tick(3);print(Path('out/t12_replay_mix.csv').read_text()[:440]);print(ids[33].text())
hit(1);inspect_page();enter(10,'Resistance');inspect_page();print('Resistance export available?',export_enabled())
enter(30,0);inspect_page();hit(20);inspect_page();choices(25)
def endpoint(t):
    def switch():
        inspect_page()
        enter(12,t)
        hit(21)
    enter(25,0)
    QTimer.singleShot(100,switch)
    hit(28)
    inspect_page()
    hit(21)
    wait_for_results()
    inspect_page()

endpoint('0.095')
dump(ids[17]);enter(29,0);inspect_page();endpoint('0.105');dump(ids[17])

import csv
def rows(path):
    with open(path,encoding='utf-8-sig') as src:
        return [list(map(float,r)) for r in list(csv.reader(src))[1:]]
expected=rows('cases/t12_expected.csv')
actual=rows('out/t12_replay_mix.csv')
assert actual == expected
ibc=rows('out/t12_replay_ibc.csv')
assert (len(ibc),ibc[0][0],ibc[-1][0])==(41,8e9,12e9)
