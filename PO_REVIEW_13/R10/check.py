"""Power, balance and field checks at the same current and at a new solution."""
from pathlib import Path
import importlib.util,sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
R1=HERE.parent/'R1'
sys.path.insert(0,str(R1))
spec=importlib.util.spec_from_file_location('control_pair',R1/'check.py')
control=importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)
a=control.a
TAGS=['original','G320','G364']

def table(k,ref,rule,values):
    levels=a.db(values)
    nominal=a.db(ref[0])
    baseline=levels[0]-nominal
    out=[]
    for tag,x,lev in zip(TAGS,values,levels):
        err=lev-nominal
        shift=lev-levels[0]
        d=pd.DataFrame(dict(rule=rule,method=tag,field=k,GHz=10,
            az_deg=a.CUT[0].ravel(),el_deg=a.CUT[1].ravel(),pol=a.CUT[2].ravel(),
            smooth_dBsm=nominal.ravel(),electric_dBsm=a.db(ref[1]).ravel(),
            magnetic_dBsm=a.db(ref[2]).ravel(),smooth_range_dB=np.ptp(a.db(ref),axis=0).ravel(),
            depth_dB=(nominal.max(axis=(0,1))-nominal).ravel(),original_dBsm=levels[0].ravel(),
            dBsm=lev.ravel(),error_dB=err.ravel(),phase_deg=a.phase(x,ref[0]).ravel(),
            difference_mm=1000*abs(x-ref[0]).ravel(),shift_dB=shift.ravel(),
            shift_deg=a.phase(x,values[0]).ravel(),shift_mm=1000*abs(x-values[0]).ravel(),
            miss=(abs(err)>3).ravel(),gained=((abs(err)<=3)&(abs(baseline)>3)).ravel(),
            lost=((abs(err)>3)&(abs(baseline)<=3)).ravel(),worse=(abs(err)>abs(baseline)+1.e-9).ravel()))
        d['depth_bin']=10*(d.depth_dB//10)
        out.append(d)
    return pd.concat(out,ignore_index=True)

def summary(d,by):
    mx=lambda x:abs(x).max()
    return d.groupby(['rule','method','field']+by,sort=False).agg(
        n=('miss','size'),miss=('miss','sum'),gain=('gained','sum'),lost=('lost','sum'),
        worse=('worse','sum'),max_error_dB=('error_dB',mx),max_phase_deg=('phase_deg',mx),
        max_shift_dB=('shift_dB',mx),max_shift_deg=('shift_deg',mx),
        max_shift_mm=('shift_mm','max'),range_dB=('smooth_range_dB','max')).reset_index()

def main(draw):
    pairs,totals=control.smooth()
    q=np.load(control.R12/'R9/346.npz')
    rest=q['bare']-a.tiles(q['orders'][6])
    rules=[]
    for n,shift,g in [(320,0,4),(364,1.875,5)]:
        z=np.load(HERE/f'rule{n}.npz')
        assert z['nodes']==n and z['order']==g and z['shift']==shift and z['imag']<1.e-9
        rules.append({k:z[k].item() for k in z.files})
    levels=[];powers=[];stats=[];replay=[]
    for n in range(2,6):
        tag=f'Q{n}46'
        z=np.load(HERE/f'a{n}.npz')
        base=np.load(R1/f'p{n}46_10000.npz')
        amp=z['amps']
        p=z['power']
        assert z['far']==n and amp.shape==(3,72,3,2) and p.shape==(3,3,18,3,2)
        assert np.isfinite(p).all() and (p>0).all() and (z['diag'][:,1]<1.e-10).all()
        assert z['gram']<1.e-8 and z['matrix']>0
        np.testing.assert_allclose(amp[0],base['amp'],rtol=1.e-9,atol=1.e-11)
        np.testing.assert_array_equal(amp,np.tile(amp[:,:18],(1,4,1,1)))
        np.testing.assert_allclose(z['diag'][0,0],base['diag'][0],rtol=1.e-7)
        np.testing.assert_allclose(p[:,1],p[:,2],rtol=1.e-7)
        if n==3:np.testing.assert_allclose(amp[0]+rest,q['bare'],atol=3.e-11,rtol=0)
        replay.append(dict(rule=tag,replay_m=abs(amp[0]-base['amp']).max(),matrix_rel=z['matrix'].item(),
            gram_rel=z['gram'].item(),refine_power_rel=abs(p[:,1]/p[:,2]-1).max(),
            refine_dB=abs(a.db(amp[1])-a.db(amp[2])).max(),refine_deg=abs(a.phase(amp[1],amp[2])).max(),
            cpu_s=z['cpu'].item(),peak_MiB=z['peak_MiB'].item()))
        for j,label in enumerate(TAGS):
            full=lambda v:a.tiles(v).ravel()
            rows=pd.DataFrame(dict(rule=tag,method=label,GHz=10,az_deg=a.CUT[0].ravel(),
                el_deg=a.CUT[1].ravel(),pol=a.CUT[2].ravel(),
                native=full(p[j,0]),G320=full(p[j,1]),G364=full(p[j,2]),
                native_bias_pct=100*full(p[j,0]/p[j,2]-1),
                solve_bias_pct=100*full(p[j,j]/p[j,2]-1),
                radiated_shift_pct=100*full(p[j,2]/p[0,2]-1),
                radiated_shift_dB=10*np.log10(full(p[j,2]/p[0,2]))))
            powers.append(rows)
            stats.append(dict(rule=tag,method=label,condition=z['diag'][j,0],residual=z['diag'][j,1],
                solve_s=z['solve_s'][j],native_bias_pct=rows.native_bias_pct.abs().max(),
                solve_bias_pct=rows.solve_bias_pct.abs().max(),
                radiated_shift_pct=rows.radiated_shift_pct.abs().max(),radiated_shift_dB=rows.radiated_shift_dB.abs().max()))
        for key,ref,x in [('pair',pairs,amp),('diagnostic',totals,amp+rest)]:
            levels.append(table(key,ref,tag,x))
    d=pd.concat(levels,ignore_index=True)
    p=pd.concat(powers,ignore_index=True)
    for name,x in [('levels.csv.gz',d),('cuts.csv',d[d.az_deg==0].reset_index(drop=True)),
        ('power.csv.gz',p),('summary.csv',summary(d,[])),('depth.csv',summary(d,['depth_bin'])),
        ('channels.csv',summary(d,['el_deg','pol'])),('operators.csv',pd.DataFrame(replay)),
        ('solves.csv',pd.DataFrame(stats)),('rules.csv',pd.DataFrame(rules))]:
        a.saved(HERE,name,x,draw)
    if draw:
        from graphs import plots
        plots(d,p)
    print('Verified four order-pair replays, 5,184 power rows and 10,368 field levels.')
if __name__=='__main__': main('generate' in sys.argv[1:])
