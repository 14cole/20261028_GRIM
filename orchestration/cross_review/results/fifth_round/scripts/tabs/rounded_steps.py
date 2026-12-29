"""rounded_steps.py CHECKOUT: even sweeps stored with a fixed number of decimals, for steps from 1 to 9 units of the last decimal: which are taken for what they are? One target; strongest false return at least three resolution cells away from it, from the stored positions and from the exact ones. ISAR image as the window forms it (Recommended, Hanning).
Frequencies 8 GHz upward in whole MHz, 257 points; azimuths with one decimal, 161 looks."""
import sys, numpy as np
sys.path.insert(0,sys.argv[1])
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar.support import without_rounding
from GRIM_Backend.plotting.modes.isar_mode import form_isar
if sys.argv[2:3]==['trial']:   # a single larger step in ten is rounding where the usual step has two units or more: a missing sample would double it
    import inspect, GRIM_Backend.isar.support as S
    src=inspect.getsource(S._rounding_units); old='explained &= (counts > fewest[:, None]).sum(axis=1) > 1'; assert src.count(old)==1
    exec(src.replace(old,'explained &= ((counts > fewest[:, None]).sum(axis=1) > 1) | (fewest >= 2.0)'),S.__dict__)
C=.299792458
def image(az,f,points,taz,tf):
    a,g=np.radians(taz)[:,None],tf[None]; field=sum(s*np.exp(-1j*4*np.pi*g/C*(y*np.cos(a)+x*np.sin(a))) for x,y,s in points)
    grid=RcsGrid(az,np.array([0.]),f,['VV'],field[:,None,:,None],units=dict(azimuth='deg',elevation='deg',frequency='GHz',rcs_linear_quantity='sigma_3d',rcs_log_unit='dBsm'),extra=dict(time_convention='exp(+jwt)')); return form_isar(grid,window='Hanning',aperture_mode='coherent')[0][0]
def off(band):
    m=np.asarray(band['magnitude'],float); v=20*np.log10(np.maximum(m,1e-9)); i,j=np.unravel_index(m.argmax(),m.shape); y,x=np.meshgrid(band['y_range'],band['x_range'],indexing='ij'); 
    if m.shape!=x.shape: x,y=x.T,y.T
    r=np.hypot((x-x[i,j])/CELL[0],(y-y[i,j])/CELL[1]); return v[i,j],v[r>4].max()-v[i,j]
for what in ('frequency','azimuth'):
    rows=[]
    for units in np.round(np.concatenate([np.arange(1.0,4.35,.05),[5.0,5.05,5.1,5.2,6.05,6.5,7.05,8.05,8.5]]),3):
        if what=='frequency':
            tf=8+units*1e-3*np.arange(257); f=np.round(tf,3); taz=az=np.linspace(-2,2,21); band=tf[-1]-tf[0]; CELL=(C/2/9/np.radians(4),C/2/band); target=[(0.,.2*C/2/(units*1e-3)/2,1.)]; stored=f
        else:
            t=units*.1*np.arange(161); taz=t-t.mean(); az=np.round(taz,1); tf=f=np.linspace(9,11,21); CELL=(C/2/10/np.radians(t[-1]),C/2/2); target=[(.2*C/2/10/np.radians(units*.1)/2,0.,1.)]; stored=az
            if t[-1]>80: continue
        used=without_rounding(stored)[0]; even=np.ptp(np.diff(used))<1e-6*units; good=off(image(taz,tf,target,taz,tf)); got=off(image(az,f,target,taz,tf)); rows.append((units,even,got[0]-good[0],got[1],good[1]))
    bad=[r for r in rows if not r[1] and abs(r[0]-round(r[0]))>1e-9]
    print(f'=== {what}: {len(rows)} steps from 1 to 9 units, {len(bad)} not taken for even ones')
    for r in rows:
        if r[1:2]==(False,) or r[3]>r[4]+3: print(f'   step {r[0]:5.2f} units: read as even {str(bool(r[1])):5s}, target {r[2]:+5.2f} dB, strongest false return {r[3]:6.1f} dB (exact positions {r[4]:6.1f})')
