"""Score each geometry against its finely meshed connected PEC surface."""
from common import *
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

def collect(case,f):
    def data(filename):
        z=np.load(HERE/f'{filename}_{case}_{f}.npz')
        assert np.array_equal(z['looks'],LOOKS)
        return z
    b=data('bor')
    t=data('tri')
    fine=data('refine')
    s=np.load(HERE/f'seam_{case}_{f}.npz')
    ref=fine['c']
    y={'cfie14':b['c_14_60_1'],'cfie28':b['c_28_60_1'],'efie28':b['e_28_60_1'],
       'cfie56':b['c_56_60_1'],'efie56':b['e_56_60_1'],'efie112':fine['e']}
    for ppw in [28,56]:
        name='' if ppw==56 else '_coarse'
        base=b[f'c_{ppw}_60_0']
        y['bare'+name]=base
        for length in (20,36):
            q=f'c_{ppw}_{length}'
            y[f'piece{length}'+name]=base+b[q+'_1']-b[q+'_0']
    for key,a in zip(s['labels'],s['partial_sums'][-1]):
        y[str(key)]=a[IDX]
    for n in (24,48,64):
        y[f'rwgE{n}'],y[f'rwgC{n}']=t[f'n{n}']
    if case=='offset' and f==5:
        y['rwgE96'],y['rwgC96']=np.load(HERE/'null.npz')['n96']
    assert max(abs(y['whole']-y['coupled']).flat)<1.e-11
    assert max(abs(y['whole']-y['cfie56']).flat)<1.e-10
    ref_db=db(ref)
    shared=[ref_db]+[db(y[k]) for k in ('cfie56','efie56','efie112')]
    sweep=shared+[db(y[f'rwg{eq}{n}']) for eq in 'EC' for n in [48,64]]
    span=np.ptp(sweep,axis=0)
    depth=ref_db[:len(EL)].max(axis=0)-ref_db
    out=dict(case=case,GHz=f,az_deg=np.repeat(LOOKS[:,0],2),el_deg=np.repeat(LOOKS[:,1],2),
             pol=np.tile(POLS,len(LOOKS)),ref_dBsm=ref_db.flatten(),depth_dB=depth.flatten(),
             ghost_range_dB=np.ptp(shared,axis=0).flatten(),
             min_ref_dBsm=np.min(sweep,axis=0).flatten(),max_ref_dBsm=np.max(sweep,axis=0).flatten(),
             range_dB=span.flatten(),settled=(span<=.5).flatten())
    for key,a in y.items():
        out[key+'_dBsm']=db(a).flatten()
        out[key+'_delta_dB']=(db(a)-ref_db).flatten()
    d=pd.DataFrame(out)
    assert np.isfinite(d.select_dtypes(include='number')).all().all()
    return d

def save(df,name):
    df.to_csv(HERE/name,index=False,float_format='%.10g')

def score(df):
    methods=[k[:-9] for k in df.columns if k.endswith('_delta_dB')]
    counts,depths=[],[]
    for (case,f,pol),subset in df.groupby(['case','GHz','pol']):
        for grid,key,column,zero in [('elevation','az_deg','el_deg',0.),('azimuth','el_deg','az_deg',AZ_CUT_EL)]:
            a=subset[subset[key].eq(zero)]
            for scope in ['all','settled']:
                block=a if scope=='all' else a[a.settled]
                for m in methods:
                    diff=block[m+'_delta_dB']
                    if not len(diff) or diff.isna().all():continue
                    assert diff.notna().all()
                    bad=abs(diff)>3
                    lower=block[m+"_dBsm"]-block.max_ref_dBsm
                    upper=block[m+"_dBsm"]-block.min_ref_dBsm
                    entire=((lower>3)|(upper< -3)).sum()
                    any_miss=((upper>3)|(lower< -3)).sum()
                    new=abs(block.coupled_delta_dB)>3
                    fields=dict(case=case,GHz=f,pol=pol,cut=grid,scope=scope,method=m)
                    i=abs(diff).idxmax()
                    counts.append(dict(**fields,n=len(diff),misses_gt3=int(bad.sum()),
                            outside_all_8=int(entire),outside_any_of_8=int(any_miss),
                            gt05=int((abs(diff)>.5).sum()),p90_abs=abs(diff).quantile(.9),
                            peak_signed_error_dB=diff.loc[i],worst_deg=block.loc[i,column],
                            recovered_by_coupling=int((bad&~new).sum()),lost_by_coupling=int((new&~bad).sum())))
                    bins=[0,10,20,30,40,np.inf]
                    for lo,hi in zip(bins,bins[1:]):
                        g=bad[block.depth_dB.ge(lo)&block.depth_dB.lt(hi)]
                        depths.append(dict(**fields,lo_dB=lo,hi_dB=hi,n=len(g),misses_gt3=int(g.sum())))
    save(pd.DataFrame(counts),'summary.csv')
    save(pd.DataFrame(depths),'depth.csv')

