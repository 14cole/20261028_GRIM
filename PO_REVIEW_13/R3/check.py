"""Verify chord-only refinement, all component changes and common trace projections."""
import sys
import numpy as np
import pandas as pd
from chord import HERE,R12
from flux import a,mesh_check,metrics

FIELDS=['amp','bare','increment']
OLD=['F641','F756','F871','A905','H871','S24']
KEY=['az_deg','el_deg','pol']
CAP=1-10**(-.5/20)

def frame():
    return pd.DataFrame({name:value.ravel() for name,value in zip(KEY,a.CUT)})

def controls():
    out=[a.load(n,False) for n in [40,48,56]]
    return out+[a.field(R12/f'R{n}/{file}.npz',False)
                for n,file in [(5,'aft'),(6,'order'),(7,'span24')]]

def comparisons(grids,change):
    c=pd.read_csv(R12/'R8/controls.csv')
    common=frame().merge(c,on=KEY,validate='one_to_one',how='left')
    assert len(common)==432 and common.GHz.eq(10).all()
    screen=frame()
    screen['region']=np.where(screen.el_deg==0,'broadside','oblique')
    screen['GHz']=10
    fields=[]
    for field in FIELDS:
        tag=field+'_'
        z=np.stack([grid[field].ravel() for grid in grids+[change]])
        z0=z[2]
        level=a.db(z)
        np.testing.assert_allclose(level[:-1].T,common[[t+'_'+field+'_dBsm' for t in OLD]],atol=1.e-9)
        d=a.table(['C879','F871'],[change,grids[2]],field)
        d=d.drop(columns=['all_range_dB','last_range_dB','last_max_phase_deg','last_max_rel'])
        d['six_range_dB']=np.ptp(level[:-1],axis=0)
        d['seven_range_dB']=np.ptp(level,axis=0)
        d['six_relative']=np.max(abs(z[:-1]/z0-1),axis=0)
        d['seven_relative']=np.max(abs(z/z0-1),axis=0)
        d['region']=screen.region
        for k in ['range_dB','relative']:
            np.testing.assert_allclose(d['six_'+k],common[tag+k],rtol=1.e-9,atol=1.e-10)
        for prefix in ['six','seven']:
            screen[prefix+'_'+field]=d[prefix+'_range_dB']<=.5
            screen[prefix+'_'+field+'_complex']=d[prefix+'_relative']<=CAP
        d['over_three']=abs(d.C879_dB)>3
        d['over_half']=abs(d.C879_dB)>.5
        fields.append(d)
    for prefix in ('six','seven'):
        screen[prefix+'_joint']=screen[[prefix+'_'+k for k in FIELDS]].all(axis=1)
        screen[prefix+'_amplitude']=screen[[prefix+'_'+k+'_complex' for k in FIELDS]].all(axis=1)
        screen[prefix+'_both']=screen[prefix+'_joint']&screen[prefix+'_amplitude']
    for k,j in [('amp','six'),('joint','joint'),('both','both'),('amplitude','amplitude')]:
        np.testing.assert_array_equal(screen['six_'+k],common[j])
        assert not (screen['seven_'+k]&~screen['six_'+k]).any()
    cols=[k for k in screen if k.startswith(('six_','seven_'))]
    out=screen.groupby(['region','el_deg','pol'])[cols].sum().reset_index()
    return pd.concat(fields,ignore_index=True),screen,out

def stats(t,keys):
    out=[]
    for group,d in t.groupby(keys):
        z=abs(d.C879_dB)
        row=dict(zip(keys,group))
        row.update(n=len(d),over_three=d.over_three.sum(),over_half=d.over_half.sum(),median_dB=z.median(),
            max_dB=z.max(),max_phase_deg=abs(d.C879_phase_deg).max(),rms_mm=np.sqrt(np.mean(d.C879_mm**2)),
            six=(d.six_range_dB<=.5).sum(),seven=(d.seven_range_dB<=.5).sum())
        out.append(row)
    return pd.DataFrame(out)

