"""Test a frozen ranking rule on an independently measured pair of metal aircraft."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
R2=HERE.parents[1]/'PO_REVIEW_2'
cutoffs=pd.read_csv(R2/'R6/rule.csv')[['width','pol','sector','threshold']]
freq=[2.58,5.12,7.]
grid=['GHz','az_deg','el_deg','pol']
def load():
    closed=pd.read_csv(R2/'R5_aircraft/levels.csv')
    opened=pd.read_csv(HERE.parent/'R4/AA_levels.csv')
    def cut(d):
        q=d[d.GHz.isin(freq)].copy()
        assert len(q)==2166 and q.el_deg.eq(0).all() and not q.duplicated(grid).any()
        if 'reference' in q:assert q.reference.eq('m1').all()
        return q.set_index(grid)[['m1','m2','po_AA','archie']]
    d=cut(closed).join(cut(opened.rename(columns={'measurement':'m1'})),lsuffix='_closed',rsuffix='_open')
    assert d.isna().sum().sum()==1444 and d[d.index.get_level_values(0)!=2.58].notna().all().all()
    return d.reset_index()

def scores(frame):
    frames=[]
    for (f,p),g in frame.groupby(['GHz','pol']):
        g=g.sort_values('az_deg').reset_index(drop=True)
        assert np.array_equal(g.az_deg,np.arange(361)*.5)
        for width in [0,2,5,10,30]:
            block=g.iloc[width:361-width].copy().reset_index(drop=True)
            if width:
                w=np.ones(2*width+1)
                w[[0,-1]]=.5
                w/=w.sum()
                for k in g.columns:
                    if k not in grid:
                        block[k]=10*np.log10(np.convolve(10**(g[k].to_numpy()/10.),w,'valid'))
            for key in ['m1','m2','po_AA','archie']:
                block[key+'_change']=block[key+'_open']-block[key+'_closed']
            for side in ['open','closed']:
                z=block['m1_'+side]
                block[side+'_depth']=z.max()-z
                for solver in ['po_AA','archie']:
                    block[solver+'_'+side+'_error']=block[solver+'_'+side]-z
            for solver in ['po_AA','archie']:
                delta=block[solver+'_change']-block.m1_change
                block[solver+'_error']=delta
                block[solver+'_miss']=delta.abs()>3
                block[solver+'_right']=block[solver+'_change']*block.m1_change>0
            block['width']=width
            block['spread']=(block.m2_change-block.m1_change).abs()
            block['robust']=(block.m1_change*block.m2_change>0)&(block.m1_change.abs()>block.spread)
            block['sector']=np.select([block.az_deg<=45,block.az_deg>=135],['nose','tail'],default='side')
            block['depth_bin']=(block[['open_depth','closed_depth']].max(axis=1)//10).astype(int)*10
            frames.append(block)
    return pd.concat(frames,ignore_index=True).merge(cutoffs,on=['width','pol','sector'],how='left',validate='many_to_one')

def aggregate(d):
    d['selected']=abs(d.po_AA_change)>=d.threshold
    d['measured_bin']=pd.cut(abs(d.m1_change),[0,1,2,3,5,10,np.inf],right=False)
    d['predicted_bin']=pd.cut(abs(d.po_AA_change),[0,1,2,3,5,10,np.inf],right=False)
    d['tie']=d.m1_change==0
    d.to_csv(HERE/'comparisons.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    q=pd.concat([d.assign(sample='all'),d[d.robust].assign(sample='robust')])
    q['non_tie']=~q.tie
    q['count_cut']=q.selected&q.non_tie
    q['correct_cut']=q.selected&q.po_AA_right
    def summary(extra):
        cols=['sample','width','pol']+extra
        return q.groupby(cols,observed=True).agg(n=('tie','size'),scorable=('non_tie','sum'),
            po_right=('po_AA_right','sum'),ut_right=('archie_right','sum'),po_misses=('po_AA_miss','sum'),
            ut_misses=('archie_miss','sum'),threshold=('threshold','first'),retained=('count_cut','sum'),
            retained_right=('correct_cut','sum')).reset_index()
    for name,by in [('overall',[]),('sectors',['sector']),('depth',['depth_bin']),
                    ('predicted',['predicted_bin']),('measured',['measured_bin']),('by_frequency',['GHz'])]:
        t=summary(by)
        if name!='sectors':t=t.drop(columns='threshold')
        t.to_csv(HERE/f'{name}.csv',index=False)

def plots(d):
    for f in freq:
        fig,axes=plt.subplots(4,2,figsize=(13,10),sharex=True,layout='constrained')
        for i,p in enumerate(['VV','HH']):
            g=d[(d.GHz==f)&(d.pol==p)&(d.width==0)]
            x=g.az_deg
            axes[0,i].set_title(f'{f:g} GHz · {p} · elevation 0°')
            for j,name in enumerate(['closed','open']):
                for stem,col,label in [('m1','#192c48','Austin m1'),('po_AA','#bd5028','PO'),('archie','#297760','UT')]:
                    axes[j,i].plot(x,g[stem+'_'+name],lw=1.2,color=col,label=label)
                if not i:axes[j,i].set_ylabel(name.capitalize()+' (dBsm)')
            for k,c,label in [('m1','#192c48','m1'),('m2','#828db1','m2'),('po_AA','#bd5028','PO'),('archie','#297760','UT')]:
                if g[k+'_change'].notna().any():
                    axes[2,i].plot(x,g[k+'_change'],lw=1.15,color=c,label=label)
                if k in ['po_AA','archie']:axes[3,i].plot(x,g[k+'_error'],lw=1.1,color=c)
            axes[2,i].axhline(0,lw=.7,color='k')
            axes[3,i].axhspan(-3,3,color='#e2eeea')
            for a in axes[:,i]:
                a.grid(alpha=.2)
                a.set_xticks(np.arange(0,181,30))
            axes[3,i].set_xlabel('Azimuth (degrees)')
        axes[0,0].legend(ncol=3,fontsize=8)
        axes[2,0].legend(ncol=4,fontsize=8)
        axes[2,0].set_ylabel('Open − closed (dB)')
        axes[3,0].set_ylabel('Change error vs m1 (dB)')
        fig.savefig(HERE/f'pair_{f:g}.png',dpi=130)
        plt.close(fig)

def check30(d):
    # Exploratory disjoint interiors, with a separate trapezoidal integration check.
    fig,axes=plt.subplots(3,1,figsize=(11,9),sharex=True,layout='constrained')
    disjoint=[]
    for ax,f in zip(axes,freq):
        q=d[(d.GHz==f)&d.pol.eq('VV')]
        raw=q[q.width.eq(0)]
        a=q[q.width.eq(30)]
        for center in range(15,180,30):
            r=raw[raw.az_deg.between(center-15,center+15)]
            w=a[a.az_deg.eq(center)].iloc[0]
            for name in ['m1','po_AA','archie']:
                for state in ['open','closed']:
                    key=f'{name}_{state}'
                    level=10*np.log10(np.trapezoid(10**(r[key]/10.),x=r.az_deg)/30.)
                    np.testing.assert_allclose(level,w[key],rtol=0,atol=1.e-10)
            disjoint.append(w)
        sel=a[a.selected]
        ax.axhline(0,lw=.7,color='k')
        ax.fill_between(a.az_deg,-a.threshold,a.threshold,color='#dde7ec',label='Below threshold')
        for name,col,label in [('m1','#192c48','Austin m1'),('m2','#828db1','Austin m2'),
                               ('po_AA','#bd5028','PO'),('archie','#297760','UT')]:
            k=name+'_change'
            if a[k].notna().any():ax.plot(a.az_deg,a[k],color=col,label=label,lw=1.6)
        ax.scatter(sel.az_deg,sel.po_AA_change,facecolors='none',edgecolors='#aa3622',s=14,label='Selected PO')
        ax.set_ylabel('Open − closed (dB)')
        ax.set_title(f'{f:g} GHz · VV · 30° power average · {int(sel.po_AA_right.sum())} of {len(sel)} selected signs correct')
        ax.set_xticks(range(15,166,15))
        ax.grid(alpha=.2)
    axes[1].legend(fontsize=8,ncol=3,loc='upper left')
    axes[-1].set_xlabel('Window center (degrees azimuth)')
    pd.DataFrame(disjoint).to_csv(HERE/'fixed_30.csv',index=False)
    fig.savefig(HERE/'windows.png',dpi=135)
    plt.close(fig)

if __name__=='__main__':
    d=scores(load())
    aggregate(d)
    plots(d)
    check30(d)
