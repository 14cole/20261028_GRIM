"""Audit the two half-taper integrations and the cyclic correction maps."""
from pathlib import Path
from math import factorial
import sys
import numpy as np
import pandas as pd
from orientation import HERE,R16,layout,transform,project
from stress import task,classify,norm,choose
from samples import choose as sampled
from edges import mapping

def save(name,table,make):
    dest=HERE/name
    if make:
        compression=dict(method='gzip',mtime=1) if name.endswith('.gz') else None
        table.to_csv(dest,index=False,compression=compression)
    pd.testing.assert_frame_equal(pd.read_csv(dest),table.reset_index(drop=True),check_dtype=False,
                                  rtol=1.e-8,atol=1.e-14,check_exact=False)

def quadrature(case):
    with np.load(HERE/case/'mesh.npz') as m,np.load(R16/'R2/mesh.npz') as prev:
        t=m['t']
        assert abs(m['k']-2*np.pi*1.e10/299792458)<1.e-11
        rows=[]
        for key,n,degree in [('base_far',7,5),('far',12,6),('base_near',25,8),
                             ('near',36,10),('base_hi',144,22),('hi',256,30)]:
            rule=m[key]
            np.testing.assert_array_equal(rule,prev[key])
            assert rule.shape==(n,4) and rule.min()>0
            np.testing.assert_allclose(rule[:,:3].sum(1),1,atol=1.e-13,rtol=0)
            errors=[]
            for i in range(degree+1):
                for j in range(degree+1-i):
                    value=(rule[:,0]**i*rule[:,1]**j)@rule[:,3]
                    exact=2*factorial(i)*factorial(j)/factorial(i+j+2)
                    errors.append(abs(value/exact-1))
            assert max(errors)<1.e-12
            rows.append(dict(case=case,rule=key,points=n,through_degree=degree,
                             moments=len(errors),max_relative=max(errors)))
    return t,rows

def probes(case,t):
    with np.load(HERE/case/'samples.npz') as z:
        selected=sampled(t)
        assert len(selected)==len(set(tuple(x[:2]) for x in z['pairs']))==38
        np.testing.assert_array_equal(list(selected),z['labels'])
        np.testing.assert_allclose(list(selected.values()),z['pairs'],rtol=1.e-12,atol=1.e-14)
        d=pd.DataFrame(z['pairs'],columns=['i','j','shared','ratio','stretch'])
        d=d.astype({k:int for k in ['i','j','shared']})
        d.insert(0,'selection',z['labels'])
        d.insert(0,'case',case)
        d[['order1','order2']]=z['orders']
        b,h,u,v=z['blocks'].transpose(1,0,2,3)
        for key,a in [('base',b),('higher',h),('repeat',u)]:d[key+'_rel']=norm(a-v)/norm(v)
        assert np.isfinite(d.higher_rel).all() and d.repeat_rel.max()<1.e-8
        return d,(b,h,v)

def incidence(t,ed,pairs,root):
    # Confirm every shared pair by recovering the actual two faces touching each edge.
    ordered=np.argsort(abs(ed).ravel(),kind='stable')
    f=ordered[:19560*2].reshape(-1,2)
    np.testing.assert_array_equal(ed.ravel()[f[:,0]],-ed.ravel()[f[:,1]])
    a,b=f.T//3
    idx={tuple(p):q for q,p in enumerate(pairs)}
    k=np.array([idx[x] for x in zip(a,b)])
    np.testing.assert_array_equal(np.sort(k),np.arange(19560))
    # For listed pair r, shared[r] is the global, zero-based edge ID.
    shared=np.argsort(k)
    np.testing.assert_array_equal(pairs,mapping(t)[0])
    joint=(pairs[:,0]<4176)&(pairs[:,1]>=4176)
    np.testing.assert_array_equal(np.sort(shared[joint]),root)
    return shared,idx

