"""Rebuild R2 from stored fields, paired integration experiments and local matrix blocks."""
import importlib.util
import math
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from samples import HERE,choose
from edges import mapping
from replay import select
from finer import R15

sys.path.insert(0,str(R15))
spec=importlib.util.spec_from_file_location('round15',R15/'check.py')
old=importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
sys.path.insert(0,str(HERE.parent/'R1'))
import traces
STAGES=['base','higher','self','base_touching','touching']
BASES='TLGF'
PAIRS=[('base','higher'),('base','self'),('higher','self'),('self','touching'),('higher','touching'),('base','touching'),('base','base_touching'),('base_touching','touching')]
load=old.load

def relative(x,y):
    return np.linalg.norm(x-y,axis=(-2,-1))/np.linalg.norm(y,axis=(-2,-1))

def local():
    m=load(HERE/'mesh.npz')
    assert abs(m['k']-2*np.pi*1.e10/299792458)<1.e-11
    # Exact normalized triangle moments including the quadrature Jacobian.
    for key,n,degree in [('base_far',7,5),('far',12,6),('base_near',25,8),
                         ('near',36,10),('base_hi',144,22),('hi',256,30)]:
        rule=m[key]
        assert rule.shape==(n,4) and rule.min()>0
        np.testing.assert_allclose(rule[:,:3].sum(1),1,atol=1.e-13,rtol=0)
        f=math.factorial
        for i in range(degree+1):
            for j in range(degree+1-i):
                value=(rule[:,0]**i*rule[:,1]**j)@rule[:,3]
                assert abs(value/(2*f(i)*f(j)/f(i+j+2))-1)<1.e-12
    t=m['t']
    np.testing.assert_array_equal(t[:4176],load(old.R14/'band.npz')['T'][:4176])
    a=load(HERE/'samples.npz')
    selected=choose(t)
    assert len(selected)==len(set(tuple(x[:2]) for x in a['pairs']))==38
    np.testing.assert_array_equal(list(selected),a['labels'])
    np.testing.assert_allclose(list(selected.values()),a['pairs'],rtol=1.e-12,atol=1.e-14)
    d=pd.DataFrame(a['pairs'],columns=['i','j','shared','ratio','stretch'])
    d=d.astype({k:int for k in ['i','j','shared']})
    d.insert(0,'pair',a['labels'])
    d[['order1','order2']]=a['orders']
    x,y,z,w=a['blocks'].transpose(1,0,2,3)
    d['base_rel']=relative(x,w)
    d['higher_rel']=relative(y,w)
    d['repeat_rel']=relative(z,w)
    assert (d.higher_rel<d.base_rel).all() and d.repeat_rel.max()<1.e-8
    pieces=[]
    for kind in ['self','edge']:
        a=load(HERE/(kind+'_blocks.npz'))
        if kind=='self':
            ids=np.arange(len(t))
            i,j=ids,ids
            b,h,lo,hi=a['terms']
            assert (relative(b,hi)>relative(h,hi)).all()
            sub=d.i==d.j
            np.testing.assert_allclose(w[sub],hi[d.i[sub]],atol=1.e-13,rtol=1.e-10)
        else:
            p,_,_=mapping(t)
            np.testing.assert_array_equal(p,a['pairs'])
            i,j=p.T
            h,lo,hi=a['terms']
            orig=load(HERE/'base_edges.npz')
            np.testing.assert_array_equal(orig['pairs'],p)
            b=orig['terms']
            sub=d.shared==2
            ids={tuple(x):pos for pos,x in enumerate(p)}
            idx=[ids[x] for x in zip(d.i[sub],d.j[sub])]
            assert max(relative(w[sub],hi[idx]))<1.e-9
            assert max(relative(x[sub],b[idx]))<1.e-10
            assert max(relative(y[sub],h[idx]))<1.e-10
        assert max(relative(lo,hi))<1.e-9
        assert len(i)==(13104 if kind=='self' else 19560)
        part=np.array(['wall','joint','fin'])[(i>=4176).astype(int)+(j>=4176)]
        assert sum(part=='joint')==(0 if kind=='self' else 168)
        # Same panel uses a single Gauss order. A shared edge uses
        # independent angular and radial orders, both reported here.
        num=a['orders']
        pieces.append(pd.DataFrame(dict(pair=kind,i=i,j=j,part=part,
                    order=num[:,1] if kind=='self' else num[:,0],
                    radial=num[:,1],base_rel=relative(b,hi),higher_rel=relative(h,hi),repeat_rel=relative(lo,hi))))
    rows=[]
    blocks=pd.concat(pieces,ignore_index=True)
    for kind,p in blocks.groupby('pair',sort=False):
        for key,s in [('all',p),*p.groupby('part',sort=False)]:
            rows.append(dict(pair=kind,part=key,panels=len(s),base_median=s.base_rel.median(),
                   base_max=s.base_rel.max(),improved=(s.higher_rel<s.base_rel).sum(),higher_median=s.higher_rel.median(),
                   higher_max=s.higher_rel.max(),repeat_max=s.repeat_rel.max(),
                   max_order=s.order.max(),max_radial=s.radial.max()))
    return t,d,blocks,pd.DataFrame(rows)

