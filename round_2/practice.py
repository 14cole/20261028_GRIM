"""C2. Compare independent order statistics, SciPy and exported plan values.
Powers 0,1,4,100 plus one missing. Mean=26.25, median=2.5, nearest P75=4,
type 7 P75=28, max=100. Exceedance at 1 includes ties and keeps 0 in N.
"""
import math,statistics
import numpy as np
from scipy import stats
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.statistics import build_statistical_specs
from GRIM_Backend.reports.plot_data import build_frequency_spec
def make(values):
    return [('sample',RcsGrid(np.arange(len(values))*10.,[0.],[8.],['VV'],
        rcs_power=np.asarray(values)[:,None,None,None], units={'frequency':'GHz','azimuth':'deg','elevation':'deg'}))]
def compare(got,want):
    assert np.allclose(got,want) and not np.allclose(got,np.array(want)+.05),(got,want)
def sector(values,kind,q=75):
    return build_statistical_specs(make(values), frequencies=[8.],elevation=0,polarization='VV',kind='sector_stats',statistic=kind,percentile=q,sector_width_deg=360)[0]
v=[0.,1.,4.,100.]
x=v+[np.nan]
for key,want,other in [('mean',26.25,statistics.mean(v)),('median',2.5,statistics.median(v)),('max',100,max(v)),('percentile',4,np.percentile(v,75,method='inverted_cdf'))]:
    plot=sector(x,key)
    compare(other,want)
    compare(plot.series[0].y[0],10*math.log10(want))
    print(plot.title,plot.series[0].y[0],plot.note)
for interp,expected in [(True,28.),(False,4.)]:
    p=build_frequency_spec(make(x),azimuth=None,azimuth_band=(0,40),azimuth_percentile=75,azimuth_interpolate=interp,elevation=0,polarization='VV')
    compare(10**(p.series[0].y[0]/10),expected)
    compare(np.percentile(v,75,method='linear' if interp else 'inverted_cdf'),expected)
    print(p.title,expected)
v=[0.,1.,1.,100.]
p=build_statistical_specs(make(v+[np.nan]), frequencies=[8.],elevation=0,polarization='VV',kind='exceedance')[0]
print(p.y_label,p.note,p.series[0].y)
compare(p.series[0].y[1:-1],[75,25])
compare([100-stats.percentileofscore(v,t,kind='strict') for t in (1,100)],[75,25])
# First empirical crossing, integer arithmetic even for decimal quantile inputs.
for n in (4,10,100,360):
    for q in (0,10,50,55,75,90,95,100):
        want=max(1,(q*n+99)//100)
        values=np.arange(1.,n+1)
        a=np.linspace(0,359,n)
        data=[('x',RcsGrid(a,[0.],[8.],['VV'],rcs_power=values[:,None,None,None]))]
        p=build_statistical_specs(data,frequencies=[8.],elevation=0,polarization='VV',kind='sector_stats',statistic='percentile',percentile=q,sector_width_deg=360)[0]
        compare(10**(p.series[0].y[0]/10),want)
print('32 rank checks')
