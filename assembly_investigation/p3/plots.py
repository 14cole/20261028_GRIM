from fuzz import *
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
with open('trace.csv','w',newline='') as out:
    w=csv.writer(out)
    w.writerow('seed az el GHz pol down_dB dB_error abs_complex_m'.split())
    for seed in range(10):
        trial(seed,trace=w)
def read(fn):
    with open(fn) as f:return list(csv.DictReader(f))
fig,ax=plt.subplots(2,2,figsize=(10,6),layout='constrained')
for name in ['BoR','PO']:
    rows=[r for r in read('phase.csv') if r['solver']==name and float(r['el'])==32. and r['pol']=='VV']
    for a,col in zip(ax[0],['fine_minus_reference_dB','phase_error_deg']):
        a.plot([float(r['az']) for r in rows],[float(r[col]) for r in rows],'.-',label=name)
for p in ['VV','HH','VH']:
    rows=[r for r in read('cross.csv') if float(r['el'])==-21. and r['pol']==p]
    for a,col in zip(ax[1],['error_dB','phase_error_deg']):
        a.plot([float(r['az']) for r in rows],[float(r[col]) for r in rows],'.-',label=p)
for i,row in enumerate(ax):
    for a in row:
        a.legend(ncol=3,fontsize=8)
        a.grid(alpha=.2)
        a.set_title(['Sphere, VV, +32° elevation','Oblate spheroid, BoR, −21° elevation'][i])
        if i:a.set_xlabel('Azimuth (degrees)')
    row[0].set_ylabel('Error (dB)')
    row[1].set_ylabel('Phase error (degrees)')
fig.savefig('phase.png',dpi=120)
