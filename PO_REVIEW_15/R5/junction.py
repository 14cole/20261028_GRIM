"""Do improved residuals transfer to a different span grid?"""
from fields import *

def compare(folder,names,data,make):
    out=[]
    hold=[]
    norm=lambda x:tile(np.linalg.norm(x,axis=(0,1))).ravel()
    for case in 'AB':
        a,b=[data[case,k] for k in ['F871','S24']]
        # Mesh-local IDs shift as the span count grows. Match each signed
        # flux by its two endpoints on the common wall in stored order.
        def trace(name,ids):
            m=vehicle(name);p=m[2][-66:];j=m[3][-66:]
            row,col=np.nonzero(j)
            assert np.all(j[row,col]<0)
            order=np.argsort(abs(j[row,col]))
            np.testing.assert_array_equal(abs(j[row,col])[order]-1,ids)
            edge=np.array([[0,3],[1,2],[0,1],[3,2]])[col]
            return p[row[:,None],edge][order]
        np.testing.assert_array_equal(trace('standard' if case=='A' else 'swept',a['root_ids']),
                                      trace('fine' if case=='A' else 'fineB',b['root_ids']))
        np.testing.assert_allclose(a['loc'],b['loc'],atol=2.e-15,rtol=0.)
        for i,t in enumerate(names):
            x,y=a['roots'][i],b['roots'][i]
            d=rows()
            d['case']=case;d['method']=t
            d['region']=np.where(d.el_deg==0,'broadside','oblique')
            d['root16']=norm(x)
            d['root24']=norm(y)
            d['relative']=norm(y-x)/d.root16
            d['plain_relative']=norm(b['roots'][0]-a['roots'][0])/norm(a['roots'][0])
            d['worse']=d.relative>d.plain_relative
            d['over10']=d.relative>.1
            d['over20']=d.relative>.2
            d['level16_dBsm']=db(a['amp'][i]).ravel()
            d['level24_dBsm']=db(b['amp'][i]).ravel()
            d['signed_dB']=d.level24_dBsm-d.level16_dBsm
            d['within_half']=abs(d.signed_dB)<=.5
            d['within_half_over10']=d.within_half&d.over10
            out.append(d)
            if t not in ['near','far']:continue
            other='far' if t=='near' else 'near'
            for grid,g in zip(['F871','S24'],[a,b]):
                # Compare adding fin sites with fitting the body alone.
                u=tile(g[other][2]).ravel();v=tile(g[other][i]).ravel()
                r=table(g['amp'][2],g['amp'][i],control(case)[2])
                r['case']=case;r['grid']=grid;r['added']=t;r['unused']=other
                r['held_body_only']=u;r['held_plus_fin']=v;r['worse']=v>u
                r['wall_worse']=tile(g['held'][i]).ravel()>tile(g['held'][2]).ravel()
                hold.append(r)
    d=pd.concat(out,ignore_index=True)
    save(folder,'junction.csv.gz',d,make)
    for k,extra in [('junction',[]),('junction_region',['region'])]:
        s=d.groupby(['case','method']+extra,sort=False).agg(n=('relative','size'),median=('relative','median'),
             worst=('relative','max'),worse=('worse','sum'),above10=('over10','sum'),above20=('over20','sum'),
             within_half=('within_half','sum'),within_half_above10=('within_half_over10','sum')).reset_index()
        save(folder,k+'.csv',s,make)
    h=pd.concat(hold,ignore_index=True)
    save(folder,'opposite.csv.gz',h,make)
    for k,extra in [('opposite',[]),('opposite_depth',['bin_dB'])]:
        s=h.groupby(['case','grid','added','unused']+extra,sort=False).agg(n=('worse','size'),
            before=('held_body_only','mean'),after=('held_plus_fin','mean'),worse=('worse','sum'),
            wall_worse=('wall_worse','sum'),over3=('over3','sum'),over_half=('over_half','sum'),
            max_dB=('abs_dB','max')).reset_index()
        save(folder,k+'.csv',s,make)

def sensitivity(folder,pairs,make):
    """Re-score archived predictions under the four choices of reference.
    This is a sensitivity check. No prediction is changed or fitted."""
    old=pd.read_csv(R13/'R8/change.csv')
    p=pairs[pairs.method=='plain'].reset_index(drop=True)
    w=pairs[pairs.method=='w1'].reset_index(drop=True)
    cols=['az_deg','el_deg','pol','region']
    pd.testing.assert_frame_equal(old[cols],w[cols])
    out=[]
    for method in ['po','option','T','F']:
        for field in ['A','B','change']:
            suffix=field+('_dB' if field=='change' else '_dBsm')
            d=old[cols].copy()
            d['prediction']=method
            d['field']=field
            d['prior_pair']=old.eligible
            d['tested_pair']=w.eligible
            d['common_pair']=old.eligible&w.eligible
            d['value']=old[method+'_'+suffix]
            for label,u in [('plain',p),('fitted',w)]:
                for mesh in ['F871','S24']:
                    key=label+'_'+mesh
                    d[key]=u[mesh+'_'+suffix]
                    d[key+'_error']=d.value-d[key]
                    d[key+'_over3']=abs(d[key+'_error'])>3
            d['depth_dB']=p[('A' if field=='A' else 'B')+'_depth_dB']
            d['bin_dB']=10*(d.depth_dB//10).astype(int)
            bad=d[['plain_F871_over3','plain_S24_over3','fitted_F871_over3','fitted_S24_over3']]
            d['all_miss']=bad.all(axis=1)
            d['all_pass']=~bad.any(axis=1)
            d['sensitive']=~(d.all_pass|d.all_miss)
            d['gained']=d.plain_F871_over3&~d.fitted_F871_over3
            d['lost']=~d.plain_F871_over3&d.fitted_F871_over3
            if field=='change':
                for label in ['plain','fitted']:d[label+'_right']=(d.value*d[label+'_F871']>0).astype(int)
                np.testing.assert_array_equal(d.plain_right,old[method+'_right'])
            else:
                d['plain_right']=d['fitted_right']=np.nan
            out.append(d)
    a=pd.concat(out,ignore_index=True)
    save(folder,'classification.csv.gz',a,make)
    def summarize(d,by):
        groups=d.groupby(['prediction','field']+by,sort=False)
        q=groups.agg(n=('value','size'),old_miss=('plain_F871_over3','sum'),
            new_miss=('fitted_F871_over3','sum'),gained=('gained','sum'),lost=('lost','sum'),
            all_pass=('all_pass','sum'),all_miss=('all_miss','sum'),sensitive=('sensitive','sum'),
            old_right=('plain_right',lambda s:s.sum(min_count=1)),new_right=('fitted_right',lambda s:s.sum(min_count=1)))
        assert (q.n==q.all_pass+q.all_miss+q.sensitive).all()
        return q.reset_index()
    for label,by in [('scores',['region']),('score_depth',['bin_dB'])]:
        frames=[]
        for name,d in [('all',a),('prior_pair',a[a.prior_pair]),('common_pair',a[a.common_pair])]:
            q=summarize(d,by);q['selection']=name
            frames.append(q)
        save(folder,label+'.csv',pd.concat(frames,ignore_index=True),make)