def inputs(t):
    base=load(R15/'A_S.npz')
    fields={'base':base,'higher':load(HERE/'A_S.npz'),'self':load(HERE/'self.npz'),
            'base_touching':load(HERE/'base_touching.npz'),'touching':load(HERE/'touching.npz')}
    with np.load(HERE.parent/'R1/currents.npz') as prior:
        for kind in 'TLG':
            for key in ('_amp','_root'):
                earlier=base[kind+key]
                assert np.linalg.norm(prior[kind+'12'+key]-earlier)<1.e-8*np.linalg.norm(earlier)
    sides=base['sides']
    points=np.broadcast_to(base['points'][0,:,None,:],sides.shape)
    fin=np.stack([sides,np.roll(sides,-1,axis=1),points],axis=2)
    np.testing.assert_array_equal(fin.reshape(-1,3,3),t[4176:])
    assert base['n_tri']==13104 and base['n_edges']==19752 and sides.shape==(2232,4,3)
    assert base['root_xyz'].shape==(168,2,3)
    costs=[];stats=[]
    for stage,x in fields.items():
        for key in ['root_xyz','sides','points','ratio','n_tri','n_edges','H','W']:
            np.testing.assert_array_equal(x[key],base[key])
        extras=sum(float(x[k]) for k in x if k.endswith('_extra_cpu'))
        if stage in ['base','higher']:
            assert x['projected_error']<1.e-9 and np.max(abs(x['audit'][:,-1]))<1.e-9
            assert 1<x['body_cond']<1.e14 and x['window_check']<1.e-13
            cpu,wall,peak,assembly=[float(x[k]) for k in ['cpu_s','wall_s','peak_MiB','assembly']]
            export=float(x.get('store_cpu_s',0))
            assert cpu>extras+assembly+export
        else:
            assert x['action']<1.e-10
            assert x['symmetry']<1.e-9 and x['rotation'].max()<1.e-7
            cpu,wall,peak=x['cost']
            assembly=export=0.
        costs.append(dict(stage=stage,cpu_s=cpu,wall_s=wall,peak_MiB=peak,assembly_s=assembly,
                          store_s=export,solve_s=extras,common_s=cpu-extras-export))
        for basis in BASES:
            z={k[2:]:v for k,v in x.items() if k.startswith(basis+'_')}
            assert z['dof']==(15288 if basis=='G' else 13056)
            assert z['amp'].shape==(72,3,2) and z['root'].shape==(168,18,3,2)
            assert np.isfinite(z['amp']).all() and np.isfinite(z['root']).all()
            np.testing.assert_array_equal(z['amp'],np.tile(z['amp'][:18],(4,1,1)))
            assert max(z['projected'],z['residual'],z['commute'])<1.e-8
            assert 1<z['cond']<1.e15 and z['extra_cpu']>0
            stats.append(dict(stage=stage,basis=basis,**{k:float(v) for k,v in z.items() if v.ndim==0}))
    for stage in ['self_blocks','edge_blocks','base_edges']:
        cpu,wall,peak=load(HERE/(stage+'.npz'))['cost']
        costs.append(dict(stage=stage,cpu_s=cpu,wall_s=wall,peak_MiB=peak,assembly_s=cpu,
                          store_s=0.,solve_s=0.,common_s=cpu))
    cpu,wall,peak,asm=load(HERE/'entries.npz')['cost']
    costs.append(dict(stage='base_repeat',cpu_s=cpu,wall_s=wall,peak_MiB=peak,assembly_s=asm,
                      store_s=0.,solve_s=0.,common_s=cpu))
    return fields,pd.DataFrame(costs),pd.DataFrame(stats)

