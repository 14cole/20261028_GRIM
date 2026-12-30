"""Rebuild all comparisons and verify quadrature on the R3 fixed hull."""
import sys
import numpy as np
import pandas as pd
from quadrature import HERE,R3,control
sys.path.insert(0,str(R3))
import check as base
sys.path.insert(0,str(HERE.parent/'R1'))
import stream

labels=['Q246','Q346','Q256','Q248','Q258','Q358']
base.PAIRS=[('Q246',k) for k in labels[1:]]+[('Q346','Q358'),('Q258','Q358'),('Q248','Q258'),('Q256','Q258')]

def load(label,p,i,logs,diag):
    from_fins=label=='Q358'
    path={'Q246':R3/'frozen56.npz','Q358':HERE.parent/'R6/order.npz'}.get(label,HERE/(label[1:]+'.npz'))
    with np.load(path) as q:
        assert q['GHz']==10 and q['drive_order']==4 and q['M']==96
        np.testing.assert_array_equal(q['rule'],list(map(int,label[1:])))
        np.testing.assert_array_equal(q['az'],base.AZ)
        np.testing.assert_array_equal(q['el'],base.EL)
        if from_fins:
            assert q['frozen']==68 and q['target_n']==56 and q['intervals']==871 and q['root_count']==32
        else:
            assert q['meridian']==871 and q['n']==56 and q['frozen'] and q['panels']==83616 and q['unknowns']==167136
            np.testing.assert_array_equal(p[0],q['coordinates'])
            np.testing.assert_array_equal(i[0],q['indices'])
            assert int(q['disk_bytes'])==49*1741**2*16
        w=q['bare_modes' if from_fins else 'orders']
        assert w.shape==(49,18,3,2)
        v=q['bare']
        np.testing.assert_allclose(v,np.tile(w.sum(0),(4,1,1)),rtol=0,atol=1.e-13)
        np.testing.assert_allclose(v,np.roll(v,3,axis=0),rtol=0,atol=1.e-11)
        cond,res=q['diag'][:49].T
        assert max(res)<1.e-9 and min(cond)>=1
        for order in range(49):
            diag.append(dict(grid=label,order=order,condition=cond[order],residual=res[order]))
        logs.append(dict(grid=label,scope='finned run' if from_fins else 'bare',
            cpu_s=float(q['cpu_s']),elapsed_s=float(q['wall_s']),peak_MiB=float(q['peak_MiB']),
            disk_bytes=int(q['disk_bytes']),condition=max(cond),order=np.argmax(cond),
            cond6=cond[6],residual=max(res),residual6=res[6]))
    if label=='Q246':
        with np.load(HERE.parent/'R2/n56.npz') as q:
            np.testing.assert_allclose(v,q['bare'],rtol=0,atol=1.e-12)
            np.testing.assert_allclose(w,q['bare_modes'],rtol=0,atol=1.e-12)
            np.testing.assert_allclose(cond,q['diag'][:49,0],rtol=1.e-10)
    return v,w

def nonlinear(data):
    # Use complex field contrasts, including phase, before taking magnitudes.
    B,F,N,S,C,H=[data[label][1] for label in labels]
    terms={'far':F-B,'near':N-B,'singular':S-B,'close':C-B,'full':H-B,
           'near_x_singular':C-N-S+B,'far_x_close':H-F-C+B,
           'nonadditive':H-F-N-S+2*B}
    np.testing.assert_allclose(terms['nonadditive'],terms['near_x_singular']+terms['far_x_close'],atol=1.e-14)
    rows=[]
    for label,w in terms.items():
        for j,el in enumerate(base.EL):
            for k,pol in enumerate(('VV','HH')):
                z=1000*w[:,0,j,k]
                row=dict(term=label,GHz=10.,az_deg=0.,el_deg=el,pol=pol,
                         leading_order=np.argmax(abs(z)),leading_mm=max(abs(z)))
                for name,a in [('total',z.sum()),('mode6',z[6]),('rest',z.sum()-z[6])]:
                    row[name+'_mm']=abs(a)
                    row[name+'_real_mm']=a.real
                    row[name+'_imag_mm']=a.imag
                rows.append(row)
    return pd.DataFrame(rows)

