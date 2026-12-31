"""Transfer the current spaces and predict changes on the new half taper."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'R1'))
from results import *
sys.path.insert(0,str(HERE))
SEL=['eligible','cross','four_eligible','four_stable','four_cross']
TEST=['T12','L12','G12']

def reference():
    d=pd.read_csv(P.parent/'R4/change.csv')
    p=pd.read_csv(P.parent/'R3/paired.csv.gz')
    for a,b in zip(KEY+SEL,KEY+['half_eligible','half_robust']+SEL[2:]):
        np.testing.assert_array_equal(d[a],p[b])
    for a,b in zip(['F871','S24','fit16','fit24'],['half_F871','half_S24','fit_F871','fit_S24']):
        for k in ['A_dBsm','B_dBsm','change_dB']:
            np.testing.assert_allclose(d[a+'_'+k],p[b+'_'+k],atol=1.e-9,rtol=0)
    return d

def pairs(d,s,tab):
    keep=KEY+['GHz','region','depth_dB','A_depth_dB','depth_bin']+SEL
    for k in ['F871','S24','fit16','fit24','po','option']:
        keep.extend([k+'_'+m for m in ['A_dBsm','B_dBsm','change_dB']])
    keep+=['four_low_dB','four_high_dB']
    groups={}
    for method,v in d.groupby('method',sort=False):
        z=tab[keep].copy()
        z['method']=method
        for c in 'AB':
            q=v[v.case==c].reset_index(drop=True)
            pd.testing.assert_frame_equal(q[KEY],z[KEY])
            for left,right in zip(REF,['F871','S24','fit16','fit24']):
                np.testing.assert_allclose(q[left+'_dBsm'],z[right+'_'+c+'_dBsm'],atol=1.e-8,rtol=0)
            z[c+'_dBsm']=q.level_dBsm
            z[c+'_error_dB']=q.delta_dB
            z[c+'_root']=q.F871_r18
            z[c+'_four_range']=q.four_range_dB
        z['change_dB']=z.B_dBsm-z.A_dBsm
        z['delta_dB']=z.change_dB-z.F871_change_dB
        z['right']=z.change_dB*z.F871_change_dB>0
        z['over3']=z.delta_dB.abs()>3
        z['levels_pass']=(z.A_error_dB.abs()<=3)&(z.B_error_dB.abs()<=3)
        z['pass_wrong']=z.levels_pass&~z.right
        z['clear']=z.change_dB.abs()>.5
        z['clear_wrong']=z.clear&~z.right
        z['right_clear']=z.clear&z.right
        z['both_good']=z.right&~z.over3
        for k in ['S24','fit16','fit24']:
            switch=(z.change_dB*z[k+'_change_dB']>0)!=z.right
            assert not switch[z.four_eligible].any()
        groups[method]=z
    for lab,z in groups.items():
        for comp in ['po','option','T12']:
            x=tab[comp+'_change_dB'] if comp!='T12' else groups[comp].change_dB
            right=x*z.F871_change_dB>0
            z[comp+'_wins']=~right&z.right
            z[comp+'_losses']=right&~z.right
            miss=(x-z.F871_change_dB).abs()>3
            z[comp+'_gain']=miss&~z.over3
            z[comp+'_loss']=~miss&z.over3
    # Candidate-only filters. Control eligibility determines scoring only.
    checks=[]
    for u in TEST:
        z=groups[u]
        ss=s[s.method==u]
        for path,rungs in zip(['ends','center','both'],[['8','10','12'],['8c','10c','12'],['8','8c','10','10c','12']]):
            trial=[groups[u[0]+g] for g in rungs]
            x=np.stack([t.change_dB for t in trial])
            t=z.copy()
            t['path']=path
            t['common_sign']=(x.min(0)>.5)|(x.max(0)<-.5)
            t['change_range_dB']=np.ptp(x,axis=0)
            t['change_close']=t.common_sign&(t.change_range_dB<=.5)
            t['both_close']=t.common_sign
            t['root_close']=True
            for c in 'AB':
                t[c+'_range_dB']=np.ptp(np.stack([q[c+'_dBsm'] for q in trial]),axis=0)
                t['both_close']&=t[c+'_range_dB']<=.5
                for way in (['ends','center'] if path=='both' else [path]):
                    a=ss[(ss.path==way)&(ss.case==c)].reset_index(drop=True)
                    pd.testing.assert_frame_equal(a[KEY],t[KEY])
                    t['root_close']&=a.last_root<=.1
                    if path!='both':np.testing.assert_allclose(t[c+'_range_dB'],a.last_range,atol=1.e-9)
            t['joint_close']=t.both_close&t.root_close
            checks.append(t)
    return pd.concat(groups.values(),ignore_index=True),pd.concat(checks,ignore_index=True)

def summary(x,keys):
    gr=x.groupby(keys,sort=False)
    cols=['right','over3','clear','clear_wrong','right_clear','levels_pass','pass_wrong','both_good']
    cols+=[m+'_'+k for m in ['po','option','T12'] for k in ['wins','losses','gain','loss']]
    q=gr[cols].sum()
    q.insert(0,'n',gr.size())
    q['max_dB']=gr.delta_dB.agg(lambda z:z.abs().max())
    return q.reset_index()

def scores(t,columns):
    out=[]
    for k in ['all']+SEL:
        v=summary(t if k=='all' else t[t[k]],['method']+columns)
        v['selection']=k
        out.append(v)
    return pd.concat(out,ignore_index=True)

def filters(q):
    rows=[]
    for flag in ['eligible','four_eligible','four_cross']:
        for a,g in q[q[flag]].groupby(['method','path','region'],sort=False):
            for key in ['common_sign','change_close','both_close','joint_close']:
                v=g[g[key]]
                rows.append(dict(method=a[0],path=a[1],region=a[2],selection=flag,rule=key,n=len(g),
                    keep=len(v),right=v.right.sum(),wrong=(~v.right).sum(),over3=v.over3.sum(),
                    wrong_removed=(~g.right).sum()-(~v.right).sum(),right_removed=g.right.sum()-v.right.sum()))
    return pd.DataFrame(rows)

def gains(d,tab):
    rows=[]
    for c in 'AB':
        w=d[d.case==c]
        for m,x in w.groupby('method',sort=False):
            for other in ['po','option']+TEST:
                y=tab[other+'_'+c+'_dBsm'] if other in ['po','option'] else w[w.method==other].level_dBsm
                r=x.ref_dBsm.to_numpy()
                miss=abs(y.to_numpy()-r)>3
                over=x.over3.to_numpy()
                rows.append(dict(case=c,method=m,baseline=other,n=len(x),initial=miss.sum(),
                    final=over.sum(),gain=(miss&~over).sum(),loss=(over&~miss).sum(),
                    movement_over3=(abs(y.to_numpy()-x.level_dBsm.to_numpy())>3).sum()))
    return pd.DataFrame(rows)

def main(make):
    levels_all=[];steps=[];screens=[];times=[]
    for case in 'AB':
        z=dict(np.load(P/(case+'.npz')))
        assert z['what']==case
        audit(z,case,True)
        d=levels(z,case,True)
        levels_all.append(d)
        steps.append(transitions(z,case,d))
        screens.append(screening(z,case,d))
        times.append(costs(z,case))
    d,p,s,t=[pd.concat(v,ignore_index=True) for v in (levels_all,steps,screens,times)]
    tab=reference()
    a,b=pairs(d,s,tab)
    from sensitivity import sensitivity
    save(P,'reference_sensitivity.csv',sensitivity(a),make)
    report(P,d,p,s,t,make)
    save(P,'gains.csv',gains(d,tab),make)
    save(P,'paired.csv.gz',a,make)
    save(P,'filters.csv.gz',b,make)
    save(P,'filters.csv',filters(b),make)
    for suffix,keys in [('', ['region']),('_cuts',['el_deg','pol']),('_depth',['region','depth_bin'])]:
        save(P,'rank'+suffix+'.csv',scores(a,keys),make)
    if make:
        from draw import figures,level
        for c in 'AB':
            u=d[d.case==c]
            figures(P,u,c,True)
            level(P/(c+'_final.png'),c+'  ·  half taper  ·  10 GHz  ·  12 intervals',u,TEST)
        u=a.assign(ref_dBsm=a.F871_change_dB,level_dBsm=a.change_dB,S24_dBsm=a.S24_change_dB)
        from chart import paired
        paired(P/'paired.png',u,TEST)
        for k in MODES:paired(P/('paired_'+k+'.png'),u,[k+g for g in PATHS[0]])
    print('Verified both drawings,',len(d),'levels,',len(a),'design changes and',len(b),'screen decisions.')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