def entries():
    e=load(HERE/'entries.npz')
    s=load(HERE/'samples.npz')
    ids=select(e['ed'],e['root'],s['pairs'][:,:2].astype(int))
    assert len(ids)==828 and np.max(e['repeat'][:3])<1.e-10 and e['repeat'][3]<1.e-8
    np.testing.assert_array_equal(ids,e['locations'])
    actual=e['changes'].sum(0)
    expected=e['values'][:,1]-e['values'][:,0]
    identity=np.linalg.norm(actual-expected)/np.linalg.norm(expected)
    assert identity<1.e-8,identity
    delta=abs(actual-expected)
    return pd.DataFrame(dict(row=ids[:,0],col=ids[:,1],sector_real=actual.real,
          sector_imag=actual.imag,panel_real=expected.real,panel_imag=expected.imag,gap=delta))
def levels_and_changes(fields):
    d,previous,ref=old.controls()
    targets,ops=traces.operators(fields['base']['root_xyz'],'A',False)
    for name,e in targets.items():
        if name in old.CONTROLS:
            np.testing.assert_allclose(old.db(e),d[name+'_dBsm'],atol=1.e-8,rtol=0)
        else:
            d[name+'_dBsm']=old.db(e)
    batch=[];changes=[]
    for basis in BASES:
        amp={key:x[basis+'_amp'].ravel() for key,x in fields.items()}
        root={key:x[basis+'_root'] for key,x in fields.items()}
        db={key:old.db(z) for key,z in amp.items()}
        for key,z in amp.items():
            t=d.copy()
            t['stage']=key;t['basis']=basis
            t['level_dBsm']=db[key]
            t['real_m']=z.real;t['imag_m']=z.imag
            t['phase_deg']=np.angle(z*ref.conj(),deg=True)
            t['error_mm']=abs(z-ref)*1.e3
            t['base_dBsm']=db['base']
            t['delta_dB']=db[key]-db['base']
            for ctrl in old.CONTROLS:
                t[ctrl+'_dB']=db[key]-d[ctrl+'_dBsm']
            for name in ('fit_F871','fit_S24'):
                t[name+'_dB']=db[key]-d[name+'_dBsm']
            for label,value in traces.measures(root[key],ops).items():
                t[label]=value
            t['miss_count']=np.sum(abs(t[[k+'_dB' for k in old.CONTROLS]])>3,axis=1)
            batch.append(t)
        for a,b in PAIRS:
            t=d[old.ID+['region','ref_dBsm','eight_range_dB','depth_dB',
                        'depth_bin','stable','eight','components']].copy()
            t['basis']=basis
            t['from_rule']=a
            t['to_rule']=b
            t['first_dBsm']=db[a]
            t['second_dBsm']=db[b]
            t['change_dB']=db[b]-db[a]
            t['first_depth_dB']=np.tile(db[a].reshape(72,6).max(0),72)-db[a]
            t['first_bin']=np.minimum(30,10*np.floor(t.first_depth_dB/10)).astype(int)
            t['phase_deg']=np.angle(amp[b]*amp[a].conj(),deg=True)
            t['movement_mm']=abs(amp[b]-amp[a])*1.e3
            deltar=np.linalg.norm(root[b]-root[a],axis=0)
            t['flux_rel']=np.tile(deltar/np.linalg.norm(root[a],axis=0),(4,1,1)).ravel()
            t['first_miss']=abs(db[a]-d.ref_dBsm)>3
            t['second_miss']=abs(db[b]-d.ref_dBsm)>3
            changes.append(t)
    return pd.concat(batch,ignore_index=True),pd.concat(changes,ignore_index=True)

