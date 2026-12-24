"""Drives the real main window offscreen: helpers for the scripts beside this file."""
BOXES=[dict(name='L',azimuth_band=(-30.,0.),frequency_band=(8e9,10e9)),dict(name='R',azimuth_band=(0.,30.),frequency_band=(8e9,12e9))]
import sys,os,time,numpy as np
from PySide6.QtWidgets import QApplication,QMessageBox
from PySide6.QtCore import QEventLoop,QTimer
app=QApplication.instance() or QApplication([])
import logging; logging.getLogger('matplotlib.font_manager').disabled=True
from PySide6.QtWidgets import QDialog
QDialog.exec=lambda self,*a:(print('DIALOG',type(self).__name__,self.windowTitle()),0)[1]
QMessageBox.exec=lambda self,*a:0
for n in ('warning','critical','information','question'): setattr(QMessageBox,n,staticmethod(lambda *a,_n=n,**k:(print('MSGBOX',_n,a[1:3]),QMessageBox.StandardButton.Yes)[1]))
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow
def spin(ms=50):
    l=QEventLoop(); QTimer.singleShot(ms,l.quit); l.exec()
def wait(fn,t=40):
    e=time.time()+t
    while time.time()<e:
        spin(20)
        if fn(): return True
    return False
def window():
    w=GrimCutWindow(); w._plot_contexts['plotting'].analysis_controls._sector_boxes=BOXES; w.resize(1500,950); w.show(); spin(100); return w
def scene(naz=121,nf=32,seed=0,gap=False,el=(0.,5.),pts=((.0,.0,1.),(.6,.2,.5),(-.4,-.3,.7)),az=None,scale=1.,f=None):
    az=np.linspace(-30,30,naz) if az is None else np.asarray(az,float); f=np.linspace(8.,12.,nf) if f is None else np.asarray(f,float)
    A,F=np.meshgrid(np.deg2rad(az),f*1e9,indexing='ij'); s=0
    for x,y,a in pts: s=s+a*np.exp(-4j*np.pi*F/3e8*(x*np.cos(A)+y*np.sin(A)))
    c=scale*np.stack([np.stack([s*(1+.1*e),.5*s*(1-.05*e)],-1) for e in range(len(el))],1).astype(complex)
    if gap: c[10:16,:,:,:]=np.nan; c[40,:,3,:]=0
    return RcsGrid(az,list(el),f,['VV','HH'],rcs=c,units=dict(azimuth='deg',elevation='deg',frequency='GHz'))
def add(w,g,name,file=None): return w._add_dataset_row(g,name,'synthetic',file)
def select(w,rows):
    from PySide6.QtCore import QItemSelectionModel as M
    sm=w.table.selectionModel(); sm.clearSelection()
    for r in rows: sm.select(w.table.model().index(r,0),M.Select|M.Rows)
    spin(150)
def pick(lst,vals=None):
    from PySide6.QtCore import Qt
    lst.clearSelection()
    for i in range(lst.count()):
        it=lst.item(i); it.setSelected(vals is None or i in vals)
def busy(w): return bool(getattr(w,'_ordinary_plot_pending',False)) or bool(getattr(w,'_isar_busy',False))
def settle(w): spin(150); wait(lambda: not busy(w)); spin(80)
def tab(w,name):
    for i in range(w.main_tabs.count()):
        if w.main_tabs.tabText(i).startswith(name): w.main_tabs.setCurrentIndex(i); spin(80); return
    raise KeyError(name)
