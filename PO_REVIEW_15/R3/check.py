"""Audit physical geometry and compare a cylinder and a tapered aft section."""
import sys
import numpy as np
import pandas as pd
from hull import HERE,b,make,physical,whole,mesh,stream
sys.path.insert(0,str(b.R12/'R2'))
import analyze as a

GRID=['F871','S24']
DRAWS=['A','B']
NOSE=HERE.parents[1]/'PO_REVIEW_14/R3'
OLD={'A':[b.R12/'R2/n56.npz',b.R12/'R7/span24.npz'],
     'B':[b.HERE/(name+'.npz') for name in GRID]}
LOOK=['az_deg','el_deg','pol']
FIELDS=['amp','increment','bare']

def verify(case,grid):
    short=grid=='compact'
    d=a.field(HERE/f'{case}_{grid}.npz',False)
    assert d['case']==case and d['grid']==grid and d['nose']=='ogive' and d['aft']=='cylinder'
    assert d['drive_order']==4 and bool(d['compact'])==short
    np.testing.assert_array_equal(d['rule'],[2,4,6])
    np.testing.assert_array_equal(d['az'],a.AZ)
    np.testing.assert_array_equal(d['el'],a.EL)
    model=make(case,2,2,2,True) if short else make(case,32,16 if grid=='F871' else 24,56,False)
    for key,value in model[-1].items():np.testing.assert_allclose(d[key],value,atol=1.e-12,rtol=1.e-12)
    np.testing.assert_allclose(d['meridian'],model[0][0,:,[0,3]],atol=1.e-14,rtol=0)
    _,_,ids,_,stats=physical(case,model)
    assert stats['trace_edges']==(24 if short else 264)
    assert stats['physical_edges']==d['unknowns'] and stats['physical_panels']==d['panels']
    assert stats['euler']==2 and stats['holes']==4*d['n']
    np.testing.assert_array_equal(d['root_ids'],ids)
    assert d['roots'].shape==(4,len(ids),108)
    m=2*int(d['intervals'])-1
    assert d['disk_bytes']==16*(49*m**2+96*m*int(abs(model[3]).max()))
    np.testing.assert_array_equal(np.sort(d['ranks'][:,0]),np.arange(96))
    assert d['ranks'][:,2].max()<5.e-10 and d['diag'][:,1].max()<1.e-7
    assert d['symmetry'].max()<1.e-7 and np.isfinite(d['roots']).all()
    for key in FIELDS:
        assert d[key].shape==(72,3,2) and np.isfinite(d[key]).all()
        np.testing.assert_array_equal(d[key],a.tiles(d[key][:18]))
    np.testing.assert_allclose(d['bare'],a.tiles(d['bare_modes'].sum(0)),rtol=0,atol=1.e-11)
    np.testing.assert_allclose(d['increment'],a.tiles(d['sector'].sum(0).reshape(18,3,2)),rtol=0,atol=1.e-11)
    for j in range(4):
        np.testing.assert_allclose(d['sector'][j].reshape(18,3,2),
            d['arm_terms'][j]+d['wall_terms'][(-j)%4::4].sum(0),atol=1.e-11)
    if short:
        b.direct_check(d)
    else:
        # New span panels renumber the arm fluxes. Compare physical locations,
        # adjacent sides and orientations after sorting by each grid's own IDs.
        trace=model[3][-66:]
        labels=trace[trace!=0]
        order=np.argsort(abs(labels))
        np.testing.assert_array_equal(abs(labels[order])-1,ids)
        d['trace']=(model[2][-66:][order],np.nonzero(trace)[1][order],np.sign(labels[order]))
    return d

