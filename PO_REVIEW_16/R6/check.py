"""Use higher integration throughout the frozen current ladders, both paths."""
import sys
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'R1'))
from results import *
sys.path.insert(0,str(HERE))

def matching(z,w,d):
    rows=[]
    for k in z['labels']:
        q=observed(z[k+'_amp'],w[k+'_amp'])
        q['method']=k
        q['root_rel']=repeat(relative(z[k+'_root'],w[k+'_root']))
        v=d[d.method==k].reset_index(drop=True)
        q['F871_dBsm']=v.ref_dBsm
        q['depth_F871_dB']=v.depth_dB
        q['four_range_dB']=v.four_range_dB
        q['eight_range_dB']=v.eight_range_dB
        q['eight']=v.eight
        q['components']=v.components
        q['first_error_dB']=q.ref_dBsm-q.F871_dBsm
        q['second_error_dB']=q.level_dBsm-q.F871_dBsm
        q['gain']=(q.first_error_dB.abs()>3)&~v.over3
        q['loss']=(q.first_error_dB.abs()<=3)&v.over3
        q['better']=q.first_error_dB.abs()>v.abs_dB
        q['bad_root']=q.root_rel>.1
        rows.append(q)
    return pd.concat(rows,ignore_index=True)

def records(z,w,d,p,s,make):
    out=matching(z,w,d)
    save(P,'integration.csv.gz',out,make)
    for suffix,by in [('',[]),('_cuts',['el_deg','pol']),('_depth',['bin_dB'])]:
        res=out.groupby(['method']+by,sort=False).agg(n=('over3','size'),over_half=('over_half','sum'),
            over3=('over3','sum'),max_dB=('abs_dB','max'),med_dB=('abs_dB','median'),
            root_median=('root_rel','median'),root_max=('root_rel','max'),root_above10=('bad_root','sum'),
            gain=('gain','sum'),loss=('loss','sum'),closer=('better','sum')).reset_index()
        save(P,'integration'+suffix+'.csv',res,make)
    a=pd.read_csv(HERE/'changes.csv.gz')
    keys=KEY+['first','second']
    pd.testing.assert_frame_equal(a[keys],p[keys])
    x=p[keys+['GHz','region','bin_dB','depth_dB']].copy()
    for name in ['delta_dB','root_rel','over3','over_half','root_above10','level_better','root_better']:
        x[name+'_base']=a[name]
        x[name+'_higher']=p[name]
        if a[name].dtype==bool:x[name+'_flip']=a[name]!=p[name]
    x['motion_dB']=(x.delta_dB_base-x.delta_dB_higher).abs()
    x['reversal']=x.delta_dB_base*x.delta_dB_higher<0
    x['large_reversal']=x.reversal&x.over_half_base&x.over_half_higher
    save(P,'step_pairs.csv.gz',x,make)
    score={k:(k,'sum') for k in x.columns if k.endswith('_flip') or k in ['reversal','large_reversal']}
    score.update(n=('az_deg','size'),maximum=('motion_dB','max'),median=('motion_dB','median'))
    save(P,'step_pairs.csv',x.groupby(['first','second'],sort=False).agg(**score).reset_index(),make)
    b=pd.read_csv(HERE/'screen.csv.gz')
    y=s[KEY+['method','path','region','eight']].reset_index(drop=True)
    pd.testing.assert_frame_equal(y,b[y.columns])
    for col in ['settled','joint_ok','false_level','false_joint','all_improve','step_shrinks','root_step_shrinks']:
        y[col+'_both']=s[col]&b[col]
        y[col+'_flip']=s[col]!=b[col]
    save(P,'screen_pairs.csv.gz',y,make)
    save(P,'screen_pairs.csv',y.groupby(['method','path'],sort=False)[list(y.columns)[7:]].sum().reset_index(),make)
    return out