def smooth(before,after):
    root=R12.parent
    def load(path):
        with np.load(root/path) as q:return q['amp']
    v=load('PO_REVIEW_9/R5/smooth_10_12.npz')
    e=load('PO_REVIEW_11/R2/efie_10_12.npz')
    h=np.tile(load('PO_REVIEW_11/R1/rim12.npz'),(72,1,1))
    level=a.db(np.stack([v,e,h]))
    spread=np.ptp(level,axis=0)
    assert spread.max()<.146 and np.ptp(a.phase(np.stack([v,e,h]),v),axis=0).max()<.443
    d=frame()
    d['GHz']=10
    d['nominal_dBsm']=level[0].ravel()
    d['global_depth_dB']=(level[0].max(1,keepdims=True)-level[0]).ravel()
    d['smooth_range_dB']=spread.ravel()
    for tag,q in [('F871',before),('C879',after)]:
        z=q['bare']
        d[tag+'_dBsm']=a.db(z).ravel()
        d[tag+'_dB']=d[tag+'_dBsm']-d.nominal_dBsm
        d[tag+'_phase_deg']=a.phase(z,v).ravel()
        d[tag+'_mm']=abs(v-z).ravel()*1.e3
        d[tag+'_over3']=abs(d[tag+'_dB'])>3
        d[tag+'_worst_dB']=abs(level-a.db(z)).max(0).ravel()
    d['gained']=d.F871_over3&~d.C879_over3
    d['lost']=~d.F871_over3&d.C879_over3
    return d

def angular(before,after):
    bare=after['bare_modes']-before['bare_modes']
    wall=after['paired']-before['paired']
    direct=(after['arm_terms']-before['arm_terms']).sum(0)
    np.testing.assert_allclose(a.tiles((bare+wall).sum(0)+direct),after['amp']-before['amp'],atol=1.e-11)
    out=[]
    for k,v in [('bare',bare),('response',wall),('remaining_wall',bare+wall)]:
        for i,el in enumerate(a.EL):
            for j,pol in enumerate(['VV','HH']):
                rms=1.e3*np.sqrt(np.mean(abs(v[:,:,i,j])**2,axis=1))
                for m,mm in enumerate(rms):
                    out.append(dict(field=k,el_deg=el,pol=pol,order=m,mm=mm,leader=m==rms.argmax()))
    return pd.DataFrame(out)

def resources(before,after):
    rows=[]
    for label,z in [('F871',before),('C879',after)]:
        row={k:z[k].item() for k in ['panels','unknowns','root_edges','intervals','cpu_s','wall_s','peak_MiB','disk_bytes']}
        row.update(grid=label,max_cond=z['diag'][:,0].max(),cond6=z['diag'][6,0],
            residual=z['diag'][:,1].max(),max_probe=z['ranks'][:,2].max(),max_rank=z['ranks'][:,1].max())
        rows.append(row)
    return pd.DataFrame(rows)

def plot_roots(d):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(2,3,figsize=(14,6.7),sharex=True,sharey=True,layout='constrained')
    colors=['#172b4a','#ad411c','#137764']
    for i,p in enumerate(['VV','HH']):
        for j,el in enumerate(a.EL):
            x=d[(d.pol==p)&(d.el_deg==el)]
            u=ax[i,j]
            for k,name,color in zip(['root_rel','coarse_density_rel','resolved_density_rel'],
                    ['Integrated flux, 8 intervals','Normal trace, 8 intervals','Normal trace, 160 intervals'],colors):
                u.plot(x.az_deg,100*x[k],label=name,c=color,lw=1.35)
            u.grid(alpha=.2)
            u.set_xticks(np.arange(0,361,60));u.set_xlim(0,360)
            u.set_title(f'10 GHz     {el:g}° elevation     {p}')
            if not j:u.set_ylabel('Relative change (%)')
            if i:u.set_xlabel('Azimuth (degrees)')
    peak=d[['root_rel','coarse_density_rel','resolved_density_rel']].max().max()
    ax[0,0].set_ylim(0,105*peak)
    fig.legend(*ax[0,0].get_legend_handles_labels(),ncol=3,loc='outside upper center',frameon=False)
    fig.savefig(HERE/'roots.png',dpi=135)
    plt.close(fig)