def inputs(case):
    old=[a.field(f,False) for f in OLD[case]]
    new=[verify(case,key) for key in GRID]
    for ref,current in zip(old,new):
        for k in ['n','M','intervals','span','frozen','root_ids','panels','unknowns','az','el','rule','GHz']:
            np.testing.assert_array_equal(ref[k],current[k])
    for x,y in (old,new):
        np.testing.assert_array_equal(x['bare'],y['bare'])
    for x,y in zip(new[0]['trace'],new[1]['trace']):np.testing.assert_array_equal(x,y)
    # The last term is a test of the complex partition, with no refitting.
    held=[dict(amp=q['bare']+p['increment']) for p,q in zip(old,new)]
    for p,q,h in zip(old,new,held):
        np.testing.assert_allclose(h['amp']-q['amp'],p['increment']-q['increment'],atol=1.e-12)
    return dict(cylinder=new,taper=old,held=held)

def audit(case,data):
    rows=[]
    for grid,q in zip(GRID,data['cylinder']):
        rows.append(dict(case=case,grid=grid,**{k:q[k].item() for k in
                         ['cpu_s','wall_s','peak_MiB','disk_bytes','panels','unknowns','root_edges']},
                         max_condition=q['diag'][:,0].max(),worst_shell_mode=q['diag'][:49,0].argmax(),
                         order6_condition=q['diag'][6,0],max_residual=q['diag'][:,1].max(),
                         max_probe=q['ranks'][:,2].max(),max_symmetry=q['symmetry'].max()))
    return rows

def compact(case):
    q=verify(case,'compact')
    row=dict(case=case,panels=int(q['panels']),currents=int(q['unknowns']),trace=int(q['root_edges']))
    for field,control in [('amp','direct_total'),('bare','direct_bare'),('roots','direct_roots')]:
        row[field+'_relative']=whole.relative(q[field],q[control])
        if field!='roots':
            row[field+'_max_dB']=abs(a.db(q[field])-a.db(q[control])).max()
    return row

def basis():
    q=pd.DataFrame(dict(GHz=10,**{k:v.ravel() for k,v in zip(LOOK,a.CUT)}))
    q['region']=np.where(q.el_deg==0,'broadside','oblique')
    return q

