"""Azimuth coverage warning counts vs truth; stale 'first 6' notice; exceedance hidden count."""
import numpy as np,os,sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
app=QApplication([])
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.workspace import PptWorkspace,DatasetCatalogEntry as E
from GRIM_Backend.reports.statistics import azimuth_coverage_warnings as acw, build_statistical_specs as b
U=dict(azimuth='deg',elevation='deg',frequency='GHz')
def g(az,f=(10.,)): return RcsGrid(az,[0.],f,['VV'],rcs_power=.01*(1+.5*np.random.default_rng(1).random((len(az),1,len(f),1))),units=U)
full=np.arange(-180,181,1.)
for name,o in {'0.7 deg step':np.round(np.arange(515)*.7-180,6),'8 deg step':np.arange(-180,181,8.),'rear half only':full[np.abs(full)>=90],'0..360':np.arange(0,361,1.)}.items():
    A,B=g(full),g(o); shared=np.intersect1d(full,o); s=b([('A',A),('B',B)],frequencies=[10.],elevation=0.,polarization='VV',kind='exceedance')[0]
    print(f'{name}: TRUE not used from A: {len(full)-len(shared)} of {len(full)}, from B: {len(o)-len(shared)} of {len(o)}\n   warning: {acw([("A",A),("B",B)])}\n   note: {s.note}')
w=PptWorkspace(); w.set_dataset_catalog([E('a','A',g(full,(8.,9.,10.,11.))),E('b','B',g(full,(2.,3.,4.,5.,6.,7.,7.5)))])
w.select_dataset_ids(['a']); w.select_frequencies([9.,11.]); w.select_dataset_ids(['b']); print('checked',w.selected_frequencies(),w.selection_notice_label.text())
for i in range(5): w.frequency_list.item(i).setCheckState(Qt.CheckState.Unchecked)
w.build_preview(); print('user leaves only',w.selected_frequencies(),'| notice:',w.selection_notice_label.text(),'| preview warning:',w.axis_warning_label.text())
# single azimuth cut one turn away
w=PptWorkspace(); w.set_dataset_catalog([E('a','A',g(np.arange(0,360,1.))),E('b','B',g(np.arange(-180,180,1.)))]); w.select_dataset_ids(['a']); w.plot_type_combo.setCurrentIndex(w.plot_type_combo.findData('elevation')); w.azimuth_combo.setCurrentIndex(270); w.select_dataset_ids(['b']); print('cut 270 ->',w.azimuth_combo.currentText(),'|',w.selection_notice_label.text())
sys.stdout.flush(); os._exit(0)
