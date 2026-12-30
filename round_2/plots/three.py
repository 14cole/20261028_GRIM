"""B2. Explicit expected sector membership, rank and linear formulas before GUI calls."""
import logging, tempfile, sys
import numpy as np
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
app = QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.plot_data import build_azimuth_specs,build_elevation_specs,build_frequency_spec
from GRIM_Backend.reports.statistics import build_statistical_specs
tmp = tempfile.TemporaryDirectory()
w = GrimCutWindow(settings=QSettings(tmp.name+'/settings.ini', QSettings.Format.IniFormat))
w.show()
app.processEvents()
def compare(name,actual,expected):
    print(name,'got',np.round(actual,6),'want',np.round(expected,6))
    assert np.allclose(actual,expected,atol=1e-7,rtol=1e-7)
    assert not np.allclose(actual,np.asarray(expected)+.02)
def select(az=None,el=None,freq=None):
    for seq,idx in zip((w.list_az,w.list_elev,w.list_freq,w.list_pol),(az,el,freq,None)):
        if idx is None:
            seq.selectAll()
        else:
            seq.clearSelection()
            seq.item(idx).setSelected(True)
def combo(c,mode):
    assert c.findData(mode)>=0
    c.setCurrentIndex(c.findData(mode))
def draw(mode):
    getattr(w,'_plot_'+mode)()
    print(mode,w.status.currentMessage())
    return [line for ax in w.plot_figure.axes for line in ax.lines if len(line.get_xdata())>1]
def db(x):
    return 10*np.log10(x)
for i,unit in enumerate(['dBsm','dBke','dB']):
    az=np.array([0,10,20,30,40,50,60])
    el=np.array([-2,0,2])
    freq=np.array([8,9,10,11])
    # Seven azimuths with an intentional jump at the 30-degree boundary.
    a=np.array([1,1,1,100,4,4,4.])
    power=a[:,None,None]*np.array([.7,1.,3.])[None,:,None]*np.array([1.,1.5,1.3,1.7])[None,None,:]
    factor=2*np.pi*freq*1e9/299792458 if unit=='dBke' else np.ones(len(freq))
    scale=(1.,1e3,1e9)[i]
    native_freq=scale*freq
    grid=RcsGrid(az,el,native_freq,['VV'],rcs_power=power[...,None],
              units=dict(rcs_log_unit=unit,azimuth='deg',elevation='deg',frequency=['GHz','MHz','Hz'][i]))
    name='Bird'+str(i)
    w._add_dataset_row(grid,name,'synthetic')
    w.table.selectRow(i)
    app.processEvents()
    controls=w.analysis_controls
    data=[(name,grid)]
    fixed=dict(elevation=0,polarization='VV')
    one=dict(**fixed,frequencies=[native_freq[0]])
    select(None,1,0)
    for stat,func in [('mean',np.mean),('max',np.max),('median',np.median),
                      ('percentile',lambda x: np.sort(x)[int(np.ceil(len(x)*.9))-1])]:
        boxes=[dict(azimuth_band=(0,30),frequency_band=(8e9,8e9)),dict(azimuth_band=(30,60),frequency_band=(8e9,8e9))]
        controls.set_sector_settings(boxes=boxes,statistic=stat)
        lines=draw('sector_stats')
        print([line.get_ydata() for line in lines])
        plots=build_statistical_specs(data,**one,kind='sector_stats',statistic=stat)
        # One interval ending at the discontinuity. A closed box includes it,
        # nonoverlapping bins place it only in the interval starting at 30.
        for idx,values in enumerate((a[:4],a[3:])):
            compare('box '+stat,lines[idx].get_ydata()[0],db(func(values)*factor[0]))
        for idx,values in enumerate((a[:3],a[3:])):
            compare('tile '+stat,plots[0].series[0].y[idx*3],db(func(values)*factor[0]))
    combo(controls.combo_cdf,'exceedance')
    for kind in ('azimuth_rect','azimuth_polar','cdf'):
        if kind=='cdf':
            spec=build_statistical_specs(data,kind='exceedance',**one)[0]
            correct_x=db(np.unique(a)*factor[0])
            correct_y=[100*np.mean(a>=t) for t in np.unique(a)]
            which=slice(1,-1)
        else:
            spec=build_azimuth_specs(data,kind=kind,**one)[0]
            correct_x=az
            correct_y=db(a*factor[0])
            which=slice(None)
        line=draw(kind)[0]
        xx=np.asarray(line.get_xdata())[which]
        compare('view x',np.rad2deg(xx) if kind=='azimuth_polar' else xx,correct_x)
        compare('view y',line.get_ydata()[which],correct_y)
        compare('plan x',spec.series[0].x[which],correct_x)
        compare('plan y',spec.series[0].y[which],correct_y)
    combo(controls.combo_sweep_aggregation,'individual')
    select(3,None,0)
    spec=build_elevation_specs(data,azimuth=30,frequencies=[native_freq[0]],polarization='VV')[0]
    line=draw('elevation_sweep')[0]
    compare('view elevation',line.get_ydata(),db(power[3,:,0]*factor[0]))
    compare('plan elevation',spec.series[0].y,db(power[3,:,0]*factor[0]))
    for interp in [None,False,True]:
        select(3 if interp is None else None,1,None)
        combo(controls.combo_sweep_aggregation,'individual' if interp is None else 'percentile')
        controls.chk_sweep_interpolate.setChecked(bool(interp))
        band=dict(azimuth=30) if interp is None else dict(azimuth=None,azimuth_band=(0,60),azimuth_percentile=90,azimuth_interpolate=interp)
        correct=db(factor*(power[3,1,:] if interp is None else np.quantile(power[:,1,:],.9,axis=0,method='linear' if interp else 'inverted_cdf')))
        line=draw('frequency')[0]
        spec=build_frequency_spec(data,**fixed,**band)
        compare('view frequency',line.get_ydata(),correct)
        compare('plan frequency',spec.series[0].y,correct)
print('Finished')
