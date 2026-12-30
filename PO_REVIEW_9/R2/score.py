"""Range tests reusing the previous full-size complex fields and both tab calls."""
from records import *
sys.path.insert(0,str(ROOT/'PO_REVIEW_8'))
import study
from study import c
pairs=[
 ('s1_std','s2_std'),('s2_std','s3_std'),('s1_std','s3_std'),
 ('s1_reverse','s2_reverse'),('s2_reverse','s3_reverse'),('s1_reverse','s3_reverse'),
 ('s1_std','s1_reverse'),('s2_std','s2_reverse'),('s3_std','s3_reverse'),
 ('s1_std','s1_wall'),('s1_std','s1_fins'),('s1_wall','s1_reverse'),
 ('s1_std','old_shell'),('s1_std','finer_rule')]
nominal='s3_std'

def score():
    a={k:load(k) for k in paths}
    z={k:b['amp'][-1] for k,b in a.items()}
    for k in ['po','option']:z[k]=study.read(PREV/(k+'_3.npz'))[:,:,2]
    old_levels=[db(z[k]) for k in old]+[db(a['s1_std']['amp'][0])]
    block=[db(z[nominal])]+[db(z[k]) for k in new if k!=nominal]
    recent=block+[db(a[k]['amp'][0]) for k in new]
    r=np.stack(recent+old_levels)
    d=study.frame('full',10,r)
    for label,g in [('round8',old_levels),('refined',recent),('refined_40',block),
                     ('standard',[db(z[k]) for k in ['s1_std','s2_std','s3_std']]),
                     ('reversed',[db(z[k]) for k in ['s1_reverse','s2_reverse','s3_reverse']]),
                     ('local',[db(z['s2_std']),db(z['s3_std'])]),
                     ('reversed_local',[db(z['s2_reverse']),db(z['s3_reverse'])]),
                     ('fixed_fins',[db(z[k]) for k in ['s2_std','s3_std']]+[db(a[k]['amp'][0]) for k in ['s2_std','s3_std']])]:
        d[label+'_range_dB']=np.ptp(g,axis=0).ravel()
    levels={k:c.record(d,r,k,v) for k,v in z.items()}
    screens=[]
    for column in ['range_dB']+[k for k in d.columns if k.endswith('_range_dB')]:
        for region,mask in [('broadside',d.el_deg==0),('oblique',d.el_deg!=0)]:
            y=d.loc[mask,column]
            accepted=d[mask&(d[column]<=.5)]
            ref='s3_reverse' if column.startswith('reversed') else 's1_std' if column=='round8_range_dB' else 's3_std'
            v=accepted[ref+'_dBsm']
            screens.append(dict(screen=column,nominal=ref,region=region,n=len(y),at_most_half=(y<=.5).sum(),
                    over3=(y>3).sum(),minimum=y.min(),median=y.median(),maximum=y.max(),
                    po_miss=(abs(accepted.po_dBsm-v)>3).sum(),option_miss=(abs(accepted.option_dBsm-v)>3).sum()))
    pd.DataFrame(screens).to_csv(HERE/'screens.csv',index=False)
    scores=[]
    def both(first,second,low=False):
        std=levels[first]
        use=db(a[first]['amp'][0]) if low else levels[second]
        amp=a[first]['amp'][0] if low else z[second]
        second=first+'_cap32' if low else second
        err=(use-std).ravel()
        dep=(std.max(axis=0)-std).ravel()
        m=abs(amp-z[first]).ravel()
        q=d[['az_deg','el_deg','pol']].copy()
        q['first']=first
        q['second']=second
        q['first_dBsm']=std.ravel()
        q['second_dBsm']=use.ravel()
        q['signed_dB']=err
        q['distance_m']=m
        q['depth_dB']=dep
        q['depth_from_dB']=10*(dep//10)
        q['half']=abs(err)<=.5
        q['over3']=abs(err)>3
        q['abs_dB']=abs(err)
        q['region']=np.where(q.el_deg==0,'broadside','oblique')
        scores.append(q)
    for p in pairs:both(*p)
    for k in new:both(k,k,True)
    v=pd.concat(scores,ignore_index=True)
    v.to_csv(HERE/'movements.csv',index=False)
    for file,extra in [('changes',['region']),('polar',['region','pol']),('depth_changes',['depth_from_dB'])]:
        v.groupby(['first','second']+extra).agg(n=('half','size'),within_half=('half','sum'),
            over3=('over3','sum'),median_dB=('abs_dB','median'),max_dB=('abs_dB','max'),
            median_m=('distance_m','median')).reset_index().to_csv(HERE/(file+'.csv'),index=False)
    # Reversing at each resolution measures sensitivity, not error to an exact field.
    q=d[['az_deg','el_deg','pol']].copy()
    for s in [1,2,3]:
        q[f'gap{s}']=abs(levels[f's{s}_std']-levels[f's{s}_reverse']).ravel()
    q['region']=np.where(q.el_deg==0,'broadside','oblique')
    q['depth_dB']=d.depth_dB
    q['depth_from_dB']=d.depth_from_dB
    q['gained']=(q.gap1>3)&(q.gap3<=3)
    q['lost']=(q.gap1<=3)&(q.gap3>3)
    q['grew']=q.gap3>q.gap1+1e-6
    q.to_csv(HERE/'diagonals.csv',index=False)
    study.report(HERE,[d],list(z))
    modes(a).to_csv(HERE/'currents.csv',index=False)
    out=[]
    for k,f in a.items():
        out.append(study.costs(f,k,sampling_max=f['audit'][:,-1].max(),sym=f['sym'].max()))
    pd.DataFrame(out).to_csv(HERE/'cost.csv',index=False)
    for key,names in [('tab',['po','option']),('normal',['s1_std','s2_std','s3_reverse']),
                      ('selective',['s1_wall','s1_fins','s1_std']),('old',['s1_wall','s1_fins','s1_reverse'])]:
        c.chart(HERE,key,'full',10,r,{k:levels[k] for k in names},3,ref_name='Three rows')
    c.chart(HERE,'reversed','full',10,np.concatenate([levels['s3_reverse'][None],r]),
          {k:levels[k] for k in ['s1_reverse','s2_reverse','s3_std']},3,ref_name='Three reversed')
    for n in [1,2,3]:
        p='s'+str(n)+'_'
        c.chart(HERE,'paired'+str(n),'full',10,np.concatenate([levels[p+'std'][None],r]),
               {'All reversed':levels[p+'reverse']},3,ref_name=f'Original diagonals, {n} row'+('s' if n>1 else ''))

if __name__=='__main__':score()