def run(draw):
    p,i=control.geometry(56,True)
    a,b,*_=stream.make(32,16,56)
    np.testing.assert_array_equal(a,p)
    np.testing.assert_array_equal(b,i)
    logs=[];diag=[]
    data={g:load(g,p,i,logs,diag) for g in labels}
    r,q=base.controls()
    levels=[]
    for label,(v,w) in data.items():
        t=base.level_table(label,v,w,r,q)
        t['best_dB']=abs(base.db(v)-base.db(r)).min(0).ravel()
        t['all_over3']=t.best_dB>3
        t['any_over3']=t.worst_dB>3
        t['mode6_error_mm']=np.tile(abs(w[6]-q[6]),(4,1,1)).ravel()*1000
        t['rest_error_mm']=np.tile(abs((v[:18]-r[0,:18])-(w[6]-q[6])),(4,1,1)).ravel()*1000
        levels.append(t)
    d=pd.concat(levels,ignore_index=True)
    r6=pd.read_csv(HERE.parent/'R6/smooth.csv')
    for grid,key in [('Q246','F871'),('Q358','H871')]:
        x=d[d.grid==grid].merge(r6,on=['az_deg','el_deg','pol'],validate='one_to_one')
        assert len(x)==432
        for col,right in [('level_dBsm','dBsm'),('delta_dB','dB'),('phase_deg','phase_deg'),('abs_mm','mm')]:
            np.testing.assert_allclose(x[col],x[key+'_'+right],rtol=0,atol=1.e-8)
    _,contrib,details=base.contrasts(d,data)
    assert len(d)==432*len(labels) and len(details)==432*len(base.PAIRS)
    peak=lambda x:abs(x).max()
    def grouped(by):
        return d.groupby(by).agg(n=('grid','size'),over3=('over3','sum'),over_half=('over_half','sum'),
            max_error_dB=('delta_dB',peak),max_phase_deg=('phase_deg',peak),worst_control_dB=('worst_dB','max'),
            all_over3=('all_over3','sum'),any_over3=('any_over3','sum'),
            max_mode6_error_mm=('mode6_error_mm',peak)).reset_index()
    def shifts(by):
        return details.groupby(by).agg(n=('change_dB','size'),changed_over3=('change_dB',lambda x:sum(abs(x)>3)),
            changed_over_half=('change_dB',lambda x:sum(abs(x)>.5)),gained=('gained','sum'),lost=('lost','sum'),
            worse=('worse','sum'),complex_worse=('complex_worse','sum'),max_dB=('change_dB',peak),
            max_deg=('change_deg',peak)).reset_index()
    tables={'levels.csv.gz':d,'cuts.csv':d[d.az_deg==0].reset_index(drop=True),'summary.csv':grouped(['grid']),
        'depth.csv':grouped(['grid','depth_bin']),'timing.csv':pd.DataFrame(logs),'condition.csv':pd.DataFrame(diag),
        'harmonics.csv.gz':contrib,'pairs.csv.gz':details,'changes.csv':shifts(['first','second']),
        'change_depth.csv':shifts(['first','second','depth_bin']),'interaction.csv':nonlinear(data)}
    for key,t in tables.items():
        if draw:t.to_csv(HERE/key,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(HERE/key),t,check_dtype=False,rtol=1.e-9,atol=1.e-10)
    if draw:
        import plots
        plots.HERE=HERE
        plots.COLORS.update(dict(zip(labels,['#333d9d','#b74714','#148144','#773ca7','#007e8e','#ad1149'])))
        plots.curves(d,['Q246','Q346','Q258','Q358'],'combined.png')
        plots.curves(d,['Q246','Q256','Q248','Q258'],'close.png')
        modes(contrib,pd.DataFrame(diag),plots)
        conditional(details,plots)
    print('Verified common mesh, modal sums, baseline replay,',len(d),'levels,',len(details),'changes and interactions.')

def conditional(d,pltlib):
    fig,axes=pltlib.plt.subplots(2,3,figsize=(13,6),layout='constrained',sharex=True)
    traces=[('Q246','Q256','#148144'),('Q246','Q248','#773ca7'),('Q246','Q258','#007e8e'),('Q346','Q358','#ad1149')]
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate([-60,0,60]):
            ax=axes[i,j]
            for a,b,color in traces:
                x=d[(d['first']==a)&(d['second']==b)&(d.el_deg==el)&(d.pol==pol)]
                ax.plot(x.az_deg,1000*x.change_dB,color=color,label=f'{a} → {b}')
            ax.axhline(0,color='black',lw=.5)
            ax.set_title(f'10 GHz   {pol}  {el:g}° elevation')
            ax.set_xticks(np.arange(0,361,60))
            ax.set_xlim(0,360)
            ax.grid(alpha=.2)
            if not j:ax.set_ylabel('Level change (0.001 dB)')
            if i:ax.set_xlabel('Azimuth (deg)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(HERE/'conditional.png',dpi=125)
    pltlib.plt.close(fig)

def modes(d,diag,pltlib):
    fig,axes=pltlib.plt.subplots(2,2,figsize=(12,7),layout='constrained')
    for grid,style,size in zip(labels,['-','-','-',':','--','--'],[7,7,6,4,3,3]):
        y=diag[diag.grid==grid]
        color=pltlib.COLORS[grid]
        axes[0,0].semilogy(y.order,y.condition,marker='o',ls=style,ms=size,label=grid,color=color)
        if grid=='Q246':continue
        for ax,el,pol in [(axes[0,1],-60,'VV'),(axes[1,0],60,'VV'),(axes[1,1],60,'HH')]:
            x=d[(d['first']=='Q246')&(d['second']==grid)&(d.el_deg==el)&(d.pol==pol)]
            ax.semilogy(x.order,x.shift_mm,marker='o',ls=style,ms=size,color=color)
            ax.set_title(f'10 GHz, 0° azimuth, {el:g}° elevation, {pol}')
            ax.set_ylabel('Change from Q246 (mm)')
            ax.set_ylim(1.e-6,10)
    axes[0,0].set_title('Wall condition estimate, 10 GHz')
    axes[0,0].set_ylabel('1-norm condition estimate')
    for ax in axes.ravel():
        if ax==axes[0,0]:
            ax.set_xticks(np.arange(0,49,3))
        else:
            ax.set_xticks(np.arange(0,19));ax.set_xlim(-.6,18.6)
        ax.grid(alpha=.2)
        ax.set_xlabel('Paired angular order')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=6,frameon=False)
    fig.savefig(HERE/'orders.png',dpi=125)
    pltlib.plt.close(fig)

if __name__=='__main__':run('generate' in sys.argv[1:])
