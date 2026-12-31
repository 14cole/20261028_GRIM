"""Out-of-sample field comparison. Never adjust the current spaces to the controls."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import geometry
HERE=Path(__file__).resolve().parent
R4=HERE.parent/'R4'
sys.path.insert(0,str(HERE.parent/'R1'))
from audit import audit
K=['az_deg','el_deg','pol']
new=('L','T','F','Q','G')
methods=['po','option','T','F']+[x+'12' for x in new]
refs=['F871','S24']
db=lambda v:10*np.log10(4*np.pi*abs(v)**2)
def save(name,d,generate):
    fn=HERE/name
    if generate:
        d.to_csv(fn,index=False,compression=dict(method='gzip',mtime=1) if name.endswith('.gz') else None)
    pd.testing.assert_frame_equal(d.reset_index(drop=True),pd.read_csv(fn),check_dtype=False,
                                  check_exact=False,rtol=1.e-8,atol=2.e-10)

def inspect_case(case,diag,times):
    z=dict(np.load(HERE/(case+'.npz')))
    assert z['n_edges']==19752 and z['n_tri']==13104 and z['sides'].shape==(2232,4,3)
    assert z['window_check']<1.e-13 and z['projected_error']<1.e-9 and z['body_cond']>1
    assert np.max(abs(z['audit'][:,-1]))<1.e-9
    row=geometry.check(case,z)
    row.update(audit(case,z))
    diag.append(row)
    t=float(z['cpu_s'])-sum(float(z[m+'_extra_cpu']) for m in new)
    assert t>z['assembly']>0
    for m in new:
        get=lambda k:z[m+'_'+k].item()
        assert max(get('residual'),get('projected'),get('commute'))<1.e-8
        assert 1<get('cond')<1.e15
        amp=z[m+'_amp']
        np.testing.assert_array_equal(amp,np.tile(amp[:18],(4,1,1)))
        assert np.isfinite(amp).all() and np.isfinite(z[m+'_root']).all()
        times.append(dict(case=case,method=m+'12',assembly_s=float(z['assembly']),job_cpu_s=float(z['cpu_s']),
            job_wall_s=float(z['wall_s']),job_MiB=float(z['peak_MiB']),shared_cpu_s=t,
            estimate_cpu_s=t+get('extra_cpu'),table_relative=np.max(abs(z['audit'][:,-1])),
            projection=float(z['projected_error']),body_cond=float(z['body_cond']),
            **{k:get(k) for k in ['dof','cond','residual','projected','rich','commute','extra_cpu']}))
    return z

def levels(case,z,old):
    a=old[old.case==case].reset_index(drop=True)
    assert len(a)==432
    out=[]
    for g in refs:
        raw=np.load(HERE.parent/'R3'/(case+'_'+g+'.npz'))['amp']
        np.testing.assert_allclose(a[g+'_dBsm'],db(raw).ravel(),rtol=0,atol=1.e-10)
    for m in methods:
        d=a[K+['GHz','case','region','depth_dB','depth_bin','F871_dBsm','S24_dBsm','range_dB','stable','joint','both']].copy()
        d['method']=m
        if m.endswith('12'):
            x=z[m[0]+'_amp'].ravel()
            current=z[m[0]+'_root']
            norm=lambda y:np.tile(np.linalg.norm(y,axis=0).ravel(),4)
            d['root_change_T12']=norm(current-z['T_root'])/norm(z['T_root'])
        else:
            x=(a[m+'_real_m']+1j*a[m+'_imag_m']).to_numpy()
            np.testing.assert_allclose(db(x),a[m+'_dBsm'],atol=1.e-9,rtol=0)
            d['root_change_T12']=np.nan
        d['level_dBsm']=db(x)
        d['real_m']=x.real;d['imag_m']=x.imag
        d['phase_deg']=np.angle(x/(a.F871_real_m+1j*a.F871_imag_m),deg=True)
        for g in refs:
            d[g+'_error_dB']=d.level_dBsm-d[g+'_dBsm']
            d[g+'_miss']=abs(d[g+'_error_dB'])>3.
        d['both_miss']=d.F871_miss&d.S24_miss
        d['both_pass']=~(d.F871_miss|d.S24_miss)
        d['abs_dB']=abs(d.F871_error_dB)
        d['over_half']=d.abs_dB>.5
        out.append(d)
    for d in out:
        for tag in ['T12','T','po']:
            q=out[methods.index(tag)]
            d[tag+'_delta_dB']=d.level_dBsm-q.level_dBsm
            d[tag+'_gained']=~d.F871_miss&q.F871_miss
            d[tag+'_lost']=d.F871_miss&~q.F871_miss
    return pd.concat(out,ignore_index=True)
def designs(v):
    old=pd.read_csv(R4/'change.csv')
    out=[]
    fields=['GHz','region','depth_dB','depth_bin','A_depth_dB','eligible','both_joint','both_complex',
            'cross','matched','rank_reversed','low_dB','high_dB','paired_range_dB']
    for m in methods:
        d=old[K+fields].copy()
        d['method']=m
        for case in 'AB':
            q=v[(v.case==case)&(v.method==m)].reset_index(drop=True)
            pd.testing.assert_frame_equal(d[K],q[K])
            d[case+'_dBsm']=q.level_dBsm
            for g in refs:d[g+'_'+case+'_dBsm']=q[g+'_dBsm']
        d['change_dB']=d.B_dBsm-d.A_dBsm
        if m in ['po','option','T','F']:
            np.testing.assert_allclose(d.change_dB,old[m+'_change_dB'],rtol=0,atol=1.e-9)
        for g in refs:
            d[g+'_change_dB']=d[g+'_B_dBsm']-d[g+'_A_dBsm']
            np.testing.assert_allclose(d[g+'_change_dB'],old[g+'_change_dB'],rtol=0,atol=1.e-10)
            d[g+'_error_dB']=d.change_dB-d[g+'_change_dB']
            d[g+'_right']=d.change_dB*d[g+'_change_dB']>0
            d[g+'_miss']=abs(d[g+'_error_dB'])>3
        assert not ((d.F871_right!=d.S24_right)&d.eligible).any()
        d['both_miss']=d.F871_miss&d.S24_miss
        d['abs_dB']=abs(d.F871_error_dB)
        d['both_pass']=(abs(d.A_dBsm-d.F871_A_dBsm)<=3)&(abs(d.B_dBsm-d.F871_B_dBsm)<=3)
        d['pass_wrong']=d.both_pass&~d.F871_right
        out.append(d)
    return pd.concat(out,ignore_index=True)

def counts(d,design,cols):
    out=[]
    flags=['all','eligible','cross','matched','rank_reversed'] if design else ['all','stable','joint','both']
    for name in flags:
        q=d if name=='all' else d[d[name]]
        common=dict(n=('abs_dB','size'),miss=('F871_miss','sum'),miss24=('S24_miss','sum'),
            both_miss=('both_miss','sum'),median_dB=('abs_dB','median'),max_dB=('abs_dB','max'))
        if design:
            common.update(right=('F871_right','sum'),right24=('S24_right','sum'),
                          two_levels_pass=('both_pass','sum'),pass_wrong=('pass_wrong','sum'))
        else:
            common.update(both_pass=('both_pass','sum'),over_half=('over_half','sum'))
            for ref in ['po','T','T12']:
                for op in ['gained','lost']:
                    k=ref+'_'+op
                    common[k]=(k,'sum')
        r=q.groupby(['method']+cols,sort=False).agg(**common).reset_index()
        r['selection']=name
        out.append(r)
    return pd.concat(out,ignore_index=True)
def main(make):
    diag=[];times=[]
    old=pd.read_csv(R4/'levels.csv.gz')
    data={c:inspect_case(c,diag,times) for c in 'AB'}
    save('timing.csv',pd.DataFrame(times),make)
    save('geometry.csv',pd.DataFrame(diag),make)
    d=pd.concat([levels(c,data[c],old) for c in 'AB'],ignore_index=True)
    p=designs(d)
    save('levels.csv.gz',d,make)
    save('changes.csv.gz',p,make)
    for label,extra in [('totals',[]),('depth',['depth_bin']),('cuts',['el_deg','pol'])]:
        save(label+'.csv',counts(d,False,['case']+extra),make)
        save('design_'+label+'.csv',counts(p,True,['region']+extra),make)
    if make:
        from cylinder_plots import draw
        draw(HERE,d,p)
    print('Checked the cylinder transfer,',len(d),'levels and',len(p),'design comparisons.')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
