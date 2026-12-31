"""Transfer of the single-look tests to the three one-variable drawings."""
from pathlib import Path
import sys
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'R4'))
from evaluate19 import *

def evaluate(d):
    frames=[]
    for tag,g in d.groupby('tag',sort=False):
        p=g[(g.method=='T12')&(g.variant=='plain')].reset_index(drop=True)
        x=p[KEY+['case','GHz','tag','bin_dB','region','depth_dB','ref_dBsm','fit_dBsm',
                 'coarse_dBsm','coarse_fit_dBsm','range_dB','span_ok','close']].copy()
        data={}
        for (k,v),q in g.groupby(['method','variant']):
            q=q.reset_index(drop=True)
            np.testing.assert_array_equal(q[KEY],p[KEY])
            for name in ['ref_dBsm','coarse_dBsm','fit_dBsm','coarse_fit_dBsm']:
                np.testing.assert_allclose(q[name],p[name],atol=1.e-9,rtol=0)
            data[k,v]=q
            for name in ['level_dBsm','delta_dB','fit_delta_dB','real_m','imag_m']:
                x[k+'_'+v+'_'+name]=q[name]
        for scope,pairs in [('plain',[(k,'plain') for k in SPACES]),('W1',[(k,'W1') for k in SPACES]),
                             ('strong',[(k,'strong') for k in SPACES]),
                             ('both',[(k,v) for k in SPACES for v in ['W1','strong']])]:
            levels=np.stack([data[t].level_dBsm for t in pairs])
            u=np.stack([data[t].real_m+1j*data[t].imag_m for t in pairs])
            spread=np.ptp(levels,axis=0)
            rel=np.max(np.abs(u[:,None]-u[None,:]),axis=(0,1))/np.abs(u).max(0)
            for check,ok in [('two_dB',spread<=2.),('half_dB',spread<=.5),
                             ('complex', (spread<=.5)&(rel<=1-10**(-.5/20)))]:
                s=x.copy()
                s['scope']=scope;s['screen']=check;s['spread_dB']=spread;s['complex_gap']=rel
                s['accepted']=ok
                s['any_fail']=np.any([data[t].ref_miss for t in pairs],axis=0)
                s['any_fit_fail']=np.any([data[t].fit_miss for t in pairs],axis=0)
                s['any_control']=np.any([~data[t].all_pass for t in pairs],axis=0)
                s['one_fails_all']=np.any([data[t].all_miss for t in pairs],axis=0)
                s['worst_dB']=abs(levels-p.ref_dBsm.to_numpy()).max(0)
                s['worst_fit_dB']=abs(levels-p.fit_dBsm.to_numpy()).max(0)
                s['flag_hit']=~ok&s.any_fail
                s['false_alarm']=~ok&~s.any_fail
                s['missed']=ok&s.any_fail
                s['missed_fitted']=ok&s.any_fit_fail
                s['missed_any']=ok&s.any_control
                s['missed_unanimous']=ok&s.one_fails_all
                s['quiet_pass']=ok&~s.any_fail
                assert np.all(s[['flag_hit','false_alarm','missed','quiet_pass']].sum(axis=1)==1)
                frames.append(s)
    return pd.concat(frames,ignore_index=True)

def summarize(d,keys):
    a=[]
    for v,x in [('all',d),('mesh',d[d.span_ok]),('four',d[d.close])]:
        counts={k:(k,'sum') for k in x.select_dtypes('bool').columns}
        counts.update(n=('pol','size'),peak_dB=('worst_dB','max'))
        a.append(x.groupby(['tag','scope','screen']+keys,sort=False).agg(**counts).reset_index().assign(selection=v))
    return pd.concat(a,ignore_index=True)

def figures(d):
    for (tag,scope),q in d[(d.screen=='half_dB')&d.scope.isin(['W1','strong'])].groupby(['tag','scope']):
        fig,ax=frame(f'{tag[0]}   ·   {tag[1]} GHz   ·   {scope}   ·   basis agreement and individual errors')
        for i,el in enumerate([-60,0,60]):
            for j,pol in enumerate(['VV','HH']):
                a,b=axes(ax,i,j,el,pol,'T12 to G12 (dB)','Signed error (dB)')
                t=q[(q.el_deg==el)&(q.pol==pol)]
                a.plot(t.az_deg,t.spread_dB,color='#006e67',label='Basis gap',lw=1.35)
                a.plot(t.az_deg,t.range_dB,color='#657686',ls='--',label='Control range',lw=1.3)
                a.axhline(.5,color='#b14b19',lw=.9,label='0.5 dB')
                b.axhspan(-3,3,color='#e3f3ed')
                for k,col in zip(SPACES,['#a64710','#424990']):
                    b.plot(t.az_deg,t[k+'_'+scope+'_delta_dB'],lw=1.3,color=col)
                    a.plot([],[],color=col,label=k+' error')
        finish(fig,ax,OUT/(tag+'_'+scope+'_agreement.png'))

def revisit(make):
    # Earlier hull, six controls. Keep its counts separate from the new hull.
    old=pd.read_csv(OUT.parent/'R3/levels.csv.gz')
    old=old.rename(columns={'old_fit_dBsm':'coarse_fit_dBsm'})
    q=evaluate(old)
    assert len(q)==10368
    for name,tab in [('earlier.csv.gz',q),('earlier_counts.csv',summarize(q,[]))]:
        store(OUT,name,tab,make)

def main(make):
    import profile19
    profile19.check()
    revisit(make)
    d=process(OUT,['S5','O5','K5'],make)
    p=pd.read_csv(OUT.parent/'R4/levels.csv.gz')
    q=evaluate(pd.concat([p,d],ignore_index=True))
    assert len(q)==6*4*3*432
    store(OUT,'screen.csv.gz',q,make)
    for title,by in [('agreement',[]),('agreement_cuts',['el_deg','pol']),('agreement_depth',['bin_dB'])]:
        store(OUT,title+'.csv',summarize(q,by),make)
    if make:figures(q)
    print('Checked',len(q),'agreement decisions independently of the reference masks.')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
