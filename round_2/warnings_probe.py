"""The 400 Hz neighbor disappears. Identify it unambiguously while retaining 10 GHz.
A repeated 2 degree flash sampled tenfold should trigger a weighting warning."""
import logging, tempfile, numpy as np
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
logging.getLogger('matplotlib').setLevel(logging.ERROR)
app=QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
tmp=tempfile.TemporaryDirectory()
w=GrimCutWindow(settings=QSettings(tmp.name+'/settings.ini',QSettings.Format.IniFormat))
w.show()
p=w.ppt_workspace
w.main_tabs.setCurrentWidget(p)
app.processEvents()
p._show_error=lambda msg: print('error',str(msg)[:120])
def grid(fs,a=(0,90),unit='Hz'):
    power=np.where(np.mod(a,30)<2,100.,1.)
    return RcsGrid(a,[0.],fs,['VV'],rcs_power=np.broadcast_to(power[:,None,None,None],(len(a),1,len(fs),1)).copy(),units={'frequency':unit,'azimuth':'deg','elevation':'deg'})
for delta in [400,2000,50]:
    for unit,factor in [('Hz',1),('MHz',1e6)]:
        fs=np.array([10**10,10**10+delta])/factor
        p.set_dataset_catalog([('a','dense',grid(fs,unit=unit)),('b','sparse',grid(fs[:1],unit=unit))])
        p.select_dataset_ids(['a'])
        p.select_frequencies(fs)
        print('before',p.selected_frequencies(),[p.frequency_list.item(i).text() for i in range(p.frequency_list.count())])
        p.select_dataset_ids(['a','b'])
        print('retained',p.selected_frequencies(),'omitted',p.selection_notice_label.text())
        p.select_dataset_ids(['a'])
        print('restored',p.selected_frequencies())
a=np.hstack([np.r_[np.arange(20)/10,np.arange(2,30)]+offset for offset in range(0,360,30)])
for label,axis in [('flash',a),('nose',np.r_[np.arange(400)/10,np.arange(40,360)]),('uniform',np.arange(360))]:
    p.set_dataset_catalog([('s',label,grid([1e10],axis))])
    p.select_dataset_ids(['s'])
    p.set_plot_kind('exceedance')
    if p.build_preview():
        s=p.preview_plan.slides[0].plots[0].plot.series[0]
        print(label,s.sample_count,s.y,p.axis_warning_label.text())
for name in ['run A__B','cost $A__B$']:
    p.set_dataset_catalog([('s',name,grid([1e10]))])
    p.select_dataset_ids(['s'])
    print(name,p.build_preview(),str(p.last_error)[:120])
