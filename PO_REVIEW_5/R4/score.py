"""Compare absolute levels, response to a step change, and model splitting separately."""
from fixtures5 import *
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

methods=['old','submitted','probe','union']
styles={'old':('c7edff98','#84919c',':',2.7),
        'submitted':('47475c63','#bf4516','-',1.9),
        'probe':('Exact cutoff probe','#007872','--',1.6),
        'union':('One solid','#8555a0',':',1.5)}
refs=[]
def reference(c,off):
    archived=c in ('B','D') and off>=0
    levels=[]
    for j in [1,2 if archived or c=='E' else 3]:
        path=OLD/f'{c}_{j}_{off}.npz' if archived else HERE/f'whole_{c}_{off}_{j}.npz'
        with np.load(path) as z:
            t,cut,step,f,el=exterior(c,off,j)
            np.testing.assert_allclose(z['area_volume'],surface_stats(t),rtol=1.e-11,atol=1.e-15)
            assert np.array_equal(z['az'],AZ) and len(t)==z['faces'] and f==z['GHz'] and el==z['el']
            np.testing.assert_allclose(step,z['step_mm'],rtol=0,atol=1.e-10)
            assert np.array_equal(z['diag'][:,0],[1.,.5])
            refs.append(dict(case=c,offset_um=off,grid=j,archived=archived,triangles=len(t),
                  name=path.name,unknowns=int(z['diag'][0,1]),median_edge_mm=z['edge_mm'][0],
                  max_edge_mm=z['edge_mm'][1],EFIE_rcond=z['diag'][0,4],CFIE_rcond=z['diag'][1,4],
                  CPU_s=z['diag'][-1,3],wall_s=float(z['wall_s']),peak_MiB=float(z['peak_MiB'])))
            levels.extend(db(z['amp'][:,:,0,:2]))
    return np.array(levels)

def plot(c,pair,bounce,j,reference,fields):
    f,el=BLIND[c][-2:]
    fig,axes=plt.subplots(5,2,figsize=(12,11),sharex=True,layout='constrained',
                           gridspec_kw={'height_ratios':[1.3,1,1.3,1,1]})
    r=reference[:,2]
    for p in range(2):
        for i in [0,1]:
            high,low=axes[2*i:2*i+2,p]
            high.set_title(f'{c}   /   {f:g} GHz   /   {el:g}° elevation   /   {["VV","HH"][p]}   /   {j+i:+} μm')
            high.plot(AZ,r[i,:,p],color='#142b47',lw=2.1,label='Fine EFIE')
            high.plot(AZ,reference[i,3,:,p],color='#142b47',alpha=.6,lw=.9,ls='--',label='Fine CFIE')
            ok=np.ptp(reference[i,:,:,p],axis=0)<=.5
            for name,(label,color,style,width) in styles.items():
                value=fields[name][i,:,p]
                high.plot(AZ,value,color=color,ls=style,lw=width,label=label)
                low.plot(AZ,value-r[i,:,p],color=color,ls=style,lw=width)
            low.axhspan(-3,3,color='#def0eb',zorder=-2)
            low.scatter(AZ[~ok],np.zeros_like(AZ[~ok]),color='#15171a',marker='x',zorder=5,s=18)
            if not p:
                high.set_ylabel('Level   dBsm')
                low.set_ylabel('Error   dB')
        ax=axes[-1,p]
        ax.axhspan(-3,3,color='#def0eb',zorder=-2)
        ax.plot(AZ,r[1,:,p]-r[0,:,p],color='#142b47',lw=2.)
        for name,(label,color,style,width) in styles.items():
            change=fields[name][1,:,p]-fields[name][0,:,p]
            ax.plot(AZ,change,color=color,ls=style,lw=width)
        if not p:ax.set_ylabel('1 μm change   dB')
        ax.set_xlabel('Azimuth (degrees)')
    for ax in axes.flat:
        ax.set(xlim=(0,360),xticks=range(0,361,60))
        ax.grid(alpha=.2)
        ax.spines[['top','right']].set_visible(False)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=6,frameon=False)
    fig.savefig(HERE/f'{c}_{pair}_{bounce}.png',dpi=120)
    plt.close(fig)

def store(container,c,bounce,pair,j,reference,fields,support,depth):
    r=reference[2]
    for a,p in np.ndindex(r.shape):
        key=a,p
        row=dict(case=c,bounce=bounce,pair=pair,offset_um=j,step_mm=geometry(c,j)[4],
                 GHz=BLIND[c][-2],az_deg=AZ[a],el_deg=BLIND[c][-1],pol=['VV','HH'][p],
                 ref_dB=r[key],depth_dB=depth[key],spread_dB=np.ptp(reference[:,a,p]),screened=support[key])
        for i,k in enumerate(['coarse_EFIE','coarse_CFIE','fine_EFIE','fine_CFIE']):
            row[k]=reference[i,a,p]
        for name in methods:
            row[name]=fields[name][key]
            row[name+'_error']=row[name]-r[key]
            row[name+'_miss']=abs(row[name+'_error'])>3
            row[name+'_max_error']=np.max(abs(row[name]-reference[:,a,p]))
            row[name+'_min_error']=np.min(abs(row[name]-reference[:,a,p]))
            if name!='union':
                row[name+'_vs_union']=row[name]-fields['union'][key]
        for name,base in [('submitted','old'),('probe','submitted')]:
            row[name+'_gain']=row[base+'_miss'] and not row[name+'_miss']
            row[name+'_loss']=row[name+'_miss'] and not row[base+'_miss']
            row[name+'_robust_gain']=row[base+'_min_error']>3 and row[name+'_max_error']<=3
            row[name+'_robust_loss']=row[name+'_min_error']>3 and row[base+'_max_error']<=3
        container.append(row)

