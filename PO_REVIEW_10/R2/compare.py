"""Rebuild the fin-only differences and the separate whole-surface comparison."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
R9=HERE.parents[1]/'PO_REVIEW_9'
sys.path.insert(0,str(R9/'R2'))
import records as rec
sys.path.insert(0,str(rec.PREV.parent))
from study import frame,c,db,read,report,costs

base=R9/'R2'
files={'orig9':base/'wall/fields_6_10_16_s3_wall.npz',
       'rev9':base/'fields_6_10_16_s3_reverse.npz',
       'orig18':HERE/'fields_6_10_16_fin_0.npz',
       'rev18':HERE/'fields_6_10_16_fin_1.npz'}
pairs=[('diagonal9','orig9','rev9'),('diagonal18','orig18','rev18'),
       ('refine_orig','orig9','orig18'),('refine_rev','rev9','rev18'),
       ('cap_orig','orig18_low','orig18'),('cap_rev','rev18_low','rev18')]

def gather():
    runs={}
    for name,path in files.items():
        with np.load(path) as q:runs[name]=dict(q)
    fields={k:z['amp'][-1] for k,z in runs.items()}
    for k in ['orig18','rev18']:fields[k+'_low']=runs[k]['amp'][0]
    for k in ['po','option']:fields[k]=read(rec.PREV/(k+'_3.npz'))[:,:,2]
    # 21 coupled levels from Round 9 plus two new options at two mode limits.
    prior=[rec.load(k)['amp'][-1] for k in rec.old]+[rec.load('s1_std')['amp'][0]]
    prior+=[a for k in rec.new for a in rec.load(k)['amp']]
    prior.extend(read(base/'strips/fields_6_10_16_s3_strip.npz'))
    prior.extend(runs['orig9']['amp'])
    assert len(prior)==21
    current=[a for k in ('orig18','rev18') for a in runs[k]['amp'][::-1]]
    matched=current+[a for k in ('orig9','rev9') for a in runs[k]['amp']]
    all_tri=db(np.stack(current+prior))
    assert len(all_tri)==25
    # D is nominal, following the independent R9 study. These fields do not enter the triangular screen.
    whole=db(np.stack([read(R9/f'R5/full_10_{k}.npz') for k in ['d','c','q','az','dense']]))
    return runs,fields,all_tri,db(np.stack(matched)),whole

def transitions(d,fields):
    tables=[]
    for tag,i,j in pairs:
        a,b=db(fields[i]),db(fields[j])
        r=d[['GHz','az_deg','el_deg','pol']].copy()
        r['change']=tag
        r['first']=i
        r['second']=j
        r['region']=np.where(r.el_deg==0,'broadside','oblique')
        r['first_dBsm']=a.ravel()
        r['second_dBsm']=b.ravel()
        r['depth_dB']=(a.max(0)-a).ravel()
        r['depth_from_dB']=10*(r.depth_dB//10)
        r['signed_dB']=(b-a).ravel()
        r['abs_dB']=abs(r.signed_dB)
        r['over3']=r.abs_dB>3
        r['within_half']=r.abs_dB<=.5
        r['phase_deg']=np.angle(fields[j]/fields[i],deg=True).ravel()
        r['field_change_mm']=abs(fields[j]-fields[i]).ravel()*1000
        r['range_25_dB']=d.range_25_dB
        r['independent_range_dB']=d.range_dB
        tables.append(r)
    t=pd.concat(tables,ignore_index=True)
    t.to_csv(HERE/'shifts.csv',index=False)
    for source,groupby in [('by_region',['region']),('by_pol',['region','pol']),
                            ('by_depth',['depth_from_dB']),('by_cut',['el_deg','pol'])]:
        t.groupby(['change']+groupby).agg(n=('over3','size'),over3=('over3','sum'),
            within_half=('within_half','sum'),median_dB=('abs_dB','median'),
            max_dB=('abs_dB','max'),phase90_deg=('phase_deg',lambda x:np.quantile(abs(x),.9)),
            rms_mm=('field_change_mm',lambda x:np.sqrt(np.mean(x*x)))).reset_index().to_csv(HERE/(source+'.csv'),index=False)
    m=d[['GHz','az_deg','el_deg','pol','range_dB','range_4_dB','range_8_dB','range_25_dB']].copy()
    m['region']=tables[0].region
    m['old_abs_dB']=tables[0].abs_dB
    m['new_abs_dB']=tables[1].abs_dB
    m['old_depth_dB']=tables[0].depth_dB
    m['old_depth_from_dB']=tables[0].depth_from_dB
    m['gained']=(m.old_abs_dB>3)&(m.new_abs_dB<=3)
    m['lost']=(m.old_abs_dB<=3)&(m.new_abs_dB>3)
    m['worse']=m.new_abs_dB>m.old_abs_dB
    m['retained']=(m.old_abs_dB<=3)&(m.new_abs_dB<=3)
    m.to_csv(HERE/'sensitivity.csv',index=False)
    rows=[]
    for region,cut in m.groupby('region'):
        for pol,p in [('both',cut),*list(cut.groupby('pol'))]:
            z=dict(region=region,pol=pol,n=len(p),old=(p.old_abs_dB>3).sum(),new=(p.new_abs_dB>3).sum(),
                   gained=p.gained.sum(),lost=p.lost.sum(),worse=p.worse.sum(),retained=p.retained.sum())
            for count,name in [(4,'fine'),(8,'matched'),(25,'coupled'),(5,'independent')]:
                span=p['range_dB' if count==5 else f'range_{count}_dB']
                z[name+'_half']=(span<=.5).sum()
                z[name+'_over3']=(span>3).sum()
                z[name+'_max']=span.max()
            rows.append(z)
    pd.DataFrame(rows).to_csv(HERE/'coverage.csv',index=False)

def root_stats(runs):
    x=runs['orig9']['root_xyz']
    for run in runs.values():np.testing.assert_array_equal(x,run['root_xyz'])
    values={k:rec.weight(x)[:,None,None,None]*v['root'][-1] for k,v in runs.items()}
    rows=[]
    for tag,i,j in pairs[:4]:
        for group,indices in [('all',[0,1,2]),('oblique',[0,2]),('broadside',[1])]:
            for pol,p in [('both',[0,1]),('VV',[0]),('HH',[1])]:
                def extract(a):return a[:,:,indices,:][:,:,:,p].reshape(len(x),-1)
                q=extract(values[i])
                z=extract(values[j])-q
                # Use the same field normalization for all rows.
                rows.append(dict(change=tag,region=group,pol=pol,n=z.shape[1],first_norm=np.linalg.norm(q),
                    norm=np.linalg.norm(z),relative=np.linalg.norm(z)/np.linalg.norm(q),
                    top_share=np.linalg.svd(z,compute_uv=False)[0]**2/np.linalg.norm(z)**2))
    pd.DataFrame(rows).to_csv(HERE/'root.csv',index=False)

def compare():
    runs,fields,tri,matched,whole=gather()
    d=frame('full',10,whole)
    for count,x in [(4,tri[:4]),(8,matched),(25,tri)]:d[f'range_{count}_dB']=np.ptp(x,axis=0).ravel()
    levels={k:c.record(d,whole,k,a) for k,a in fields.items()}
    report(HERE,[d],list(fields))
    transitions(d,fields)
    root_stats(runs)
    pd.DataFrame([costs(q,k) for k,q in runs.items()]).to_csv(HERE/'cost.csv',index=False)
    c.chart(HERE,'independent','full',10,whole,{k:levels[k] for k in ('orig18','rev18')},3.,ref_name='Whole D')
    c.chart(HERE,'tab','full',10,whole,{k:levels[k] for k in ('po','option','orig18')},3.,ref_name='Whole D')
    for name,first,others in [('coarse','orig9',['rev9']),('fine','orig18',['rev18']),
        ('original','orig9',['orig18']),('reversed','rev9',['rev18']),
        ('cap','orig18',['orig18_low']),('cap_reversed','rev18',['rev18_low'])]:
        control=np.concatenate([levels[first][None],tri])
        c.chart(HERE,name,'full',10,control,{k:levels[k] for k in others},.5 if name.startswith('cap') else 3.,ref_name=first)

if __name__=='__main__':compare()
