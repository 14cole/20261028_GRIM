"""Automatic limits: when data are hidden and what the user is told. Direct PptWorkspace, no main window."""
import sys,numpy as np
from PySide6.QtWidgets import QApplication
app=QApplication([])
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.workspace import PptWorkspace,DatasetCatalogEntry as E
import GRIM_Backend.reports.workspace as ws
def setk(w,kind):
    c=w.plot_type_combo; i=c.findData(kind); assert i>=0,[c.itemData(j) for j in range(c.count())]; c.setCurrentIndex(i)
def run(label,g,kind,extra=None):
    w=PptWorkspace(); w.set_dataset_catalog([E('a','A',g)]); w.select_dataset_ids(['a']); setk(w,kind)
    if extra: extra(w)
    ok=w.build_preview()
    p=w._preview_plan
    if not ok: print(label,kind,'FAILED',w._last_error); return w
    pl=p.slides[0].plots[0].plot
    print(f"{label:28s} {kind:12s} x={pl.x_limits} y={pl.y_limits}\n      warn={list(w._last_plan_warnings)} note={pl.note!r}")
    return w
if __name__=='__main__':
    az=np.arange(0,360,1.)
    f=np.geomspace(.01,10,61)
    # conducting sphere a=5cm: Rayleigh f^4 region then pi a^2 : genuine smooth physics, no numerical zero
    ka=2*np.pi*f*1e9/3e8*.05; s=np.pi*.05**2*np.minimum(1,9*ka**4)
    g=RcsGrid(az[:10],[0.],f,['VV'],rcs_power=np.broadcast_to(s[None,None,:,None],(10,1,61,1)).copy())
    run('sphere sweep .01-10GHz',g,'frequency')
    # flat plate 20 lambda, physical optics: specular 40 dBsm; edge/null region deep
    th=np.deg2rad(az); a=.6; k=2*np.pi*10e9/3e8
    P=4*np.pi*a**4/(.03**2)*(np.cos(th)*np.sinc(k*a*np.sin(th)/np.pi))**2
    g=RcsGrid(az,[0.],[10.],['VV'],rcs_power=P[:,None,None,None])
    for kd in ('azimuth_rect','azimuth_polar','exceedance','sector_stats'): run('PO plate',g,kd)
    # 100 floor samples with the same value
    p=np.full(360,.01)*10**(np.random.default_rng(1).normal(0,3,360)/10); p[:100]=1e-28
    g=RcsGrid(az,[0.],[10.],['VV'],rcs_power=p[:,None,None,None])
    for kd in ('azimuth_rect','exceedance','sector_stats'): run('100 of 360 nulls @-280',g,kd)
    p=np.full(360,1e-28); p[:100]=.01
    g=RcsGrid(az,[0.],[10.],['VV'],rcs_power=p[:,None,None,None])
    for kd in ('azimuth_rect','exceedance','sector_stats'): run('260 of 360 nulls @-280',g,kd)
