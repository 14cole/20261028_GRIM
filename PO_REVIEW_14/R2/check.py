"""Offline checks of the four controlled comparisons and the enlarged current space."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from audit import geometry
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R9=ROOT/'PO_REVIEW_9/R2'
R13=ROOT/'PO_REVIEW_13'
sys.path.insert(0,str(ROOT/'PO_REVIEW_12/R2'))
import analyze as a

# First letter denotes the physical interpolation, second letter the basis.
pairs=[
 ('original','T','F'),
 ('current','TT','TF'),('current','FT','FF'),
 ('surface','TT','FT'),('surface','TF','FF'),('surface','TX','FX'),
 ('quadrature','T','TT'),('quadrature','F','FF'),
 ('expanded','TT','TX'),('expanded','TF','TX'),
 ('expanded','FT','FX'),('expanded','FF','FX')]

def methods(case):
    data={};costs=[];root={}
    for j,side in enumerate('TF'):
        if case=='A':
            name=R9/('wall/fields_6_10_16_s3_wall.npz' if side=='T' else 'fields_6_10_16_s3_reverse.npz')
        else:
            name=R13/'R8'/('fields_6_10_16_B_wall.npz' if side=='T' else 'fields_6_10_16_B_reverse.npz')
        v=np.load(name)
        data[side]=v['amp'][-1]
        root[side]=v['root'][-1]
        xyz=v['root_xyz']
        s=np.load(HERE/f'{case}_{side}.npz')
        if not j:
            g,b=geometry(s,case)
            prior=s
        for key in ['points','sides','ratio','root_xyz']:
            np.testing.assert_array_equal(prior[key],s[key])
        np.testing.assert_array_equal(s['root_xyz'],xyz)
        n=v['triangles'].item()+2*len(g)
        assert s['n_tri']==n and s['n_edges']==(3*n+192)//2
        assert s['projected_error']<1.e-9 and s['audit'][:,-1].max()<1.e-9
        for basis in 'TFX':
            tag=side+basis
            assert s[basis+'_dof']==(s['n_edges'] if basis=='X' else v['rows'])
            assert max(s[basis+'_'+x] for x in ['commute','residual','projected'])<1.e-9
            if basis=='X':assert s['X_rich']<1.e-9
            vals=dict(case=case,surface=side,basis=basis,triangles=n,cap=40)
            for key in ['cpu_s','wall_s','peak_MiB','assembly','body_cond','projected_error']:
                vals[key]=s[key].item()
            for key in ['commute','dof','cond','projected','residual','rich']:
                vals[key]=s[basis+'_'+key].item()
            costs.append(vals)
            data[tag]=s[basis+'_amp']
            root[tag]=s[basis+'_root']
    for k,x in data.items():
        assert x.shape==(72,3,2) and np.isfinite(x).all()
        np.testing.assert_array_equal(x,a.tiles(x[:18]))
        assert root[k].shape==(168,18,3,2)
    return data,root,pd.DataFrame(costs),g,b

def contrasts(data,root):
    out=[]
    for source,u,v in pairs:
        x,y=data[u],data[v]
        d=a.table(['second','first'],[{'amp':y},{'amp':x}],'amp').copy()
        d=d[['az_deg','el_deg','pol','GHz','ref_dBsm','depth_dB','depth_bin',
            'second_dBsm','second_dB','second_phase_deg','second_mm']].rename(columns={'ref_dBsm':'first_dBsm'})
        d['effect']=source;d['first']=u;d['second']=v
        d['region']=np.where(d.el_deg==0,'broadside','oblique')
        d['root_relative']=a.flat(a.tiles(np.linalg.norm(root[v]-root[u],axis=0)/np.linalg.norm(root[u],axis=0)))
        out.append(d)
    return pd.concat(out,ignore_index=True)

def compare(d,by):
    rows=[]
    cols=['effect','first','second']+by
    for keys,t in d.groupby(cols,sort=False):
        r=dict(zip(cols,keys))
        z=abs(t.second_dB)
        r.update(n=len(t),over_half=(z>.5).sum(),over3=(z>3).sum(),
           median_dB=z.median(),max_dB=z.max(),phase_max=abs(t.second_phase_deg).max(),
           rms_mm=np.sqrt(np.mean(t.second_mm**2)),median_root_rel=t.root_relative.median())
        rows.append(r)
    return pd.DataFrame(rows)

def reference(data,case):
    base=pd.read_csv(R13/'R8/levels.csv.gz')
    base=base[base.case==case].reset_index(drop=True)
    table=base[['az_deg','el_deg','pol','GHz','region','ref_dBsm','depth_dB','depth_bin','S24_dBsm','range_dB','stable']].copy()
    # Selected rows are fixed before judging the candidate levels.
    if case=='A':
        g=pd.read_csv(R13/'R4/roots.csv')
        for k in ['az_deg','el_deg','pol']:np.testing.assert_array_equal(g[k],table[k])
        table['eight_range_dB']=g.amp_range_dB
        table['eight']=g.total
        table['components']=g.joint
    for k in ['po','option']:table[k+'_dBsm']=base[k+'_dBsm']
    for k,z in data.items():
        table[k+'_dBsm']=a.flat(a.db(z))
        table[k+'_real_m']=a.flat(z.real)
        table[k+'_imag_m']=a.flat(z.imag)
    for k in 'TF':np.testing.assert_allclose(base[k+'_dBsm'],table[k+'_dBsm'],atol=1.e-10)
    for key in ['po','option']+list(data):
        table[key+'_dB']=table[key+'_dBsm']-table.ref_dBsm
    table['all']=True
    return table

def score(d,by):
    rows=[]
    fields=[k[:-5] for k in d if k.endswith('_dBsm') and k not in ['ref_dBsm','S24_dBsm']]
    for subset in ['all','stable','eight','components']:
        if subset not in d:continue
        for keys,t in d[d[subset]].groupby(by,sort=False):
            r=dict(selection=subset,**dict(zip(by,keys)),n=len(t))
            for k in fields:
                z=abs(t[k+'_dB'])
                m=z>3
                b=t[k+'_dBsm']-t.S24_dBsm
                v=dict(method=k,miss=m.sum(),miss_S24=(abs(b)>3).sum(),over_half=(z>.5).sum(),
                    median_dB=z.median(),max_dB=z.max())
                for anchor in ['T','F','po','TT','TF','FT','FF']:
                    off=abs(t[anchor+'_dB'])>3
                    v['gain_'+anchor]=(off&~m).sum()
                    v['loss_'+anchor]=(~off&m).sum()
                rows.append(dict(**r,**v))
    return pd.DataFrame(rows)

def decomposition(data):
    # Symmetrize the two paths. Leave the forward and reversed parent
    # integration changes as separate links of the telescoping sum.
    v=data
    target=v['F']-v['T']
    current=((v['TF']-v['TT'])+(v['FF']-v['FT']))/2
    surface=((v['FT']-v['TT'])+(v['FF']-v['TF']))/2
    first=v['TT']-v['T'];last=v['F']-v['FF']
    np.testing.assert_allclose(first+current+surface+last,target,atol=1.e-13)
    interaction=v['FF']-v['FT']-v['TF']+v['TT']
    rows=[]
    for sub,el in [('broadside',a.CUT[1]==0),('oblique',a.CUT[1]!=0)]:
        for pol in ['VV','HH','both']:
            mask=el if pol=='both' else el&(a.CUT[2]==pol)
            delta=target[mask]
            for source,z in [('original',target),('initial',first),('current',current),
                             ('surface',surface),('final',last),('interaction',interaction)]:
                rows.append(dict(region=sub,pol=pol,effect=source,n=len(delta),
                    rms_mm=1.e3*np.sqrt(np.mean(abs(z[mask])**2)),
                    projection=np.vdot(delta,z[mask]).real/np.vdot(delta,delta).real))
    return pd.DataFrame(rows)

def verify(draw,case='A'):
    d,r,t,g,b=methods(case)
    geoB=np.load(HERE/'B_geometry.npz')
    gB,bB=geometry(geoB,'B')
    assert len(gB)==2064 and len(g)==1728
    for variant in ['wall','reverse']:
        saved=R13/'R8'/f'fields_6_10_16_B_{variant}.npz'
        np.testing.assert_array_equal(np.load(saved)['root_xyz'],geoB['root_xyz'])
    from freeze import decisions
    with np.load(HERE/'band.npz') as z:
        stencil=decisions(z['T'],z['F'])
        np.testing.assert_array_equal(stencil.changed,[0,4])
        for i,h in enumerate('TF'):
            s=np.load(HERE/f'A_{h}.npz')
            q=s['sides']
            c=np.broadcast_to(s['points'][i,:,None,:],q.shape)
            xyz=np.stack([q,np.roll(q,-1,axis=1),c],axis=2)
            np.testing.assert_allclose(z[h][z['mask']],xyz.reshape(-1,3,3),atol=1.e-14,rtol=0.)
        np.testing.assert_array_equal(z['T'][~z['mask']],z['F'][~z['mask']])
    diff=contrasts(d,r)
    levels=reference(d,case)
    c=decomposition(d)
    outputs={'decisions.csv':stencil,'B_patches.csv':gB,'B_audit.csv':bB,'patches.csv':g,'audit.csv':b,'timing.csv':t,'comparisons.csv.gz':diff,
       'summary.csv':compare(diff,[]),'regions.csv':compare(diff,['region']),
       'cuts.csv':compare(diff,['el_deg','pol']),'depth.csv':compare(diff,['depth_bin']),
       'splits.csv':c,'levels.csv.gz':levels,'scores.csv':score(levels,['all']),
       'score_cuts.csv':score(levels,['el_deg','pol']),'score_depth.csv':score(levels,['depth_bin'])}
    for name,v in outputs.items():a.saved(HERE,name,v,draw)
    if draw:
        from plots import figures
        figures(d,levels,g)
    print('Checked projected currents, both surfaces,',len(diff),'contrasts and',len(levels),'whole returns.')
if __name__=='__main__':verify('generate' in sys.argv[1:])
