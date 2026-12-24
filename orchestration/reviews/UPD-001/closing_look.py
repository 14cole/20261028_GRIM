"""One file whose samples at 0 and 360 deg differ: what do Plotting's CDF and PPT's exceedance report?"""
import numpy as np,sys
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting import distribution_analysis as da
from GRIM_Backend.reports import statistics as st
az=np.arange(0,361,10.)
def show(tag,p0,p360):
    p=np.full(len(az),.01)*(1+np.arange(len(az))*1e-3); p[0]=p0; p[-1]=p360
    g=RcsGrid(az,[0.],[10.],['VV'],rcs_power=p[:,None,None,None],units=dict(azimuth='deg',elevation='deg',frequency='GHz'))
    cfg=da.options(dict(exceedance=True)); c=da.prepare_curve('A',g,(np.arange(len(az)),np.array([0]),np.array([0]),np.array([0])),'all',cfg,scale='dbsm')
    s=st.build_statistical_specs([('A',g)],frequencies=[10.],elevation=0.,polarization='VV',kind='exceedance')[0]
    m=st.build_statistical_specs([('A',g)],frequencies=[10.],elevation=0.,polarization='VV',kind='sector_stats',statistic='max',sector_width_deg=360)[0]
    lv=np.asarray(c['levels']); print(f"{tag}: Plotting n={c['population']['counts']['valid']} max={lv[-1]:.2f} dBsm; PPT exceedance n={s.note!r} max={s.series[0].x[-2]:.2f}; PPT whole-circle max sector={m.series[0].y[0]:.2f}")
show('0deg=+0 dBsm, 360deg=+10',1.,10.); show('0deg=+10 dBsm, 360deg=0',10.,1.); show('0deg=+10 dBsm, 360deg NaN',10.,np.nan)
