"""Run from a fresh parent of grim, with this script at any location. Uses one private scratch folder per process."""
import os,sys,tempfile,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(os.getenv("TREE","grim")).resolve()))
scratch=tempfile.TemporaryDirectory(dir=Path.cwd())
os.chdir(scratch.name)
os.environ.update(XDG_CACHE_HOME=str(Path.cwd()/"cache"),QT_QPA_PLATFORM="offscreen",MPLCONFIGDIR=str(Path.cwd()/"mpl"),
                  TMPDIR=str(Path.cwd()),XDG_CONFIG_HOME=str(Path.cwd()/"config"))
tempfile.tempdir=os.getcwd()
import numpy as np
from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox
from PySide6.QtCore import QSettings,QTimer
app=QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
w=GrimCutWindow(settings=QSettings("settings.ini",QSettings.Format.IniFormat))
w.show()
p=w.ppt_workspace
w.main_tabs.setCurrentWidget(p)
app.processEvents()
def grid(n=12,m=1,offset=0):
    az=np.arange(n)*360/n
    power=10**((np.sin(np.radians(az*4))[:,None,None,None]*8+offset+np.arange(m)[None,None,:,None]/10)/10)
    return RcsGrid(az,[0.],10.+np.arange(m)/100.,["VV"],rcs_power=power,
                   units={"frequency":"GHz","elevation":"deg","azimuth":"deg"})
def idle():
    t=time.monotonic()
    while p.job_is_running():
        assert time.monotonic()-t<180
        app.processEvents()
        time.sleep(.001)
def add():
    assert p.add_plots_to_deck(),p.status_label.text()
def preview():
    assert p.build_preview(),p.status_label.text()