def detailed(case,t,ed,lines,root,parts,sample,controls):
    centers=t.mean(1)
    root_faces=np.any(np.isin(abs(ed)-1,root),axis=1)
    assert root_faces.sum()==336
    result=[]
    for kind,(i,j,b,h,u,v,orders) in parts.items():
        a=classify(i)
        c=classify(j)
        cause=np.where(a==c,a,a+'-'+c)
        same=sample.i==sample.j
        if kind=='self':
            selected=same
            numbers=sample.i[selected].to_numpy()
            p=centers[i]
            shared=np.full(len(i),-1)
            order,radial=orders[:,1],orders[:,1]
        else:
            shared,lookup=incidence(t,ed,np.column_stack([i,j]),root)
            selected=sample.shared==2
            numbers=np.array([lookup[k] for k in zip(sample.i[selected],sample.j[selected])])
            p=lines[shared].mean(1)
            order,radial=orders.T
        for q,y in zip(controls,[b,h,v]):
            gap=norm(q[selected]-y[numbers])/norm(y[numbers])
            assert gap.max()<1.e-8,(case,kind,gap)
        assert (norm(u-v)/norm(v)).max()<1.e-9
        d=pd.DataFrame(dict(case=case,kind=kind,i=i,j=j,part=cause,
            incident_root=root_faces[i]|root_faces[j],shared=shared,junction=np.isin(shared,root),
            x_mm=p[:,0]*1000,y_mm=p[:,1]*1000,z_mm=p[:,2]*1000,
            az_deg=np.degrees(np.arctan2(p[:,1],p[:,0]))%360,
            radius_mm=np.linalg.norm(p[:,:2],axis=1)*1000,
            order=order,radial=radial,reference_norm=norm(v)))
        for name,q in [('base',b),('higher',h),('repeat',u)]:
            d[name+'_abs']=norm(q-v)
            d[name+'_rel']=d[name+'_abs']/d.reference_norm
        d['ratio']=d.higher_rel/d.base_rel
        d['worse']=d.ratio>1
        assert np.isfinite(d.ratio).all() and d.junction.sum()==(168 if kind=='edge' else 0)
        result.append(d)
    return pd.concat(result,ignore_index=True)

def stress_test(case,parts):
    with np.load(HERE/case/'stress.npz') as z:
        labels,i=z['labels'],z['pairs']
        desired=choose(case)
        np.testing.assert_array_equal(labels,[a[0] for a in desired])
        np.testing.assert_array_equal(i,[a[1:] for a in desired])
        rows=[]
        for name,(x,y,j),q in zip(labels,i,z['blocks']):
            kind=name.split('_')[0]
            a,b,base,high,_,v,_=parts[kind]
            assert a[j]==x and b[j]==y
            gap=norm(q-v[j])/norm(v[j])
            assert gap<1.e-9
            rows.append(dict(case=case,selection=name,i=x,j=y,order=240 if kind=='self' else 144,
                repeat_rel=gap,higher_rel=norm(high[j]-v[j])/norm(v[j]),base_rel=norm(base[j]-v[j])/norm(v[j])))
        return rows

def summarize(detail):
    out=[]
    for (case,kind),full in detail.groupby(['case','kind'],sort=False):
        groups=[('all',full),*full.groupby('part',sort=False),('touches_root_face',full[full.incident_root])]
        if kind=='edge':groups.append(('junction',full[full.junction]))
        for zone,v in groups:
            m=v.loc[v.higher_rel.idxmax()]
            a=dict(case=case,kind=kind,zone=zone,n=len(v),worse=v.worse.sum(),
                   median_base=v.base_rel.median(),median_higher=v.higher_rel.median(),
                   worst_base=v.base_rel.max(),worst_higher=m.higher_rel,repeat_max=v.repeat_rel.max(),
                   i=int(m.i),j=int(m.j),x_mm=m.x_mm,y_mm=m.y_mm,z_mm=m.z_mm,
                   base_top=np.linalg.norm(v.base_abs)/np.linalg.norm(v.reference_norm),
                   higher_top=np.linalg.norm(v.higher_abs)/np.linalg.norm(v.reference_norm),
                   median_ratio=v.ratio.median(),max_ratio=v.ratio.max(),max_order=v.order.max())
            out.append(a)
    return pd.DataFrame(out)