def export(rows,kind):
    label='ref_dBsm' if kind=='levels' else 'ref_change_dB'
    table=pd.DataFrame(rows).rename(columns={'ref_dB':label})
    table.to_csv(HERE/f'{kind}.csv',index=False,float_format='%.12g')
    table['depth_from_dB']=(table.depth_dB//10)*10
    for name in methods:
        table[name+'_abs']=table[name+'_error'].abs()
        if name!='union':table[name+'_split_miss']=table[name+'_vs_union'].abs()>3
    measures={'samples':('az_deg','size'),'max_reference_spread':('spread_dB','max')}
    for col in table:
        if col.endswith(('_gain','_loss','_miss')): measures[col]=(col,'sum')
        elif col.endswith('_abs'):measures[col+'_max']=(col,'max')
    for basename,keys in [('summary',['case','bounce','pair','pol']),('depth',['case','bounce','pair','pol','depth_from_dB'])]:
        out=[]
        for scope in ('all','screened'):
            subset=table if scope=='all' else table[table.screened]
            d=subset.groupby(keys).agg(**measures).reset_index()
            d.insert(0,'scope',scope)
            out.append(d)
        pd.concat(out).to_csv(HERE/f'{kind}_{basename}.csv',index=False,float_format='%.12g')
    return table

def main():
    levels=[]
    changes=[]
    saved={name:np.load(HERE/f'{name}.npz') for name in methods}
    for c,shift in STARTS.items():
        offsets=sorted({shift,shift+1,0,1})
        ref={j:reference(c,j) for j in offsets}
        for bounce in ('one','auto'):
            fields={name:{j:db(z[f'{c}_{j}_{bounce}']) for j in offsets} for name,z in saved.items()}
            if c in ('B','D'):
                # The old solver must reproduce the archived samples, including the old union.
                with np.load(OLD/f'{c}_po.npz') as prev:
                    for name,old in [('old','stock'),('union','union')]:
                        target=prev[old][np.isin(prev['offsets'],[0,1])] if bounce=='one' else prev[old+'_auto']
                        np.testing.assert_allclose([fields[name][0],fields[name][1]],db(target),atol=1.e-8,rtol=0)
            def depth(j):return ref[j][2].max(axis=0)-ref[j][2]
            def passed(j):return np.ptp(ref[j],axis=0)<=.5
            for j in offsets:
                tag='nominal' if j>=0 else 'earlier'
                store(levels,c,bounce,tag,j,ref[j],{n:fields[n][j] for n in methods},passed(j),depth(j))
            for tag,j in [('nominal',0),('shifted',shift)]:
                pair={n:np.stack([fields[n][j],fields[n][j+1]]) for n in methods}
                both=np.stack([ref[j],ref[j+1]])
                plot(c,tag,bounce,j,both,pair)
                store(changes,c,bounce,tag,j,both[1]-both[0],{n:a[1]-a[0] for n,a in pair.items()},
                      passed(j)&passed(j+1),depth(j))
    a=export(levels,'levels')
    b=export(changes,'changes')
    assert len(a)==1584 and len(b)==864
    pd.DataFrame(refs).to_csv(HERE/'reference_cost.csv',index=False,float_format='%.12g')
    costs=pd.concat([pd.read_csv(HERE/f'{name}_cost.csv') for name in methods])
    assert all(costs.groupby('method').size()==22)
    for case,start in STARTS.items():
        for name in methods:
            by_height=costs[(costs.method==name)&(costs.case==case)&(costs.bounce=='one')].set_index('offset_um')
            above=(by_height.rim_mm>.5*BLIND[case][2]).to_numpy()
            np.testing.assert_array_equal(above,by_height.index>(start if name=='submitted' else 0))
    costs.groupby('method').agg(cpu_s=('cpu_s','sum'),wall_s=('wall_s','sum'),peak_MiB=('peak_MiB','max'),
        cuts=('offset_um','size')).to_csv(HERE/'cost_summary.csv')
    for q,name,extra in [(a,'levels',[]),(b,'changes',['pair'])]:
        pieces=[]
        for scope in ['all','screened']:
            data=q if scope=='all' else q[q.screened]
            agg={'n':('az_deg','size')}
            for field in q:
                if field.endswith(('_gain','_loss','_miss')):agg[field]=(field,'sum')
            for impl in methods:
                agg[impl+'_max_abs_dB']=(impl+'_error',lambda v:abs(v).max())
            records=data.groupby(['bounce']+extra).agg(**agg).reset_index()
            records.insert(0,'scope',scope)
            pieces.append(records)
        pd.concat(pieces).to_csv(HERE/f'{name}_totals.csv',index=False)
    print('Level and 1 μm change checks complete')
if __name__=='__main__':main()
