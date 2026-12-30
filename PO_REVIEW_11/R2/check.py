"""Check smooth GHOST fields, angles, nodes, signed differences and modal sums offline."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_9/R5'
AZ=np.arange(0.,360.,5.)
EL=np.array([-60.,0.,60.])
POL=['VV','HH']
CELLS={(9.95,8):679,(9.95,10):847,(10,8):683,(10,12):1019,(10.05,8):686,(10.05,10):854}
DENSITY={9.95:10,10.:12,10.05:10}
GRID=np.meshgrid(AZ,EL,POL,indexing='ij')

def db(a):
    return 10*np.log10(4*np.pi*np.abs(a)**2)

def read(f,p,tag,nodes,timing,modal):
    old=tag=='smooth' and f==10
    path=(OLD if old else HERE)/f'{tag}_{f:g}_{p}.npz'
    n=CELLS[f,p]
    with np.load(path) as q:
        np.testing.assert_array_equal(q['az'],AZ)
        np.testing.assert_array_equal(q['el'],EL)
        assert q['p']==p and q['GHz']==f and q['intervals']==n and q['unknowns']==2*(n+1)
        assert q['converged'] and q['modes']==33 and q['residual']<1.e-9 and q['warning']=='[]'
        assert q['alpha']==(1. if tag=='efie' else .5)
        fields=q['amp']
        assert fields.shape==(72,3,2) and np.isfinite(fields).all()
        np.testing.assert_array_equal(np.repeat(fields[:1],len(AZ),axis=0),fields)
        vals={k:q[k].item() for k in ('GHz','alpha','p','intervals','unknowns','modes','cpu_s','wall_s','peak_MiB','cond','residual')}
        row=dict(file=path.name,archived=old,**vals)
        timing.append(row)
        points=nodes[f'f{f:g}_p{p}']
        assert points.shape==(n+1,2)
        np.testing.assert_allclose(points[[0,-1]],[[0.,1.2192],[0.,-1.2192]],atol=1e-12)
        np.testing.assert_allclose(points[:,0].max(),.1016,atol=1e-12)
        if tag!='smooth' or p==10:
            np.testing.assert_array_equal(points,q['points'])
            assert q['precision']=='double'
            inc=q['increments']
            assert inc.shape==(int(q['modes'])+1,3,2)
            np.testing.assert_allclose(inc.sum(0),fields[0],rtol=1.e-11,atol=1.e-14)
            np.testing.assert_allclose(q['condition_by_mode'].max(),q['cond'])
            row['peak_cond_m']=np.argmax(q['condition_by_mode'])
            row['cond_m9']=q['condition_by_mode'][9]
            modal[f,p,tag=='efie']=(inc,q['condition_by_mode'])
        return fields

def settings():
    timing=[]
    modal={}
    fields={}
    with np.load(HERE/'cfie_nodes.npz') as nodes:
        for f,p in CELLS:
            c=read(f,p,'smooth',nodes,timing,modal)
            if f==10:
                # Verify the direct CFIE diagnostic against the archived CFIE dispatch.
                again=read(f,p,'cfie',nodes,timing,modal)
                np.testing.assert_allclose(again,c,rtol=1.e-9,atol=1.e-13)
            e=read(f,p,'efie',nodes,timing,modal)
            fields[f,p]=(c,e)
    return fields,modal,pd.DataFrame(timing)

def comparisons(fields):
    tables=[]
    for f,p in CELLS:
        c,e=fields[f,p]
        coarse=fields[f,8][0]
        nominal=fields[f,DENSITY[f]][0]
        low,ref=db(coarse),db(nominal)
        level=db(e)
        z=db(c)
        d=pd.DataFrame(dict(GHz=f,p=p,az_deg=GRID[0].ravel(),el_deg=GRID[1].ravel(),pol=GRID[2].ravel(),
            nominal_dBsm=ref.ravel(),nominal_phase_deg=np.angle(nominal,deg=True).ravel(),
            depth_cut_dB=(ref.max(0)-ref).ravel(),depth_dB=(ref.max(axis=(0,1))-ref).ravel(),
            cfie_range_dB=abs(ref-low).ravel(),cfie_range_deg=abs(np.angle(coarse/nominal,deg=True)).ravel(),
            cfie_dBsm=z.ravel(),efie_dBsm=level.ravel(),
            cfie_phase_deg=np.angle(c,deg=True).ravel(),efie_phase_deg=np.angle(e,deg=True).ravel(),
            efie_minus_cfie_dB=(level-z).ravel(),efie_minus_cfie_deg=np.angle(e/c,deg=True).ravel(),
            efie_minus_cfie_mm=(1000*abs(e-c)).ravel(),efie_minus_nominal_dB=(level-ref).ravel(),
            efie_minus_nominal_deg=np.angle(e/nominal,deg=True).ravel(),
            cfie_minus_nominal_dB=(z-ref).ravel(),cfie_minus_nominal_deg=np.angle(c/nominal,deg=True).ravel(),
            efie_worst_dB=np.maximum(abs(level-low),abs(level-ref)).ravel()))
        d['depth_from_dB']=10*(d.depth_dB//10)
        d['screened']=d.cfie_range_dB<=.5
        np.testing.assert_allclose(d.efie_minus_nominal_dB,d.efie_minus_cfie_dB+d.cfie_minus_nominal_dB,atol=1.e-12)
        tables.append(d)
    t=pd.concat(tables,ignore_index=True)
    assert len(t)==len(CELLS)*432 and t.depth_cut_dB.max()==0
    return t

def counts(t,keys):
    rows=[]
    for group,d in t.groupby(keys):
        delta=d.efie_minus_cfie_dB.abs()
        a=d.efie_minus_nominal_dB.abs()
        b=d.cfie_minus_nominal_dB.abs()
        rows.append(dict(zip(keys,group),n=len(d),screened=d.screened.sum(),
            max_form_dB=delta.max(),max_form_deg=d.efie_minus_cfie_deg.abs().max(),
            max_form_mm=d.efie_minus_cfie_mm.max(),
            form_over3=(delta>3).sum(),form_over_half=(delta>.5).sum(),
            efie_over3=(a>3).sum(),cfie_over3=(b>3).sum(),
            efie_any_over3=(d.efie_worst_dB>3).sum(),cfie_range_dB=d.cfie_range_dB.max(),
            cfie_range_deg=d.cfie_range_deg.max(),max_efie_dB=a.max(),
            max_efie_deg=d.efie_minus_nominal_deg.abs().max()))
    return pd.DataFrame(rows)

def refinement(t):
    rows=[]
    for f,p in DENSITY.items():
        a=t[(t.GHz==f)&(t.p==8)]
        b=t[(t.GHz==f)&(t.p==p)]
        np.testing.assert_array_equal(a[['az_deg','el_deg','pol']],b[['az_deg','el_deg','pol']])
        old=abs(a.efie_minus_nominal_dB.to_numpy())
        new=abs(b.efie_minus_nominal_dB.to_numpy())
        rows.append(dict(GHz=f,n=len(old),gained=((old>3)&(new<=3)).sum(),lost=((old<=3)&(new>3)).sum(),
            gained_half=((old>.5)&(new<=.5)).sum(),lost_half=((old<=.5)&(new>.5)).sum(),
            worse=(new>old).sum(),max_mesh_dB=abs(b.efie_dBsm.to_numpy()-a.efie_dBsm.to_numpy()).max(),
            max_mesh_deg=abs((b.efie_phase_deg.to_numpy()-a.efie_phase_deg.to_numpy()+180)%360-180).max()))
    return pd.DataFrame(rows)

def modal_pairs(fields,modal):
    rows=[]
    for f,p in [(9.95,10),(10,8),(10,12),(10.05,10)]:
        c,cc=modal[f,p,False]
        e,ce=modal[f,p,True]
        assert c.shape==e.shape
        delta=e-c
        np.testing.assert_allclose(delta.sum(0),fields[f,p][1][0]-fields[f,p][0][0],rtol=1.e-7,atol=1.e-12)
        for j,el in enumerate(EL):
            for k,pol in enumerate(POL):
                d=delta[:,j,k]
                for m,v in enumerate(d):
                    rows.append(dict(GHz=f,p=p,el_deg=el,pol=pol,m=m,cfie_cond=cc[m],efie_cond=ce[m],
                        cfie_real_m=c[m,j,k].real,cfie_imag_m=c[m,j,k].imag,
                        efie_real_m=e[m,j,k].real,efie_imag_m=e[m,j,k].imag,
                        delta_mm=1000*abs(v),sum_mm=1000*abs(d.sum()),
                        excluding_m_mm=1000*abs(d.sum()-v)))
    return pd.DataFrame(rows)

def shell(fields):
    rows=[]
    c,e=fields[10,12]
    for tag,path in [('base527','full_10_dense.npz'),('high527','axial/bare_32.npz'),
                    ('base789','axial/bare_48.npz'),('high789','axial/bare_48_high.npz')]:
        with np.load(OLD/path) as q:
            assert q['M']==96 and q['GHz']==10
            np.testing.assert_equal(q['rule'],[2,4,6] if tag.startswith('base') else [3,5,8])
            a=q['bare']
        rows.append(pd.DataFrame(dict(shell=tag,az_deg=GRID[0].ravel(),el_deg=GRID[1].ravel(),pol=GRID[2].ravel(),
            depth_dB=(db(c).max(axis=(0,1))-db(c)).ravel(),shell_dBsm=db(a).ravel(),
            cfie_dBsm=db(c).ravel(),efie_dBsm=db(e).ravel(),shell_minus_cfie_dB=(db(a)-db(c)).ravel(),
            shell_minus_efie_dB=(db(a)-db(e)).ravel(),shell_minus_cfie_deg=np.angle(a/c,deg=True).ravel(),
            shell_minus_efie_deg=np.angle(a/e,deg=True).ravel())))
    return pd.concat(rows,ignore_index=True)

def shell_counts(x):
    d=x.assign(depth_from_dB=10*(x.depth_dB//10))
    parts=[]
    for tag,y in d.groupby('shell'):
        for b,g in [('all',y),*y.groupby('depth_from_dB')]:
            a=g.shell_minus_cfie_dB.abs()
            z=g.shell_minus_efie_dB.abs()
            parts.append(dict(shell=tag,depth_from_dB=str(b),n=len(g),over3_cfie=(a>3).sum(),
                 over3_efie=(z>3).sum(),max_cfie_dB=a.max(),max_efie_dB=z.max(),
                 max_cfie_deg=g.shell_minus_cfie_deg.abs().max(),max_efie_deg=g.shell_minus_efie_deg.abs().max()))
    return pd.DataFrame(parts)

def run(generate=False):
    fields,modal,timing=settings()
    t=comparisons(fields)
    m=modal_pairs(fields,modal)
    out={'timing':timing,'levels':t,'summary':counts(t,['GHz','p']),
         'cuts':counts(t,['GHz','p','el_deg','pol']),'depth':counts(t,['GHz','p','depth_from_dB']),
         'refinement':refinement(t),'modes':m,'shell':shell(fields)}
    out["shell_depth"]=shell_counts(out["shell"])
    for key,x in out.items():
        path=HERE/(key+'.csv')
        if generate:x.to_csv(path,index=False)
        pd.testing.assert_frame_equal(x,pd.read_csv(path),rtol=1.e-9,atol=1.e-11,check_dtype=False)
    if generate:
        from figures import plot
        plot(HERE,t,m,out['shell'])
    print('Verified GHOST nodes, amplitudes, 2,592 signed formulation comparisons and four paired modal sums.')

if __name__=='__main__':
    run('generate' in sys.argv[1:])