def plot_field(k,desc,original,change):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(6,3,figsize=(14,10.5),sharex=True,layout='constrained')
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate(a.EL):
            top,diff,phase=ax[3*i:3*i+3,j]
            top.set_title(f'10 GHz     {desc}     {el:g}° elevation     {pol}')
            x=original[k][:,j,i]
            y=change[k][:,j,i]
            top.plot(a.AZ,a.db(x),color='#172b4a',lw=1.6,label='F871')
            top.plot(a.AZ,a.db(y),color='#ad411c',lw=1.4,ls='--',label='C879')
            if np.ptp(np.r_[a.db(x),a.db(y)])<0.002:
                c=np.mean(np.r_[a.db(x),a.db(y)])
                top.set_ylim(c-.002,c+.002)
            for axis,shift,tol in [(diff,a.db(y)-a.db(x),.005),(phase,a.phase(y,x),.01)]:
                axis.plot(a.AZ,shift,color='#ad411c',lw=1.3)
                axis.axhline(0,color='#172b4a',lw=.8,alpha=.65)
                limit=max(np.max(abs(shift))*1.1,tol)
                axis.set_ylim(-limit,limit)
            for axis,title in zip((top,diff,phase),('Level (dBsm)','Signed shift (dB)','Phase shift (deg)')):
                if not j:axis.set_ylabel(title)
                axis.grid(alpha=.2)
                axis.set_xticks(np.arange(0,361,60));axis.set_xlim(0,360)
                axis.ticklabel_format(axis='y',useOffset=False)
            if i:phase.set_xlabel('Azimuth (degrees)')
    fig.legend(*ax[0,0].get_legend_handles_labels(),ncol=2,loc='outside upper center',frameon=False)
    fig.savefig(HERE/(k+'.png'),dpi=135)
    plt.close(fig)

def run(draw):
    old,new=mesh_check()
    grids=controls()
    original=grids[2]
    change=a.field(HERE/'chord40.npz',False)
    geo,u,v,trace,local=metrics(old,new,original,change)
    paired=a.shifts('F871','C879',dict(original,roots=u),dict(change,roots=v))
    np.testing.assert_allclose(paired.root_rel,trace['root_rel'],atol=1.e-13)
    for k,r in trace.items():
        paired[k]=r
    paired['region']=np.where(paired.el_deg==0,'broadside','oblique')
    levels,screen,coverage=comparisons(grids,change)
    s=smooth(original,change)
    counts=stats(levels,['region','field'])
    for fn,d in [('levels.csv.gz',levels),('screen.csv',screen),('coverage.csv',coverage),
                 ('summary.csv',counts),('depth.csv',stats(levels,['field','depth_bin'])),
                 ('cuts.csv',stats(levels,['field','el_deg','pol'])),('changes.csv.gz',paired),
                 ('complex.csv',a.groups(paired,['first','region'])),('smooth.csv',s),
                 ('orders.csv',angular(original,change)),('timing.csv',resources(original,change)),
                 ('geometry.csv',pd.DataFrame(geo)),('stations.csv',local)]:
        a.saved(HERE,fn,d,draw)
    if draw:
        for k,desc in zip(FIELDS,['Complete','Bare','Fin increment']):
            plot_field(k,desc,original,change)
        plot_roots(paired)
        print(counts.round(4).to_string(index=False))
    print('Verified the matched physical surfaces, 264 and 328 oriented root edges, common flux projections and 1,296 levels.')

if __name__=='__main__':
    run('generate' in sys.argv[1:])