def scores(d,by):
    rows=[]
    for test in old.TESTS:
        cols=['basis','stage',*by]
        for keys,t in d[d[test]].groupby(cols,sort=False):
            z=abs(t.F871_dB)
            miss=z>3
            before=abs(t.base_dBsm-t.ref_dBsm)>3
            row=dict(selection=test,**dict(zip(cols,keys)),n=len(t),miss=miss.sum(),
                     gain=(before&~miss).sum(),loss=(~before&miss).sum(),
                     over_half=(z>.5).sum(),median_dB=z.median(),max_dB=z.max(),
                     miss_all8=(t.miss_count==8).sum(),miss_any8=(t.miss_count>0).sum())
            for label in ('F871_r18','F871_r2','S24_r18','fit_F871_r18','plain_span_r18'):
                row['median_'+label]=t[label].median()
            row['pass_root_over_half']=((~miss)&(t.F871_r18>.5)).sum()
            for k in [*old.CONTROLS,'fit_F871','fit_S24']:
                row['miss_'+k]=(abs(t[k+'_dB'])>3).sum()
            rows.append(row)
    return pd.DataFrame(rows)

def summary(p,by):
    rows=[]
    cols=['basis','from_rule','to_rule',*by]
    for keys,t in p.groupby(cols,sort=False):
        z=abs(t.change_dB)
        a,b=t.first_miss,t.second_miss
        rows.append(dict(**dict(zip(cols,keys)),n=len(t),over3=(z>3).sum(),over_half=(z>.5).sum(),
                     median_dB=z.median(),max_dB=z.max(),median_flux=t.flux_rel.median(),
                     max_flux=t.flux_rel.max(),rms_mm=old.rms(t.movement_mm),
                     max_mm=t.movement_mm.max(),max_phase_deg=abs(t.phase_deg).max(),
                     gain=(a&~b).sum(),loss=(~a&b).sum(),
                     close_both_miss=((z<=.5)&a&b).sum(),
                     close_both_miss_eight=((z<=.5)&a&b&t.eight).sum()))
    return pd.DataFrame(rows)

def outputs():
    t,samples,blocks,localtotal=local()
    fields,costs,stats=inputs(t)
    d,p=levels_and_changes(fields)
    score=scores(d,[])
    assert len(d)==20*432 and len(p)==32*432
    anchor=score[(score.selection=='all')&(score.stage=='base')]
    assert dict(zip(anchor.basis,anchor.miss))==dict(T=208,L=24,G=36,F=112)
    final=score[(score.selection=='all')&(score.stage=='touching')]
    assert dict(zip(final.basis,final.miss))==dict(T=176,L=24,G=36,F=108)
    for b in 'LG':
        q=p[p.basis==b]
        assert (q.first_miss==q.second_miss).all()
    assert not d[(d.basis=='L')&d.eight].miss_count.any()
    change=p[(p.from_rule=='base')&(p.to_rule=='touching')&(p.basis=='T')]
    assert (abs(change.change_dB)>3).sum()==100
    rest=p[(p.from_rule=='base_touching')&(p.to_rule=='touching')&(abs(p.change_dB)>3)]
    assert len(rest)==8 and rest.basis.eq('T').all() and rest.eight.all()
    assert set(rest.az_deg%90)=={40,50} and rest.el_deg.eq(60).all() and rest.pol.eq('HH').all()
    return {'samples.csv':samples,'entries.csv':entries(),'blocks.csv.gz':blocks,'local.csv':localtotal,
            'costs.csv':costs,'solve.csv':stats,'levels.csv.gz':d,'scores.csv':score,
            'score_cuts.csv':scores(d,['el_deg','pol']),'score_depth.csv':scores(d,['depth_bin']),
            'changes.csv.gz':p,'summary.csv':summary(p,[]),'cuts.csv':summary(p,['el_deg','pol']),
            'depth.csv':summary(p,['first_bin'])}

def main(generate):
    data=outputs()
    for name,frame in data.items():
        assert not frame.isna().any().any()
        path=HERE/name
        if generate:
            opt={'method':'gzip','mtime':0} if name.endswith('.gz') else None
            frame.to_csv(path,index=False,compression=opt)
        else:
            pd.testing.assert_frame_equal(frame,pd.read_csv(path),check_dtype=False,
                                          atol=2.e-10,rtol=1.e-8)
    if generate:
        from show_rules import draw
        draw(HERE,data['levels.csv.gz'],BASES,STAGES)
    from PIL import Image
    for basis in BASES:
        with Image.open(HERE/(basis+'.png')) as im:im.verify()
    print('Checked 38 local pairs, 13,104 self and 19,560 shared-edge blocks, four current spaces, five integration choices and eight controls.')

if __name__=='__main__':
    assert sys.argv[1:] in [[],['generate']]
    main(bool(sys.argv[1:]))
