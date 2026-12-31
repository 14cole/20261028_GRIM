"""Hold every coupled solution fixed and change only the 10 GHz reference."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from shared19 import *
CONTROLS=['coarse','old_fit','span','span_fit','ref','fit']

def archive(c):
    controls={}
    for x,y,path in [('coarse','old_fit',SRC/'PO_REVIEW_17/R3/mid.npz' if c=='A' else PREV/'R2/center.npz'),
        ('span','span_fit',SRC/'PO_REVIEW_15/R5/fine.npz' if c=='A' else PREV/'R2/S24.npz'),
        ('ref','fit',BASE/'R1'/(c+'.npz'))]:
        with np.load(path) as z:
            assert z['case']==c and z['MHz']==10000
            assert z['panels']==dict(coarse=87840,span=89952,ref=175680)[x]
            np.testing.assert_array_equal(z['variants'][[0,2]],[[0,0],[1,1]])
            np.testing.assert_array_equal(z['rule'],[2,4,6])
            if x=='coarse':loc=z['loc']
            np.testing.assert_allclose(loc,z['loc'],rtol=0,atol=1.e-12)
            controls[x]=z['amp'][0]
            controls[y]=z['amp'][2]
    folder=PREV/('R4' if c=='A' else 'R5')
    with np.load(folder/'center.npz') as a:
        assert a['case']==c and a['GHz']==10
        np.testing.assert_allclose(a['loc'],loc,rtol=0,atol=1.e-12)
        trials={k:{v:full(a[k+'_amp'][list(a['variants']).index(v)]) for v in FIT} for k in FEATURES}
    return trials,controls

def case_data(c):
    trials,refs=archive(c)
    original=pd.read_csv(PREV/'R7/paired.csv.gz')
    original=original[original.tag=='center']
    out=[]
    for k,values in trials.items():
        for v,x in values.items():
            t=compare(c,c,10.,k,v,x,values['plain'],values['W1'],refs)
            t['new_miss']=t.ref_miss&~t.coarse_miss
            t['cleared']=t.coarse_miss&~t.ref_miss
            t['fit_new']=t.fit_miss&~t.old_fit_miss
            t['fit_cleared']=t.old_fit_miss&~t.fit_miss
            t['ref_shift_dB']=t.ref_dBsm-t.coarse_dBsm
            t['residual_m']=np.abs(x-full(refs['ref']))
            t['along_ref']=np.real((x-full(refs['ref']))/full(refs['ref']))
            t['across_ref']=np.imag((x-full(refs['ref']))/full(refs['ref']))
            t['level_from_complex']=10*np.log10((1+t.along_ref)**2+t.across_ref**2)
            np.testing.assert_allclose(t.level_from_complex,t.delta_dB,atol=1.e-10)
            if v!='strong':
                earlier=original[(original.method==k)&(original.variant==v)]
                np.testing.assert_allclose(earlier[c+'_dBsm'],t.level_dBsm,rtol=0,atol=1.e-10)
            out.append(t)
    return pd.concat(out,ignore_index=True)

def paired(d):
    old=pd.read_csv(PREV/'R2/paired.csv.gz')
    data=[]
    for (k,v),g in d.groupby(['method','variant'],sort=False):
        a,b=[g[g.case==c].reset_index(drop=True) for c in 'AC']
        x=b[KEY+['GHz','method','variant','bin_dB','depth_dB','region']].copy()
        x['A_depth_dB']=a.depth_dB
        for v0 in [a,b]:np.testing.assert_array_equal(v0[KEY],old[KEY])
        x['A_dBsm']=a.level_dBsm;x['C_dBsm']=b.level_dBsm
        y=x.C_dBsm-x.A_dBsm;x['change_dB']=y
        x['plain_change_dB']=b.plain_dBsm-a.plain_dBsm
        x['W1_change_dB']=b.W1_dBsm-a.W1_dBsm
        for h in CONTROLS:
            r=b[h+'_dBsm']-a[h+'_dBsm']
            x[h+'_change_dB']=r
            x[h+'_error_dB']=y-r
            x[h+'_miss']=abs(y-r)>3
            x[h+'_wrong']=r*y<=0
            np.testing.assert_allclose(y-r,b[h+'_delta_dB']-a[h+'_delta_dB'],atol=1.e-12)
            x[h+'_A_dBsm']=a[h+'_dBsm'];x[h+'_C_dBsm']=b[h+'_dBsm']
        np.testing.assert_allclose(x.coarse_change_dB,old.F871_change_dB,atol=1.e-10)
        for p,ctrl in [('',x.ref_change_dB),('fit_',x.fit_change_dB)]:
            for j,baseline in [('',x.plain_change_dB),('vs_W1_',x.W1_change_dB)]:
                before=abs(baseline-ctrl)>3
                now=abs(y-ctrl)>3
                x[p+j+'gain']=before&~now;x[p+j+'loss']=~before&now
                x[p+j+'sign_gain']=(baseline*ctrl<=0)&(y*ctrl>0)
                x[p+j+'sign_loss']=(baseline*ctrl>0)&(y*ctrl<=0)
        x['eligible']=old.eligible
        x['old_stable']=old.four_stable
        x['mesh_close']=a.span_ok&b.span_ok
        x['refined_pair']=x.mesh_close&(abs(x.ref_change_dB)>.5)&(abs(x.coarse_change_dB)>.5)&(x.ref_change_dB*x.coarse_change_dB>0)
        x['close6']=a.close&b.close
        cross=np.stack([b[j+'_dBsm']-a[i+'_dBsm'] for i in CONTROLS for j in CONTROLS])
        x['min_dB']=cross.min(0);x['max_dB']=cross.max(0)
        x['reliable_sign']=(x.min_dB>0)|(x.max_dB<0)
        x['clear_sign']=(x.min_dB>.5)|(x.max_dB<-.5)
        x['sign_against_all']=(cross*y.to_numpy()<0).all(0)
        x['sign_pass_all']=(cross*y.to_numpy()>0).all(0)
        x['over3_of36']=(np.abs(cross-y.to_numpy())>3.).sum(0)
        x['all_pass']=x.over3_of36==0
        x['lost_sign']=~x.coarse_wrong&x.ref_wrong
        x['regained_sign']=x.coarse_wrong&~x.ref_wrong
        x['lost_pass']=~x.coarse_miss&x.ref_miss
        x['regained_pass']=x.coarse_miss&~x.ref_miss
        x['levels_pass']=~(a.ref_miss|b.ref_miss)
        x['bad_sign_with_passes']=x.levels_pass&x.ref_wrong
        x['bad_change_with_passes']=x.levels_pass&x.ref_miss
        # Changes in the complex field have units of meters. The dB
        # contrast is computed from the individual levels, never this norm.
        def complex_field(t,r):
            return t['real_'+r+'m'].values+1j*t['imag_'+r+'m'].values
        refdiff=complex_field(b,'ref_')-complex_field(a,'ref_')
        estdiff=complex_field(b,'')-complex_field(a,'')
        for tag,array in [('ref',refdiff),('trial',estdiff)]:
            x[tag+'_diff_real_m']=array.real;x[tag+'_diff_imag_m']=array.imag
        x['diff_error_mm']=1000*abs(estdiff-refdiff)
        data.append(x)
    return pd.concat(data,ignore_index=True)
def counts(q,by):
    out=[]
    for screen in ['all','eligible','old_stable','refined_pair','close6','clear_sign']:
        g=q if screen=='all' else q[q[screen]]
        counts={k:(k,'sum') for k in g.select_dtypes('bool').columns}
        counts.update(n=('pol','size'),peak_dB=('ref_error_dB',lambda y:y.abs().max()),
                      max_complex_mm=('diff_error_mm','max'))
        out.append(g.groupby(['method','variant']+by,sort=False).agg(**counts).reset_index().assign(selection=screen))
    return pd.concat(out,ignore_index=True)
def plots(q):
    for k in FEATURES:
        fig,ax=frame('C minus A at 10 GHz   ·   '+k+'   ·   change and error against refined ordinary reference')
        for i,el in enumerate([-60,0,60]):
            for j,pol in enumerate(['VV','HH']):
                a,b=axes(ax,i,j,el,pol,'C minus A (dB)','Error (dB)')
                y=q[(q.method==k)&(q.el_deg==el)&(q.pol==pol)]
                t=y[y.variant=='plain']
                a.fill_between(t.az_deg,t.min_dB,t.max_dB,color='#b3c7d5',alpha=.5,label='36 pairings')
                a.plot(t.az_deg,t.ref_change_dB,color='#172638',lw=1.9,label='Refined')
                a.plot(t.az_deg,t.coarse_change_dB,color='#777777',ls=':',lw=1.3,label='Original')
                b.axhspan(-3,3,color='#e3f3ed')
                for r,v in enumerate(FIT):
                    t=y[y.variant==v]
                    for h,d in [(a,t.change_dB),(b,t.ref_error_dB)]:
                        h.plot(t.az_deg,d,label=v,color=COLORS[r],lw=1.2,ls=['--','-','-.'][r])
        finish(fig,ax,HERE/('contrast_'+k+'.png'))
def pair_tables(q,disc):
    lines=['# C minus A at 10 GHz','',
        '[Definitions and controls](method.md) · [Every matched comparison](paired.csv.gz) · [Nominated directions](disputed.csv) · [Counts](pairs.csv) · [Cuts](pair_cuts.csv) · [Depth](pair_depth.csv)','',
        'Each wrong order or 3 dB miss uses the ordinary Q192 reference unless labeled otherwise. Gains and losses compare the new choice to plain. The final column requires a correct order and a change error within ±3 dB for every one of the 36 combinations. Fourfold copies count in the totals.','']
    for name,sel in [('Every sample','all'),('Original qualification','eligible'),
                     ('Original four-control selection','old_stable'),('Ordinary F871 and Q192 qualification','refined_pair'),
                     ('All six levels within 0.5 dB on each drawing','close6'),('All 36 changes beyond ±0.5 dB with the same sign','clear_sign')]:
        g=q if sel=='all' else q[q[sel]]
        lines+=['## '+name,'',
               '|Trial|Samples|Wrong order|Sign gains / losses|Miss|Gains / losses|Fitted wrong / miss|Wrong with both levels passing|Miss with both levels passing|Pass both on all 36|',
               '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for (k,v),x in g.groupby(['method','variant'],sort=False):
            lines.append(f'|{k} {v}|{len(x)}|{x.ref_wrong.sum()}|{x.sign_gain.sum()} / {x.sign_loss.sum()}|{x.ref_miss.sum()}|{x.gain.sum()} / {x.loss.sum()}|{x.fit_wrong.sum()} / {x.fit_miss.sum()}|{x.bad_sign_with_passes.sum()}|{x.bad_change_with_passes.sum()}|{(x.sign_pass_all&x.all_pass).sum()}|')
        lines+=['']
    lines+=['## Counts by depth on C','',
            'Cells give wrong orders / misses over 3 dB. Group by the depth of the C control on each elevation and polarization cut.','',
            '|Depth, dB|Samples|'+'|'.join(k+' '+v for k in FEATURES for v in FIT)+'|',
            '|---|'+'---:|'*7]
    for (p,h),g in q.groupby(['pol','bin_dB']):
        r=[f'{p} {h}–{h+10}',str(len(g)//6)]
        for k in FEATURES:
            for v in FIT:
                x=g[(g.method==k)&(g.variant==v)]
                r.append(f'{x.ref_wrong.sum()} / {x.ref_miss.sum()}')
        lines.append('|'+'|'.join(r)+'|')
    for (p,h),g in disc.groupby(['pol','az_deg']):
        a=g.iloc[0]
        lines+=['',f'## {h}° / +60° {p}','',
           f'Ordinary Q192 gives A {a.ref_A_dBsm:.3f} dBsm ({a.A_depth_dB:.3f} dB down) and C {a.ref_C_dBsm:.3f} dBsm ({a.depth_dB:.3f} down). The 36 reference changes run from {a.min_dB:+.3f} to {a.max_dB:+.3f} dB.','',
           '|Trial|A, dBsm|C, dBsm|Trial change|F871 change|Q192 change|Error|Q192 fit change|Error|Misses of 36|',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for u in g.itertuples():
            lines.append(f'|{u.method} {u.variant}|{u.A_dBsm:.3f}|{u.C_dBsm:.3f}|{u.change_dB:+.3f}|{u.coarse_change_dB:+.3f}|{u.ref_change_dB:+.3f}|{u.ref_error_dB:+.3f}|{u.fit_change_dB:+.3f}|{u.fit_error_dB:+.3f}|{u.over3_of36}|')
    (HERE/'pairs.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def run(make):
    d=pd.concat([case_data(c) for c in 'AC'],ignore_index=True)
    q=paired(d)
    tab=results(d)
    tab['paired.csv.gz']=q
    for title,keys in [('pairs',[]),('pair_cuts',['el_deg','pol']),('pair_depth',['bin_dB'])]:
        tab[title+'.csv']=counts(q,keys)
    disc=q[(q.az_deg<90)&(q.el_deg==60)&(((q.pol=='VV')&q.az_deg.isin([5,15,85]))|((q.pol=='HH')&(q.az_deg==15)))]
    assert len(d)==5184 and len(q)==2592 and len(disc)==24
    tab['disputed.csv']=disc
    for name,value in tab.items():store(HERE,name,value,make)
    if make:
        curves(HERE,d)
        numbers(HERE,d)
        pair_tables(q,disc)
        plots(q)
    print('Verified',len(d),'levels and',len(q),'paired changes against 36 reference choices.')
if __name__=='__main__':run(sys.argv[1:]==['generate'])
