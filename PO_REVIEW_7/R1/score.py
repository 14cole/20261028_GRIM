"""Regenerate Round 7 visibility scores from saved complex arrays, without the application."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
PRIOR=HERE.parents[1]/'PO_REVIEW_6/R1'
az=np.arange(0.,360.,5.)

def db(x):
    assert np.isfinite(x).all() and (abs(x)>0).all()
    return 10*np.log10(4*np.pi*abs(x)**2)

def record(suite,case,tri,el,f,old,now,repeat=0):
    """Pair in each case is (reference, observation)."""
    a,b=old
    c,d=now
    assert a.shape==b.shape==c.shape==d.shape==(len(az),2)
    q=pd.DataFrame(dict(suite=suite,case=case,triangles=tri,GHz=f,el_deg=el,position=repeat,
                        az_deg=np.repeat(az,2),pol=np.tile(['VV','HH'],len(az))))
    for name,v,x in [('before',a,b),('after',c,d)]:
        q[name+'_ref_dBsm']=db(v).ravel()
        q[name+'_dBsm']=db(x).ravel()
        q[name+'_depth_dB']=(db(v).max(0)-db(v)).ravel()
        q[name+'_dB']=(db(x)-db(v)).ravel()
        q[name+'_m']=abs(x-v).ravel()
    q['ref_change_dB']=(db(c)-db(a)).ravel()
    return q

def save(folder,rows):
    d=pd.concat(rows,ignore_index=True)
    d.to_csv(HERE/(folder+'.csv'),index=False)
    return d

def summarize(d):
    rows=[]
    for method in ('before','after'):
        y=d[['suite','case','GHz','pol','position']].copy()
        y['method']=method
        y['depth_from_dB']=10*(d[method+'_depth_dB']//10)
        y['abs']=abs(d[method+'_dB'])
        y['complex_m']=d[method+'_m']
        y['miss']=y['abs']>3.
        y['shift']=y['abs']>1.e-6
        rows.append(y)
    q=pd.concat(rows,ignore_index=True)
    for name,keys in [('totals',[]),('summary',['case','GHz','pol']),('depth',['pol','depth_from_dB'])]:
        w=q.groupby(['suite','method']+keys).agg(n=('miss','size'),shift=('shift','sum'),
                        over3=('miss','sum'),max_abs_dB=('abs','max'),max_complex_m=('complex_m','max'))
        w.to_csv(HERE/(name+'.csv'))
        if not keys:print(w.to_string())
    d=d[~d.suite.isin(['versions','graze','isolate'])]
    d.assign(gained=(abs(d.before_dB)>3)&(abs(d.after_dB)<=3),
             lost=(abs(d.before_dB)<=3)&(abs(d.after_dB)>3),
             worse=abs(d.after_dB)>abs(d.before_dB)+1.e-6).groupby('suite')[
                 ['gained','lost','worse']].sum().to_csv(HERE/'gains.csv')

def plot(name,groups,ref,old,now):
    n=len(groups)
    fig,axes=plt.subplots(2*n,2,figsize=(12,3*n+1.25),sharex=True,layout='constrained',
                            gridspec_kw=dict(height_ratios=[1.3,1.]*n))
    for i,(title,d) in enumerate(groups):
        for j,pol in enumerate(('VV','HH')):
            hi,lo=axes[2*i:2*i+2,j]
            t=d[d.pol==pol]
            assert len(t)==72
            hi.set_title(f'{title}  /  {t.GHz.iat[0]:.9g} GHz  /  {t.el_deg.iat[0]:g}°  /  {pol}',fontsize=10)
            hi.plot(az,t.after_ref_dBsm,lw=2.9,c='#0b2945',label=ref)
            if name=='graze' or t.ref_change_dB.abs().max()>1.e-6:
                hi.plot(az,t.before_ref_dBsm,lw=1,c='#916da0',label='Exact lift' if name=='graze' else 'Earlier baseline')
            for label,s,c,ls in [(old,'before','#b64e23','--'),(now,'after','#047e69',':')]:
                hi.plot(az,t[s+'_dBsm'],c=c,lw=1.4,ls=ls,label=label)
                lo.plot(az,t[s+'_dB'],c=c,lw=1.45,ls=ls)
            if not j:hi.set_ylabel('Level (dBsm)');lo.set_ylabel('Change (dB)')
            if i==n-1:lo.set_xlabel('Azimuth (degrees)')
            peak=max(t.before_dB.abs().max(),t.after_dB.abs().max())
            if peak<1e-6:lo.set_ylim(-1.e-6,1.e-6)
            if peak>=3:lo.axhspan(-3,3,color='#e7f2ee')
            for ax in [hi,lo]:
                ax.set_xlim(0,360)
                ax.set_xticks(range(0,361,60))
                ax.grid(alpha=.2)
                ax.spines[['top','right']].set_visible(False)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(HERE/(name+'.png'),dpi=115)
    plt.close(fig)

def prior():
    rows=[]
    data=pd.read_csv(HERE/'stock_timing.csv')
    with np.load(PRIOR/'stock.npz') as a,np.load(HERE/'stock.npz') as b:
        for x in data.iloc[::2].itertuples():
            k=f'{x.suite}_{x.case}'
            rows.append(record(x.suite,x.case,x.triangles,x.el_deg,x.GHz,a[k],b[k]))
    with np.load(PRIOR/'separate.npz') as a,np.load(HERE/'single.npz') as b:
        for x in pd.read_csv(HERE/'single_timing.csv').itertuples():
            ref,old=a[x.case+'_5'][:2]
            rows.append(record('single',x.case,x.triangles,x.el_deg,5.,(ref,old),(ref,b[x.case])))
    d=save('levels',rows)
    for k,g in d.groupby('suite',sort=False):
        plot(k,list(g.groupby('case',sort=False)),'Separate lifts' if k=='single' else 'Frequency alone','596312f7','41aabfea')
    return d

def probes():
    rows=[]
    with np.load(HERE/'current_metal.npz') as a,np.load(HERE/'partition_metal.npz') as b:
        for case,tri,el in [('strict',12,0.),('slot',84,0.),('tilt',84,9.)]:
            for i,f in enumerate(a[case+'_f'][1:],1):
                pair=lambda z:(z[case+'_uniform'][:,i],z[case+'_mixed'][:,i])
                rows.append(record('metal',case,tri,el,f,pair(a),pair(b)))
    d=save('metal',rows)
    plot('metal',[(k,g[g.GHz==g.loc[g.before_dB.abs().idxmax(),'GHz']]) for k,g in d.groupby('case')],
         'Uniform coating','Mixed list','By metal state')
    rows=[]
    with np.load(HERE/'graze.npz') as s:
        for eps in (-10.,-.1,10.):
            case=f'{eps:g}'
            rounded,exact,batch=[s[case+'_'+tag] for tag in ('rounded','exact','pair')]
            rows.append(record('graze',case,84,18.,3.4,(exact,rounded),(rounded,batch)))
        z=np.einsum('i,iaj->aj',s['weights'],s['isolated'])
        rows.append(record('coalesce','synthetic',84,9.,5.,(z,s['joint']),(z,s['joint'])))
    g=save('precision',rows)
    plot('graze',[(f'{k} nm',group) for k,group in g[g.suite=='graze'].groupby('case',sort=False)],
         'Rounded alone','Rounded vs exact lift','Grouped vs alone')
    return pd.concat([d,g],ignore_index=True)

def held():
    rows=[]
    t=pd.read_csv(HERE/'new_challenge.csv')
    with np.load(HERE/'new_challenge.npz') as q,np.load(HERE/'mid_challenge.npz') as m,np.load(HERE/'old_challenge.npz') as old:
        for x in t[t.call=='ascending'].itertuples():
            case=x.case
            seq=q[case+'_seq']
            v=lambda name:q[case+'_'+name]
            def add(tag,i,before,after,pos=0):
                rows.append(record(tag,case,x.triangles,x.el_deg,q['frequency'][i],before,after,pos))
            for i,f in enumerate(q['frequency']):
                a=v('alone')[:,i]
                batch=v('group')[:,i]
                ref=v('reference')[:,i]
                one=old[case+'_group'][:,i]
                two=m[case+'_group'][:,i]
                add('lists',i,(a,batch),(a,v('rev')[:,i]))
                add('lifts',i,(ref,v('exact')[:,i]),(ref,batch))
                add('versions',i,(one,two),(two,batch))
            for pos,i in enumerate(seq):
                a=v('alone')[:,i]
                add('shuffled',i,(a,v('group')[:,i]),(a,v('scramble')[:,pos]),pos)
            for i in [0,2,6]:
                assert abs(q['frequency'][i+1]-q['frequency'][i]-2.e-9)<1e-14
                add('octaves',i,(m[case+'_group'][:,i],m[case+'_group'][:,i+1]),
                    (v('group')[:,i],v('group')[:,i+1]))
    d=save('challenge',rows)
    for suite,ref,before,after in [('lists','Frequency alone','Ascending','Descending'),
             ('octaves','Lower frequency','ca779e92','41aabfea'),('versions','ca779e92','ca779e92 vs 596312f7','41aabfea vs ca779e92')]:
        chosen=[]
        for k,g in d[d.suite==suite].groupby('case'):
            if suite=='lists':f=5.
            else:f=g.loc[g.after_dB.abs().idxmax(),'GHz']
            chosen.append((k,g[g.GHz==f]))
        plot(suite,chosen,ref,before,after)
    return d

def isolate():
    rows=[]
    t=pd.read_csv(HERE/'only_challenge.csv')
    with np.load(HERE/'old_challenge.npz') as old, np.load(HERE/'only_challenge.npz') as only, np.load(HERE/'mid_challenge.npz') as mid:
        for x in t.itertuples():
            key=x.case+'_group'
            a,b,c=old[key],only[key],mid[key]
            for i,f in enumerate(old['frequency']):
                rows.append(record('isolate',x.case,x.triangles,x.el_deg,f,(a[:,i],b[:,i]),(b[:,i],c[:,i])))
    q=save('isolate',rows)
    chosen=[]
    for k,g in q.groupby('case'):
        f=g.loc[g.before_dB.abs().idxmax(),'GHz']
        chosen.append((k,g[g.GHz==f]))
    plot('isolate',chosen,'Height trial','Trial vs 596312f7','ca779e92 vs trial')
    return q

def costs():
    rows=[]
    for label,path in [('596312f7',PRIOR/'stock_timing.csv'),('41aabfea',HERE/'stock_timing.csv')]:
        z=pd.read_csv(path)
        rows.append(z.assign(method=label,suite='prior 46'))
    for k in ('new','mid','old','only'):
        z=pd.read_csv(HERE/f'{k}_challenge.csv')
        rows.append(z[z.call=='ascending'].assign(method=k,suite='held 3'))
    for k in ('current','partition'):
        z=pd.read_csv(HERE/f'{k}_metal.csv')
        rows.append(z.assign(method=k,suite='metal 6'))
    pd.concat(rows,ignore_index=True).groupby(['suite','method']).agg(
        calls=('case','size'),cpu_s=('cpu_s','sum'),wall_s=('wall_s','sum'),peak_MiB=('peak_MiB','max')).to_csv(HERE/'timing.csv')

if __name__=='__main__':
    summarize(pd.concat([prior(),probes(),held(),isolate()],ignore_index=True))
    costs()
