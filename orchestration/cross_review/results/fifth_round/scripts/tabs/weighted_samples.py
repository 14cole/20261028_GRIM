"""weighted_samples.py CHECKOUT: ISAR of sweeps with mixed steps, as built and with a trial in memory: every sample weighed by its spacing, and the window taken at its place instead of its number. One target of 0 dBsm and one of -10; levels, and the strongest return anywhere else (Recommended, Hanning)"""
import sys, inspect, warnings, numpy as np; warnings.simplefilter('ignore')
sys.path.insert(0,sys.argv[1])
from kit import field, level, highest_elsewhere, image, grid
import GRIM_Backend.isar.backprojection as B
from GRIM_Backend.isar.support import missing_steps
def spacing(v,around=None):
    """Half the way between the neighbors on both sides. A gap counts as the smaller step beside it."""
    steps=np.diff(v); n=len(steps)
    if around is not None: steps=np.r_[steps,around-(v[-1]-v[0])]
    gaps=missing_steps(steps); known=np.flatnonzero(~gaps)
    for i in np.flatnonzero(gaps):
        near=[steps[j] for j in (i-1,i+1) if 0<=j<len(steps) and not gaps[j]]; steps[i]=min(near) if near else steps[known].min()
    w=(steps+np.roll(steps,1))/2 if around is not None else np.r_[steps[0],(steps[1:]+steps[:-1])/2,steps[-1]]
    return w/w.mean()
def taper(core,name,v):
    place=(v-v[0])/(v[-1]-v[0])*(len(v)-1); return np.interp(place,np.arange(len(v)),core._window_array(name,len(v)))
built=B.form_band
if hasattr(B,'spacing_weights'): trial=built          # GRIM weighs the samples itself since UPD-230: both columns are then GRIM's
else:
    src=inspect.getsource(B.form_band)
    for a,b in (("    wa = np.ones(len(az)) if circular else core._window_array(params['window_name'], len(az))\n","    wa = spacing(az, 360.) if circular else spacing(az) * taper(core, params['window_name'], az)\n"),
                ("    wf = core._window_array(params['window_name'], len(freq))\n","    wf = spacing(freq) * taper(core, params['window_name'], freq)\n")):
        assert src.count(a)==1; src=src.replace(a,b)
    B.spacing,B.taper=spacing,taper; space=B.__dict__.copy(); exec(src,space); trial=space['form_band']
even=np.round(np.arange(-8,8.001,.1),6); f=np.round(9+.01*np.arange(201),6)
mixed=lambda fine,coarse,inner,outer: np.r_[-np.arange(inner+coarse,outer+1e-9,coarse)[::-1],np.arange(-inner,inner+1e-9,fine),np.arange(inner+coarse,outer+1e-9,coarse)]
rng=np.random.default_rng(1); jitter=np.sort(even+rng.uniform(-.02,.02,len(even)))
cases={'even sweep':(even,f,'coherent'),'azimuth 0.1 within 2 deg, 0.3 outside':(mixed(.1,.3,2,8),f,'coherent'),'azimuth 0.05 within 2 deg, 0.25 outside':(mixed(.05,.25,2,8),f,'coherent'),
 'azimuth 0.1 on the left half, 0.2 on the right':(np.r_[np.arange(-8,0,.1),np.arange(0,8.001,.2)],f,'coherent'),'frequency 5 times finer from 9 to 9.4 GHz':(even,np.r_[9+.002*np.arange(200),9.4+.01*np.arange(161)],'coherent'),
 'frequency 5 times finer in the middle':(even,np.r_[9+.01*np.arange(80),9.8+.002*np.arange(200),10.2+.01*np.arange(81)],'coherent'),'both':(mixed(.1,.3,2,8),np.r_[9+.002*np.arange(200),9.4+.01*np.arange(161)],'coherent'),
 'jitter of 20%':(jitter,f,'coherent'),'three looks missing':(np.delete(even,[40,41,42]),f,'coherent'),'Composite, 0.25 deg, a sector of 0.05':(np.r_[np.arange(-60,-20,.25),np.arange(-20,20,.05),np.arange(20,60.01,.25)],f,'composite')}
only=sys.argv[2:]; pts=[(.35,.5,0.),(-.4,-.3,-10.)]
for name,(az,g,mode) in cases.items():
    if only and not any(o in name for o in only): continue
    d=grid(az,0.,g,field(pts,az,g)); row=[]
    for form in (built,trial):
        B.form_band=form; b=image(d,aperture_mode=mode)[0]; row.append((level(b,*pts[0][:2],.12)[0],level(b,*pts[1][:2],.12)[0],highest_elsewhere(b,[p[:2] for p in pts],.45,.35)[0],np.asarray(b['magnitude'])))
    same=np.abs(row[0][3]-row[1][3]).max() if row[0][3].shape==row[1][3].shape else np.nan
    print(f'{name:48s} as built: targets {row[0][0]:6.2f} {row[0][1]:7.2f}, elsewhere {row[0][2]:6.1f} dB | weighted: {row[1][0]:6.2f} {row[1][1]:7.2f}, elsewhere {row[1][2]:6.1f} dB   (largest change {same:.1e})',flush=True)
