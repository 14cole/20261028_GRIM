"""Predictions in sweeps.md. Synthetic arcs. Run with PYTHONPATH=grim."""
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.statistics import uneven_azimuth_warnings as warn
a=np.arange(360.)
def patch(length,step):
    return np.r_[np.arange(0,length,step),a[length:]]
def result(x,rad=False,kw=None):
    g=RcsGrid(np.deg2rad(x) if rad else x,[0.],[10.],['VV'],rcs_power=np.ones((len(x),1,1,1)),units={'azimuth':'rad' if rad else 'deg'})
    return warn([('sweep',g)],**(kw or {}))
glints=np.concatenate([patch(2,.1)[patch(2,.1)<30]+d for d in a[::30]])
cases={'open':a,'closed':np.r_[a,360.],'single':np.arange(3600,dtype='f4')/10,'signed':a-180,
       'jitter':a+.03*(-1)**a,'periodic loss':a[a%10!=0],'sector':a[:121],'one lost':np.delete(a,70),
       'small patch':patch(10,.5),'half':patch(180,.5),'nose':patch(40,.1),
       'internal hole':a[(a<110)|(a>=170)],'north hole':a[30:-30],'glints':glints,
       'nose rotated':np.sort((patch(40,.1)-20)%360)}
assert not result(a) and result(cases['half'])
for name,x in cases.items():
    for opts in ({},{'sector_width_deg':90}):
        out=result(x,kw=opts)
        print(name,opts,bool(out),out[0].split('Every')[0] if out else '','radians',bool(result(x,True,opts)))
# Count the overweighted flashes directly. Independent analytic count per period.
hot=np.mod(glints,30)<2
assert hot.sum()==12*20 and len(glints)==12*48
print('look and angle share',hot.mean(),2/30,'mean dB',10*np.log10(np.mean(np.where(hot,100,1))),10*np.log10((2*100+28)/30))
