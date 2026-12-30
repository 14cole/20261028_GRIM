"""Audit the nested geometry, field controls, pair counts, phase, depth and cost."""
from pathlib import Path
import numpy as np
import pandas as pd
import sys
from compare import HERE,R9,files,pairs,gather,db
from facets import meshes,half

def csv(name):return pd.read_csv(HERE/(name+'.csv'),float_precision='round_trip')
def eq(a,b):np.testing.assert_allclose(a,b,rtol=1.e-9,atol=1.e-9)
def verts(t):return set(map(tuple,t.reshape(-1,3)))
def geometry():
    mesh=meshes()
    g=csv('geometry')
    assert len(g)==4
    p=csv('panels')
    assert len(p)==4968
    for n,(orig,rev) in mesh.items():
        stats=g[g.span_cells==n]
        nquad=4*(42*n+54)
        assert len(orig)==len(rev)==2*nquad
        assert verts(orig)==verts(rev)
        for a,b in zip(orig.reshape(-1,6,3),rev.reshape(-1,6,3)):
            assert len(verts(a))==4 and verts(a)==verts(b)
        for flag,t in [('orig',orig),('rev',rev)]:
            row=stats[stats.choice==flag].iloc[0]
            assert row.triangles==len(t)
            assert row.panels==nquad
            maxedge=1000*np.linalg.norm(t-np.roll(t,1,axis=1),axis=2).max()
            eq(maxedge,row.max_edge_mm)
            x=t[:,1]-t[:,0];y=t[:,2]-t[:,0]
            area=np.linalg.norm(np.cross(x,y),axis=1)/2
            assert area.min()>1.e-10
            eq(area.sum(),row.area_m2)
            eq(np.linalg.det(t).sum()/6,row.signed_volume_term_m3)
            # The common edge of each pair of triangles is its diagonal.
            length=[]
            for a,b in t.reshape(-1,2,3,3):
                u,v=verts(a)&verts(b)
                length.append(1000*np.linalg.norm(np.subtract(u,v)))
            eq(length,p[p.span_cells==n][flag+'_mm'])
            assert sum(x>half for x in length)==row.long_diagonals==(936 if n==9 and flag=='rev' else 0)
            if n==18:assert maxedge<half
    # Each of 1,512 parent panels splits into two. The other 216 tip panels persist.
    for i in [0,1]:
        coarse=mesh[9][i].reshape(4,432,6,3)
        fine=mesh[18][i].reshape(4,810,6,3)
        np.testing.assert_array_equal(coarse[:,-54:],fine[:,-54:])
        for j in range(4):
            u=coarse[j,:-54].reshape(9,42,6,3)
            v=fine[j,:-54].reshape(9,2,42,6,3)
            for h in range(9):
                for k in range(42):
                    a=verts(u[h,k])
                    b,c=verts(v[h,0,k]),verts(v[h,1,k])
                    assert a==b^c and len(b&c)==2
                    # The two new shared vertices bisect opposite parent edges.
                    matches=[]
                    for z in b&c:
                        match=[(w,y) for w in b-c for y in c-b if np.linalg.norm(np.add(w,y)/2-z)<1.e-11]
                        assert len(match)==1
                        matches.extend(match[0])
                    assert set(matches)==a
    for k in (0,1):
        with np.load(HERE/f'mesh_{k}.npz') as q,np.load(R9/'R2/wall/mesh.npz') as old:
            t=q['triangles'];mask=q['fin']
            assert mask.sum()==6480 and len(t)==10656 and q['rows']==16080
            np.testing.assert_array_equal(t[~mask],old['triangles'][~old['fin']])
            np.testing.assert_array_equal(q['xyz'],old['xyz'])
            eq(q['seams'],[.2159,.0381])
            # Recover the physical edge incidence from coordinates, independently of the RWG indices.
            v,ix=np.unique(t.reshape(-1,3).round(11),axis=0,return_inverse=True)
            ix=ix.reshape(-1,3)
            pairs=np.stack([ix,np.roll(ix,1,axis=1)],axis=-1).reshape(-1,2)
            edge,inv,count=np.unique(np.sort(pairs,axis=1),axis=0,return_inverse=True,return_counts=True)
            assert len(edge)==16080 and count.max()==2 and (count==1).sum()==192
            dirs=np.sign(pairs[:,1]-pairs[:,0])
            assert (np.bincount(inv.ravel(),weights=dirs)[count==2]==0).all()
            touches=np.bincount(inv.ravel(),weights=np.repeat(mask,3))
            roots=v[edge[(touches==1)&(count==2)]]
            assert len(roots)==168
            assert set(map(tuple,roots.reshape(-1,6)))==set(map(tuple,q['xyz'].reshape(-1,6)))
    print('Checked 1,512 bisected panels, 216 unchanged tip panels, both rings, 4,176 wall triangles and 168 root edges.')