def levels(case,data):
    rows=[]
    for key in FIELDS:
        q=basis()
        q['case']=case
        q['field']=key
        c=data['cylinder'][0][key]
        peak=a.db(c).max(0)
        q['depth_dB']=(peak-a.db(c)).ravel()
        q['depth_bin']=10*(q.depth_dB//10)
        for hull,pair in data.items():
            if hull=='held' and key!='amp':continue
            x,y=[v[key] for v in pair]
            q[hull+'_span_dB']=(a.db(y)-a.db(x)).ravel()
            q[hull+'_span_phase_deg']=a.phase(y,x).ravel()
            q[hull+'_span_relative']=abs(y/x-1).ravel()
            q[hull+'_stable']=q[hull+'_span_dB'].abs()<=.5
            for g,z,ref in zip(GRID,[x,y],data['cylinder']):
                r=ref[key]
                name=hull+'_'+g
                q[name+'_dBsm']=a.db(z).ravel()
                q[name+'_dB']=(a.db(z)-a.db(r)).ravel()
                q[name+'_phase_deg']=a.phase(z,r).ravel()
                q[name+'_mm']=(1000*abs(z-r)).ravel()
        if key=='amp':
            for hull in ['cylinder','taper']:
                for g,z in zip(GRID,data[hull]):
                    q[hull+'_'+g+'_increment_to_bare_deg']=a.phase(z['increment'],z['bare']).ravel()
        rows.append(q)
    for hull in ['taper','cylinder']:
        joint=np.logical_and.reduce([q[hull+'_stable'] for q in rows])
        phasor=np.logical_and.reduce([q[hull+'_span_relative']<=1-10**(-.5/20) for q in rows])
        for q in rows:
            q[hull+'_joint']=joint
            q[hull+'_complex']=phasor
    return pd.concat(rows,ignore_index=True)

def grouped(data,keys):
    out=[]
    for idx,q in data.groupby(['case','field']+keys):
        r=dict(zip(['case','field']+keys,idx))
        r.update(n=len(q),cylinder_joint=q.cylinder_joint.sum(),cylinder_complex=q.cylinder_complex.sum())
        for h in ['cylinder','taper']:
            e=q[h+'_span_dB'].abs()
            r[h+'_span_over_half']=(e>.5).sum()
            r[h+'_span_over3']=(e>3).sum()
            r[h+'_span_max_dB']=e.max()
        for h in (['taper','held'] if r['field']=='amp' else ['taper']):
            v=q[h+'_F871_dB'].abs()
            w=q[h+'_S24_dB'].abs()
            r[h+'_over3']=(v>3).sum()
            r[h+'_S24_over3']=(w>3).sum()
            r[h+'_over3_both']=((v>3)&(w>3)).sum()
            r[h+'_max_dB']=v.max()
        if r['field']=='amp':
            stable=q.cylinder_stable&q.taper_stable
            r['matched']=stable.sum()
            r['held_over3_matched']=(stable&(q.held_F871_dB.abs()>3)).sum()
            r['held_gain']=((q.taper_F871_dB.abs()>3)&(q.held_F871_dB.abs()<=3)).sum()
            r['held_loss']=((q.taper_F871_dB.abs()<=3)&(q.held_F871_dB.abs()>3)).sum()
            r['held_S24_gain']=((q.taper_S24_dB.abs()>3)&(q.held_S24_dB.abs()<=3)).sum()
            r['held_S24_loss']=((q.taper_S24_dB.abs()<=3)&(q.held_S24_dB.abs()>3)).sum()
        out.append(r)
    return pd.DataFrame(out)

def paired(data):
    # Same index throughout, with the sign always read as B minus A.
    x,y=[data[(data['case']==c)&(data.field=='amp')].reset_index(drop=True) for c in DRAWS]
    pd.testing.assert_frame_equal(x[LOOK],y[LOOK])
    d=y[['GHz',*LOOK,'region','depth_dB','depth_bin']].copy()
    for h in ['cylinder','taper','held']:
        for g in GRID:
            t=h+'_'+g
            for case,q in zip(DRAWS,[x,y]):d[t+'_'+case+'_dBsm']=q[t+'_dBsm']
            d[t+'_change_dB']=y[t+'_dBsm']-x[t+'_dBsm']
            if h!='cylinder':
                d[t+'_departure_dB']=d[t+'_change_dB']-d['cylinder_'+g+'_change_dB']
        d[h+'_span_dB']=d[h+'_S24_change_dB']-d[h+'_F871_change_dB']
        changes=d[[h+'_'+g+'_change_dB' for g in GRID]]
        clear=(changes.min(1)>.5)|(changes.max(1)<-.5)
        d[h+'_eligible']=clear&x[h+'_stable']&y[h+'_stable']
        if h!='held':
            # Requiring all four matched and unmatched combinations is stricter.
            A=d[[h+'_'+g+'_A_dBsm' for g in GRID]]
            B=d[[h+'_'+g+'_B_dBsm' for g in GRID]]
            d[h+'_low_dB']=B.min(1)-A.max(1)
            d[h+'_high_dB']=B.max(1)-A.min(1)
            sure=(d[h+'_low_dB']>.5)|(d[h+'_high_dB']<-.5)
            d[h+'_robust']=sure&d[h+'_eligible']&x[h+'_joint']&y[h+'_joint']&x[h+'_complex']&y[h+'_complex']
        if h!='cylinder':
            d[h+'_opposite']=d[h+'_F871_change_dB']*d.cylinder_F871_change_dB<0
    d['flip_both']=d.taper_opposite&(d.taper_S24_change_dB*d.cylinder_S24_change_dB<0)&(
        d.taper_F871_change_dB*d.taper_S24_change_dB>0)
    d['common']=d.cylinder_eligible&d.taper_eligible
    d['robust']=d.cylinder_robust&d.taper_robust
    assert not (d.robust&~d.common).any()
    prior=pd.read_csv(HERE.parents[1]/'PO_REVIEW_13/R8/change.csv')
    pd.testing.assert_frame_equal(d[LOOK],prior[LOOK])
    np.testing.assert_array_equal(d.taper_eligible,prior.eligible)
    for g in GRID:
        np.testing.assert_allclose(d['taper_'+g+'_change_dB'],prior[g+'_change_dB'],rtol=0,atol=1.e-11)
    d['wider']=d.robust&prior.eight_joint
    d['taper_eight_low_dB']=prior.eight_low
    d['taper_eight_high_dB']=prior.eight_high
    assert d.loc[d.region=='oblique','taper_eligible'].sum()==188
    # Match all three hulls before attributing different flip rates to the
    # different perturbations. Both changes start on the same tapered ogive.
    nose=pd.read_csv(NOSE/'paired.csv.gz')
    pd.testing.assert_frame_equal(d[LOOK],nose[LOOK])
    for g in GRID:
        np.testing.assert_allclose(d['taper_'+g+'_change_dB'],nose['ogive_'+g+'_change_dB'],rtol=0,atol=1.e-11)
        d['cone_'+g+'_change_dB']=nose['cone_'+g+'_change_dB']
        d['nose_'+g+'_departure_dB']=nose['ogive_'+g+'_departure_dB']
    d['nose_opposite']=nose.ogive_opposite
    d['cone_low_dB']=nose.cone_low_dB
    d['cone_high_dB']=nose.cone_high_dB
    for label in ['common','robust','wider']:
        d['three_'+label]=d[label]&nose[label]
    return d

def changes(data,keys):
    out=[]
    for idx,d in data.groupby(['region']+keys):
        if not isinstance(idx,tuple):idx=(idx,)
        for flag in ['all','cylinder_eligible','common','robust','wider','three_common','three_robust','three_wider']:
            q=d if flag=='all' else d[d[flag]]
            r=dict(zip(['region']+keys,idx))
            r.update(selection=flag,n=len(q),distinct=len(q[q.az_deg<90]),flip_both=q.flip_both.sum(),
                     max_span_dB=q.cylinder_span_dB.abs().max(),span_over3=(q.cylinder_span_dB.abs()>3).sum())
            for h in ['taper','held','nose']:
                r[h+'_opposite']=q[h+'_opposite'].sum()
                r[h+'_over3']=(q[h+'_F871_departure_dB'].abs()>3).sum()
                r[h+'_S24_over3']=(q[h+'_S24_departure_dB'].abs()>3).sum()
                r[h+'_max_dB']=q[h+'_F871_departure_dB'].abs().max()
            out.append(r)
    return pd.DataFrame(out)

def endpoints(model,ids):
    """Physical root edges in sector-major, increasing ID order."""
    quad,ie=model[2][-66:],model[3][-66:]
    ii,jj=np.nonzero(ie)
    order=np.argsort(abs(ie[ii,jj]))
    np.testing.assert_array_equal(ie[ii,jj][order],-(ids+1))
    endpoints=np.array([[0,3],[1,2],[0,1],[3,2]])[jj]
    edges=quad[ii[:,None],endpoints][order]
    return np.stack([mesh.rotate(edges,j) for j in range(4)])

def trace_change(x,y,start,finish):
    """Compare edge-mean fluxes before and after removing incident phase."""
    d,_=whole.looks(a.AZ[:18],a.EL)
    k=2*np.pi*10/.299792458
    direction=np.repeat(d,2,axis=0)
    phase=np.exp(1j*k*((finish-start).mean(axis=2)@direction.T))
    def density(values,edges):
        return values/np.linalg.norm(edges[:,:,1]-edges[:,:,0],axis=-1)[:,:,None]
    x,y=density(x,start),density(y,finish)
    def relative(y):
        z=np.linalg.norm(y-x,axis=(0,1))/np.linalg.norm(x,axis=(0,1))
        return a.tiles(z.reshape(18,3,2)).ravel()
    return relative(y),relative(y/phase)

def motion(case,fields):
    """Compare two changes from the same start in one physical frame."""
    out=[];base={}
    for i,g in enumerate(GRID):
        taper=fields['taper'][i]
        cone=a.field(NOSE/f'{case}_{g}.npz',False)
        s=[16,24][i]
        old={'A':stream.make,'B':b.make}[case](32,s,56)
        start=endpoints(old,taper['root_ids'])
        finish=endpoints(make(case,32,s,56,False),taper['root_ids'])
        np.testing.assert_array_equal(start[...,2],finish[...,2])
        if i==0:
            points=(start,finish)
        else:
            for prev,now in zip(points,(start,finish)):np.testing.assert_array_equal(prev,now)
        for label,z in [('cone',cone),('cylinder',fields['cylinder'][i])]:
            np.testing.assert_array_equal(taper['root_ids'],z['root_ids'])
            t=a.shifts('taper',label,taper,z)
            t['grid']=g
            t['case']=case
            t['GHz']=10
            t['region']=np.where(t.el_deg==0,'broadside','oblique')
            # The 4-sector norm divided by 2 equals the norm over the four
            # physical arms. Root IDs refer to integrated fluxes. The aft
            # change moves those edges, so these are matched coefficients.
            x,y=[np.fft.ifft(m['roots'],axis=0) for m in (taper,z)]
            ratio=np.linalg.norm(y-x,axis=(0,1))/np.linalg.norm(x,axis=(0,1))
            np.testing.assert_allclose(t.root_rel,a.tiles(ratio.reshape(18,3,2)).ravel(),atol=1.e-12,rtol=0)
            t['density_rel'],t['adjusted_rel']=trace_change(x,y,start,finish if label=='cylinder' else start)
            if label=='cone':np.testing.assert_array_equal(t.density_rel,t.adjusted_rel)
            out.append(t)
        for label,z,edges in [('cone',cone,start),('taper',taper,start),('cylinder',fields['cylinder'][i],finish)]:
            values=np.fft.ifft(z['roots'],axis=0)
            if i==0:
                base[label]=values
            else:
                span=trace_change(base[label],values,edges,edges)[0]
                for t in out:t[label+'_span_rel']=span
    return pd.concat(out,ignore_index=True)

def motion_summary(t):
    keys=['second','grid','case','region']
    stats=a.groups(t,keys)
    cols=['density_rel','adjusted_rel','cone_span_rel','taper_span_rel','cylinder_span_rel']
    median=t.groupby(keys)[cols].median().add_prefix('median_').reset_index()
    return stats.merge(median,on=keys,validate='one_to_one')

def run(draw):
    data={c:inputs(c) for c in DRAWS}
    for h in ['cylinder','taper']:
        np.testing.assert_allclose(data['A'][h][0]['bare'],data['B'][h][0]['bare'],atol=1.e-12,rtol=0)
    raw=pd.concat([levels(c,data[c]) for c in DRAWS],ignore_index=True)
    pairs=paired(raw)
    sizes=pd.DataFrame(sum([audit(c,data[c]) for c in DRAWS],[]))
    direct=pd.DataFrame([compact(c) for c in DRAWS])
    shifts=pd.concat([motion(c,data[c]) for c in DRAWS],ignore_index=True)
    for path,t in [('levels.csv.gz',raw),('summary.csv',grouped(raw,[])),('cuts.csv',grouped(raw,['el_deg','pol'])),
                   ('depth.csv',grouped(raw,['depth_bin'])),('paired.csv.gz',pairs),('changes.csv',changes(pairs,[])),
                   ('paired_depth.csv',changes(pairs,['depth_bin'])),('paired_cuts.csv',changes(pairs,['el_deg','pol'])),
                   ('motion.csv.gz',shifts),('motion_summary.csv',motion_summary(shifts)),
                   ('timing.csv',sizes),('compact.csv',direct)]:
        a.saved(HERE,path,t,draw)
    if draw:
        from aft_charts import plot,profile,vectors,traces
        profile()
        vectors(data,pairs)
        traces(shifts)
        for case in DRAWS:
            plot(raw[(raw['case']==case)&(raw.field=='amp')],case)
            plot(raw[(raw['case']==case)&(raw.field=='increment')],case+'_increment',True)
        plot(raw[(raw['case']=='A')&(raw.field=='bare')],'bare',True)
        plot(pairs,'change',change=True)
    print('Verified cylinder meshes and decompositions, two direct replays,',len(raw),'level and',len(pairs),'design comparisons.')
if __name__=='__main__':run('generate' in sys.argv[1:])