def modes():
    rows=[]
    for case in CASES:
        for f in FREQ:
            z=np.load(HERE/f'seam_{case}_{f}.npz')
            for j,method in enumerate(z['labels']):
                a=z['partial_sums'][:,j]
                for n,b in enumerate(a):
                    for p,pol in enumerate(POLS):
                        err=abs(db(a[-1,:,p])-db(b[:,p]))
                        rows.append(dict(case=case,GHz=f,method=method,m=n,pol=pol,n=len(EL),
                            max_abs_dB=err.max(),gt05=int((err>.5).sum()),gt3=int((err>3).sum()),
                            max_field_change_m=abs(a[-1,:,p]-b[:,p]).max()))
    save(pd.DataFrame(rows),'modes.csv')

def figure(df,case,f):
    # Both angular cuts use the same phase center, levels, colors and sign convention.
    lines=[('bare','Bare cylinder','#85858d',':'),('piece20','20 mm piece','#7f62ab','--'),
           ('piece36','36 mm piece','#3872c2','-'),('unconstrained','Free strip currents','#bd381f','-'),
           ('node_only','Node match','#d18b00','-'),('rwgC64','3D CFIE (64)','#00886a','--'),
           ('ref','Full GHOST','#09243b','-'),('coupled','Constrained reuse','#008bbf','None')]
    fig,axes=plt.subplots(4,2,figsize=(14,11),height_ratios=(1.35,1.35,1.,1.))
    handles=[]
    for j,pol in enumerate(POLS):
        for i,(variable,fixed,angle,xlim) in enumerate([('el_deg','az_deg',0,(-90,90)),('az_deg','el_deg',25,(0,360))]):
            d=df[(df.pol==pol)&(df[fixed]==angle)].sort_values(variable)
            for k in (0,1):
                ax=axes[2*i+k,j]
                x=d[variable]
                if k:
                    ax.axhspan(-3,3,color='#e4f1eb')
                    ax.axhline(0,color='#688f87',lw=.8)
                for m,label,color,ls in lines:
                    if k and m=='ref':continue
                    y=d[m+('_delta_dB' if k else '_dBsm')]
                    opt=dict(marker='o',markevery=5,markersize=5,mfc='none',mew=1.25) if m=='coupled' else {}
                    h,=ax.plot(x,y,ls=ls,label=label,color=color,lw=2.1 if m=='ref' else 1.5,**opt)
                    if i==j==k==0:handles.append(h)
                if not k:
                    cut=('Elevation   ·   az 0°','Azimuth   ·   el +25°')[i]
                    ax.set_title(f'{pol}     {cut}',loc='left',fontsize=11,weight='bold')
                if not d.settled.all():
                    z=x[~d.settled]
                    ax.plot(z,np.ones(len(z)),transform=ax.get_xaxis_transform(),marker='v',
                            ls='none',color='black',ms=4,clip_on=False)
                ax.grid(color='#e2e5e9',lw=.65)
                ax.set_xlim(*xlim)
                ax.set_xticks(np.arange(*[xlim[0],xlim[1]+1,30 if not i else 60]))
                ax.yaxis.set_major_locator(MaxNLocator(6))
                ax.set_axisbelow(True)
                ax.spines[['top','right']].set_visible(False)
                if j==0:ax.set_ylabel('Test − reference (dB)' if k else 'Level (dBsm)')
                if k:ax.set_xlabel(('Elevation (°)','Azimuth (°)')[i])
    fig.suptitle(f'PEC annular root     /     {case}     /     {f} GHz',x=.06,y=.99,ha='left',weight='bold',fontsize=16)
    fig.legend(handles=handles,ncol=4,loc='upper left',bbox_to_anchor=(.06,.965,.88,0),mode='expand',frameon=False)
    fig.subplots_adjust(left=.068,right=.98,top=.887,bottom=.055,hspace=.52,wspace=.14)
    fig.savefig(HERE/f'{case}_{f}.png',dpi=135)
    plt.close(fig)

if __name__=='__main__':
    allrows=[]
    for case in CASES:
        for f in FREQ:
            d=collect(case,f)
            figure(d,case,f)
            allrows.append(d)
    df=pd.concat(allrows,ignore_index=True)
    save(df,'levels.csv')
    score(df)
    modes()