def root_table(detail):
    out=[]
    for case,cut in detail[detail.junction].groupby('case',sort=False):
        # Use the signed triangle boundary edge to label each root strip.
        idx=((cut.j-4176)//4)%558
        assert idx.max()<42
        arm=(cut.j-4176)//(558*4)
        pos=np.select([idx<36,idx%2==0],[idx//2,(idx-36)//2],default=(idx-37)//2)
        section=np.select([(idx<36)&(idx%2==0),idx<36,idx%2==0],
                          ['minus','plus','aft'],default='fore')
        q=cut.copy()
        q['arm']=arm
        q['section']=section
        q['position']=pos
        assert len(q[['arm','section','position']].drop_duplicates())==168
        assert (q[section=='aft'].z_mm.sub(50.8).abs()<1.e-9).all()
        assert (q[section=='fore'].z_mm.sub(203.2).abs()<1.e-9).all()
        out.append(q)
    return pd.concat(out,ignore_index=True)

def cyclic_test(roots):
    rows=[];stats=[]
    for case,d in roots.groupby('case',sort=False):
        d=d.reset_index(drop=True)
        ed=np.load(R16/'R5'/(case+'.npz'))['ed']
        p=d.shared.to_numpy()+1
        left=np.argmax(abs(ed[d.i])==p[:,None],axis=1)
        right=np.argmax(abs(ed[d.j])==p[:,None],axis=1)
        assert (right==2).all()
        i,j,b,h,_,v,_=task(case,'edge')
        with np.load(HERE/case/'cyclic.npz') as z:
            sub=z['index']
            np.testing.assert_array_equal(z['pairs'],np.column_stack([i[sub],j[sub]]))
            raw=z['blocks']
        assert raw.shape==(2,len(d),3,3,3,3)
        np.testing.assert_array_equal(i[sub],d.i)
        np.testing.assert_array_equal(j[sub],d.j)
        assert norm(raw[0,:,0,0]-b[sub]).max()<1.e-15
        assert norm(raw[1,:,0,0]-h[sub]).max()<1.e-15
        gap=norm(raw-v[None,sub,None,None])/norm(v)[None,sub,None,None]
        for a in range(3):
            for c in range(3):
                t=d[['case','i','j','arm','section','position','z_mm','az_deg']].copy()
                t['wall_shift']=a;t['fin_shift']=c
                t['wall_opposite']=(left-a)%3;t['fin_opposite']=(right-c)%3
                t['base_rel']=gap[0,:,a,c];t['higher_rel']=gap[1,:,a,c]
                t['higher_movement']=norm(raw[1,:,a,c]-raw[1,:,0,0])/norm(v[sub])
                rows.append(t)
        for section in ['all','minus','plus','aft','fore']:
            pick=(d.section==section).to_numpy() if section!='all' else np.ones(len(d),bool)
            err=gap[1,pick]
            ratios=err.max((1,2))/err.min((1,2))
            k=np.flatnonzero(pick)[ratios.argmax()]
            stats.append(dict(case=case,section=section,n=pick.sum(),improved=(err<gap[0,pick]).sum(),
                primary_median=np.median(err[:,0,0]),mean_order_median=np.median(err.mean((1,2))),
                ratio_median=np.median(ratios),ratio_max=ratios.max(),i=d.i[k],j=d.j[k],
                min_at_worst=gap[1,k].min(),max_at_worst=gap[1,k].max()))
    return pd.concat(rows,ignore_index=True),pd.DataFrame(stats)

def run(generate):
    all_blocks=[];probe_data=[];rules=[];test=[];sector=[];cost=[]
    for case in 'AB':
        t,meta=quadrature(case)
        rules.extend(meta)
        ed,lines,root=layout(case,t)
        H=transform(case,lines)
        probe,blocks=probes(case,t)
        probe_data.append(probe)
        parts={k:task(case,k) for k in ['self','edge']}
        a=detailed(case,t,ed,lines,root,parts,probe,blocks)
        all_blocks.append(a)
        test.extend(stress_test(case,parts))
        for n,name in [(2,'base'),(3,'higher')]:
            i,j=parts['edge'][:2]
            d=parts['self'][5]-parts['self'][n]
            e=parts['edge'][5]-parts['edge'][n]
            sector.extend(project(case,name,ed,root,H,d,np.column_stack([i,j]),e))
        for key in ['self_blocks','edge_blocks','base_edges','stress','cyclic']:
            with np.load(HERE/case/(key+'.npz')) as z:
                cpu,wall,mem=z['cost']
                assert min(cpu,wall,mem)>0
                cost.append(dict(case=case,stage=key,cpu_s=cpu,wall_s=wall,peak_MiB=mem))
            print(case,key,'ok',flush=True)
    detail=pd.concat(all_blocks,ignore_index=True)
    totals=summarize(detail)
    roots=root_table(detail)
    assert len(detail)==65328 and len(roots)==336
    shifts,shift_report=cyclic_test(roots)
    for dest,table in [('rules.csv',pd.DataFrame(rules)),('samples.csv',pd.concat(probe_data,ignore_index=True)),
        ('stress.csv',pd.DataFrame(test)),('blocks.csv.gz',detail),('summary.csv',totals),
        ('junctions.csv',roots),('sector.csv',pd.DataFrame(sector)),('timing.csv',pd.DataFrame(cost)),
        ('cyclic.csv.gz',shifts),('cyclic_summary.csv',shift_report)]:
        save(dest,table,generate)
    if generate:
        from figures17 import draw
        draw(detail,roots,shifts)
    print('Verified two triangle systems, 76 pair probes, 65,328 local blocks, 336 junction pairs and 16 sector checks.')
if __name__=='__main__':
    assert sys.argv[1:] in [[],['generate']]
    run(bool(sys.argv[1:]))
