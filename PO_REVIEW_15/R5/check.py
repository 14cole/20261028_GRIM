"""Repeat the interior experiment on two drawings and two span counts."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'R2'))
from fields import *

names=tags+['near','far']
def holdout(z,run,tests,check):
    # Order the radial groups explicitly so each fin prescription is
    # evaluated on the sites it did not use. Check the fit objective.
    assert z['extra_diag'][:,1].max()<1.e-7
    np.testing.assert_allclose(z['fin']**2,(z['near']**2+z['far']**2)/2,rtol=2.e-12)
    v={k:np.concatenate([z[k],z['extra_'+k]]) for k in
       ['amp','held','inner','near','far','surface','roots']}
    assert v['amp'].shape==(7,72,3,2)
    np.testing.assert_array_equal(v['amp'],np.tile(v['amp'][:,:18],(1,4,1,1)))
    norm=lambda x:np.linalg.norm(x,axis=(0,1))
    for k in v:assert np.isfinite(v[k]).all()
    for i,t in enumerate(names):
        d=rows();d['run']=run;d['method']=t;d['MHz']=10000.
        for key in ['inner','surface','held','near','far']:d[key]=tile(v[key][i]).ravel()
        held_group={'near':'far','far':'near'}.get(t,'fin')
        d['fin_sites']=held_group if i>=5 else 'both'
        d['fin']=d[held_group] if i>=5 else tile(z['fin'][i]).ravel()
        d['held_worse']=d.held>tile(z['held'][0]).ravel()
        d['fin_worse']=d.fin>tile(z[held_group][0]).ravel()
        d['root_norm']=tile(norm(v['roots'][i])).ravel()
        d['root_change_rel']=tile(norm(v['roots'][i]-v['roots'][0])/norm(v['roots'][0])).ravel()
        d['near_worse']=d.near>tile(z['near'][0]).ravel()
        d['far_worse']=d.far>tile(z['far'][0]).ravel()
        if i>=5:
            def cost(j):
                return (int(z['unknowns'])*v['surface'][j]**2+
                    576*v['inner'][j]**2+36*v[t][j]**2)
            assert np.all(cost(i)<=cost(2)+1.e-7)
        if i==0:assert not d.fin_worse.any() and not d.held_worse.any()
        tests.append(d)
        check.append(dict(run=run,method=t,near_rms=d.near.mean(),far_rms=d.far.mean(),
                   near_worse=d.near_worse.sum(),far_worse=d.far_worse.sum(),
                   near_max=d.near.max(),far_max=d.far.max()))
    for key in ['loc','root_ids']:v[key]=z[key]
    return v
def design(data,make):
    previous=pd.read_csv(R13/'R8/change.csv')
    out=[]
    for i,t in enumerate(names):
        d=rows()
        d['region']=np.where(d.el_deg==0,'broadside','oblique')
        d['method']=t
        d['stable']=True
        for case in 'AB':
            for grid in ['F871','S24']:
                v=db(data[case,grid]['amp'][i])
                d[grid+'_'+case+'_dBsm']=v.ravel()
                if grid=='F871':d[case+'_depth_dB']=(v.max(0)-v).ravel()
            d[case+'_step_dB']=d['S24_'+case+'_dBsm']-d['F871_'+case+'_dBsm']
            d['stable']&=abs(d[case+'_step_dB'])<=.5
        for g in ['F871','S24']:
            d[g+'_change_dB']=d[g+'_B_dBsm']-d[g+'_A_dBsm']
            d[g+'_delta_dB']=d[g+'_change_dB']-previous[g+'_change_dB']
            d[g+'_flip']=d[g+'_change_dB']*previous[g+'_change_dB']<0.
            if i==0:
                np.testing.assert_allclose(d[g+'_delta_dB'],0.,atol=2.e-7)
                d[g+'_delta_dB']=0.
        a=d.F871_change_dB;b=d.S24_change_dB
        d['eligible']=d.stable&(a*b>0)&(abs(a)>.5)&(abs(b)>.5)
        d['prior']=previous.eligible
        if i==0:np.testing.assert_array_equal(d.eligible,previous.eligible)
        d['both']=d.eligible&d.prior
        d['both_flipped']=d.F871_flip&d.S24_flip
        d['span_delta_dB']=b-a
        d['range_dB']=abs(d.span_delta_dB)
        d['bucket']=10*(previous.depth_dB//10).astype(int)
        out.append(d)
    z=pd.concat(out,ignore_index=True)
    save(P,'changes.csv.gz',z,make)
    def sub(q,keys):
        return q.groupby(keys,sort=False).agg(n=('eligible','size'),prior=('prior','sum'),
            eligible=('eligible','sum'),both=('both','sum'),reversed=('F871_flip','sum'),
            S24_reversed=('S24_flip','sum'),both_reversed=('both_flipped','sum'),over3=('F871_delta_dB',lambda x:sum(abs(x)>3.)),
            span_over3=('range_dB',lambda x:sum(x>3.)),max_dB=('F871_delta_dB',lambda x:abs(x).max()),
            median_dB=('F871_delta_dB',lambda x:abs(x).median())).reset_index()
    for key,f in [('design',['region']),('change_depth',['bucket'])]:
        tabs=[]
        for sel,q in [('all',z),('prior',z[z.prior]),('both',z[z.both])]:
            a=sub(q,['method']+f)
            a['selection']=sel
            tabs.append(a)
        save(P,key+'.csv',pd.concat(tabs,ignore_index=True),make)
    return z
def plot_change(z):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(6,2,figsize=(13,14),sharex=True)
    for el,ax in zip([-60,0,60],np.split(axes,3)):
        for j,p in enumerate(['VV','HH']):
            top,bot=ax[:,j]
            for t,label,col in [('plain','Plain','#182f45'),('w1','Body','#aa3809'),
                                ('near','Body and inner span','#167a61'),('far','Body and outer span','#6b4397')]:
                q=z[(z.el_deg==el)&(z.pol==p)&(z.method==t)]
                top.plot(q.az_deg,q.F871_change_dB,color=col,lw=1.35,label=label)
                if t!='plain':bot.plot(q.az_deg,q.F871_delta_dB,color=col,lw=1.15)
            top.set_title(f'{el:+d}°  {p}',loc='left')
            for u,unit in [(top,'B − A (dB)'),(bot,'Shift from plain (dB)')]:
                u.set_ylabel(unit);u.axhline(0,lw=.6,color='#344865')
                u.spines[['top','right']].set_visible(False)
                u.set_xticks(range(0,361,45));u.set_xlim(0,360);u.grid(alpha=.16)
            if el==60:bot.set_xlabel('Azimuth (degrees)')
    fig.suptitle('Change of fin design at 10 GHz  ·  16 span cells',y=.99)
    fig.legend(*axes[0,0].get_legend_handles_labels(),ncol=4,loc='upper center',bbox_to_anchor=(.5,.973),frameon=False)
    fig.tight_layout(rect=(0,0,1,.953))
    fig.savefig(P/'change.png',dpi=135)
    plt.close(fig)
def main(make):
    tests=[];costs=[];records=[];data={};check=[]
    for name,old,grid in [('standard',R12/'R2/n56.npz','F871'),('swept',R13/'R5/F871.npz','F871'),
                           ('fine',R12/'R7/span24.npz','S24'),('fineB',R13/'R5/S24.npz','S24')]:
        z=audit(P,name,[],costs,np.load(old))
        data[sets[name][0],grid]=holdout(z,name,tests,check)
    save(P,'fins.csv',pd.DataFrame(check),make)
    for case in 'AB':
        f=data[case,'F871']['amp'];s=data[case,'S24']['amp']
        x,y,spread=control(case)
        for i,t in enumerate(names):
            pair(records,case+'_F871',t,f[0],f[i],spread,np.zeros(shape))
            pair(records,case+'_S24',t,s[0],s[i],spread,np.zeros(shape))
            pair(records,case+'_span',t,f[i],s[i],spread,db(s[0])-db(f[0]))
            pair(records,case+'_fixed',t,y,f[i],spread,db(x)-db(y))
            if case=='A' and i<5:
                q=np.load(HERE/'center.npz')['amp']
                pair(records,'A_order',t,f[i],q[i],spread,db(q[0])-db(f[0]))
    d=tables(P,records,tests,costs,make)
    change=design(data,make)
    import junction
    junction.compare(P,names,data,make)
    junction.sensitivity(P,change,make)
    if make:
        for case in 'AB':
            for g in ['F871','S24']:
                test=case+'_'+g
                plot(P,test,test,d,[('Body','w1'),('Add inner span','near'),('Add outer span','far')],
                     case+' at 10 GHz  ·  changes from the plain '+g+' solution')
            plot(P,case+'_span',case+'_span',d,[('Plain','plain'),('Body','w1')],
                 case+' at 10 GHz  ·  dashed lines at 24 span cells',paired=('16 cells','24 cells'))
        plot(P,'order','A_order',d,[('Plain','plain'),('Body','w1')],
             'A at 10 GHz  ·  dashed lines with higher far integration order',paired=('Q246','Q346'))
        plot_change(change)
    print('Checked both drawings on both span grids',len(d),'level and',len(change),'design comparisons')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