def higher(make):
    z=dict(np.load(P/'higher.npz'))
    w=dict(np.load(HERE/'currents.npz'))
    assert z['what']=='higher'
    for key in ['ed','N','mask','root','root_xyz','sides','points','ratio','labels']:
        np.testing.assert_array_equal(z[key],w[key])
    audit(z,'A',False)
    save(P,'replay.csv',replay(z,P.parent/'R2/A_S.npz'),make)
    d=levels(z,'A',False)
    p=transitions(z,'A',d)
    s=screening(z,'A',d)
    report(P,d,p,s,costs(z,'A'),make)
    x=records(z,w,d,p,s,make)
    if make:
        from draw import figures,level
        figures(P,d,'A',False)
        for k in MODES:
            for name,path in zip(['ends','center'],PATHS):
                labels=[k+t for t in path]
                # Show both levels for each resolution, with its own baseline.
                compare(P/(k+'_'+name+'.png'),x,labels)
    print('Verified',len(d),'levels and',len(p),'step comparisons across two integration rules.')

def compare(dest,d,labels,first='original',second='higher'):
    from draw import frame,axes,finish,colors
    title=f'A  ·  10 GHz  ·  {first} dashed, {second} solid  ·  difference is {second} minus {first}'
    fig,ax=frame(title)
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            top,bot=axes(ax,i,j,el,pol,'Level (dBsm)','Difference (dB)')
            part=d[(d.el_deg==el)&(d.pol==pol)]
            bot.axhspan(-.5,.5,color='#dfede9',alpha=.7)
            for k,col in zip(labels,colors):
                v=part[part.method==k]
                top.plot(v.az_deg,v.ref_dBsm,color=col,lw=1.05,ls='--')
                top.plot(v.az_deg,v.level_dBsm,color=col,lw=1.1,label=k)
                bot.plot(v.az_deg,v.delta_dB,color=col,lw=1.15)
    finish(fig,ax,dest)
def direct(make):
    z=dict(np.load(P/'direct.npz'))
    w=dict(np.load(P/'higher.npz'))
    original=dict(np.load(HERE/'currents.npz'))
    from interaction import steps
    steps(P,dict(base=original,higher=w,direct=z),make)
    from pattern import patterns
    patterns(P,dict(base=original,higher=w,direct=z),make)
    out=P/'direct'
    if make:out.mkdir(exist_ok=True)
    assert z['what']=='direct' and np.all(z['correction_cost']>0)
    for key in ['ed','N','mask','root','root_xyz','sides','points','ratio','labels']:
        np.testing.assert_array_equal(z[key],w[key])
    audit(z,'A',False)
    save(out,'replay.csv',replay(z,P.parent/'R2/touching.npz'),make)
    d=levels(z,'A',False)
    p=transitions(z,'A',d)
    s=screening(z,'A',d)
    report(out,d,p,s,costs(z,'A'),make)
    for k,a in [('base',original),('higher',w)]:
        x=matching(z,a,d)
        save(out,k+'.csv.gz',x,make)
        for suffix,by in [('',[]),('_depth',['bin_dB']),('_cuts',['el_deg','pol'])]:
            score=x.groupby(['method']+by,sort=False).agg(n=('over3','size'),over_half=('over_half','sum'),
                over3=('over3','sum'),max_dB=('abs_dB','max'),med_dB=('abs_dB','median'),
                root_median=('root_rel','median'),root_max=('root_rel','max'),root_above10=('bad_root','sum'),
                gain=('gain','sum'),loss=('loss','sum'),closer=('better','sum')).reset_index()
            save(out,k+suffix+'.csv',score,make)
        if make:
            for m in MODES:
                for name,path in zip(['ends','center'],PATHS):
                    compare(out/(k+'_'+m+'_'+name+'.png'),x,[m+t for t in path],k,'direct')
    if make:
        from draw import figures
        figures(out,d,'A',False)
    print('Verified 21 projections with direct self and shared-edge blocks.')
def main(make):
    higher(make)
    direct(make)
if __name__=='__main__':main(sys.argv[1:]==['generate'])