def fields():
    runs,fields,tri,match,whole=gather()
    d=csv('levels')
    assert len(d)==432 and (d.GHz==10).all()
    ref=pd.read_csv(R9/'R5/levels.csv')
    for k in ['ref_dBsm','range_dB','depth_dB','az_deg','el_deg','po_dBsm','option_dBsm']:eq(d[k],ref[k])
    assert np.array_equal(d.pol,ref.pol)
    assert np.array_equal(d.screened,d.range_dB<=.5)
    assert np.array_equal(d.screened,d.el_deg==0)
    eq(np.ptp(tri[4:],axis=0).ravel(),pd.read_csv(R9/'R2/wall/levels.csv').range_dB)
    for name,a in [('range_25_dB',tri),('range_8_dB',match),('range_4_dB',tri[:4]),('range_dB',whole)]:
        eq(d[name],np.ptp(a,axis=0).ravel())
    for k,x in fields.items():
        z=db(x)
        eq(d[k+'_dBsm'],z.ravel())
        eq(d[k+'_dB'],z.ravel()-d.ref_dBsm)
        eq(d[k+'_best_dB'],abs(z-whole).min(0).ravel())
        eq(d[k+'_worst_dB'],abs(z-whole).max(0).ravel())
    for key,t in runs.items():
        assert t['mode'].tolist()==[32,40]
        assert t['meridian']==733
        assert t['residual'].max()<1.e-8 and t['audit'][:,-1].max()<1.e-9
        assert t['sym'].max()<1.e-8 and t['projection']<2.e-9
        assert np.isfinite(t['root']).all()
        eq(t['seams'],[.2159,.0381])
        np.testing.assert_array_equal(t['root_xyz'],runs['orig9']['root_xyz'])
        if key.endswith('18'):
            assert t['rows']==16080 and t['triangles']==10656
            with np.load(HERE/f"mesh_{int(key=='rev18')}.npz") as f:
                v=f['triangles']
                eq(t['band_mm'],1000*np.linalg.norm(v-np.roll(v,1,axis=1),axis=-1).max())
        row=csv('cost').query('group==@key').iloc[0]
        for val in ['cpu_s','wall_s','peak_MiB','cond','residual']:eq(row[val],t[val][-1])
    x=csv('shifts')
    assert len(x)==len(d)*len(pairs)==2592
    for tag,a,b in pairs:
        t=x[x.change==tag]
        u,v=fields[a],fields[b]
        eq(t.first_dBsm,db(u).ravel());eq(t.second_dBsm,db(v).ravel())
        eq(t.depth_dB,(db(u).max(0)-db(u)).ravel())
        eq(t.signed_dB,(db(v)-db(u)).ravel())
        eq(t.abs_dB,abs(t.signed_dB))
        eq(t.phase_deg,np.angle(v/u,deg=True).ravel())
        eq(t.field_change_mm,1000*abs(v-u).ravel())
        assert np.array_equal(t.over3,t.abs_dB>3) and np.array_equal(t.within_half,t.abs_dB<=.5)
    prev=pd.read_csv(R9/'R2/wall/stages.csv')
    eq(x[x.change=='diagonal9'].signed_dB,prev[prev.change=='fins_only'].signed_dB)
    for file,keys in [('by_region',['region']),('by_cut',['el_deg','pol']),
                      ('by_pol',['region','pol']),('by_depth',['depth_from_dB'])]:
        for q in csv(file).itertuples():
            t=x[x.change==q.change]
            for key in keys:t=t[t[key]==getattr(q,key)]
            assert (len(t),t.over3.sum(),t.within_half.sum())==(q.n,q.over3,q.within_half)
            eq(q.rms_mm,np.sqrt((t.field_change_mm**2).mean()))
            eq(q.max_dB,t.abs_dB.max())
    for q in csv('coverage').itertuples():
        t=d[(d.el_deg==0)==(q.region=='broadside')]
        if q.pol!='both':t=t[t.pol==q.pol]
        old=abs(t.orig9_dBsm-t.rev9_dBsm)>3
        new=abs(t.orig18_dBsm-t.rev18_dBsm)>3
        assert (q.old,q.new,q.gained,q.lost,q.retained)==(old.sum(),new.sum(),(old&~new).sum(),
                                                            (~old&new).sum(),(~old&~new).sum())
        assert q.worse==(abs(t.orig9_dBsm-t.rev9_dBsm)<abs(t.orig18_dBsm-t.rev18_dBsm)).sum()
        for name,key in [('fine','range_4_dB'),('matched','range_8_dB'),('coupled','range_25_dB'),('independent','range_dB')]:
            assert getattr(q,name+'_half')==(t[key]<=.5).sum()
            assert getattr(q,name+'_over3')==(t[key]>3).sum()
    for q in csv('bands').itertuples():
        t=d[d.depth_from_dB==q.depth_from_dB]
        if q.scope=='screened':t=t[t.screened]
        y=abs(t[q.method+'_dB'])>3
        z=abs(t.po_dB)>3
        assert (q.n,q.over3,q.gained,q.lost)==(len(t),y.sum(),(z&~y).sum(),(~z&y).sum())
    # Check root changes through the edge-length weighted squared flux.
    for q in csv('root').itertuples():
        a,b=next((i,j) for label,i,j in pairs if label==q.change)
        e={'oblique':[0,2],'broadside':[1],'all':[0,1,2]}[q.region]
        p={'VV':[0],'HH':[1],'both':[0,1]}[q.pol]
        xyz=runs[a]['root_xyz']
        length=np.linalg.norm(xyz[:,1]-xyz[:,0],axis=1)
        def norm(f):
            z=f[:,:,e,:][:,:,:,p]
            return np.sqrt((abs(z)**2/length[:,None,None,None]).sum())
        u,v=runs[a]['root'][-1],runs[b]['root'][-1]
        eq(q.norm,norm(v-u));eq(q.relative,norm(v-u)/norm(u))
    assert len(list(HERE.glob('*.png')))==9
    print('Verified 25 coupled and five whole-surface controls, 2,592 signed pair differences, costs, root currents and depth tables.')

if __name__=='__main__':
    geometry()
    if 'mesh' not in sys.argv:fields()
