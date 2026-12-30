"""Compare coherent short-piece differences with direct touching-sheet controls."""
from pathlib import Path
import sys,os,time,resource
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
HERE=Path(__file__).resolve().parent
R2=HERE.parent/'R2'
sys.path.insert(0,str(R2))
from fixtures import AZ,EL,CASES
CONFIGS={'short30':(3,30),'short40_coarse':(3,40),'short40':(4,40),'short50':(3,50)}
METHODS=['bare',*CONFIGS,'r2']
LABELS={'one':'One rectangular fin','pair':'Two swept fins','four':'Four swept fins'}
POL=('VV','HH')

def level(z):
    return 10*np.log10(4*np.pi*abs(z)**2+1.e-100)

def phase(f,dz_mm):
    # exp(+i k d.x) for both illumination and testing in the earlier EFIE kernels.
    return np.exp(4j*np.pi*f/.299792458*np.sin(np.radians(EL))*dz_mm*.001)[None,:,None]

def array(name,key='amp'):
    with np.load(name) as z:
        a=z[key]
    assert np.isfinite(a).all()
    return a

def collect(key,f):
    # Use the full-cylinder R2 blank, before any plate current. No enhanced basis.
    z=np.load(R2/f'coupled_{key}_4_{f}_8_48.npz')
    assert z['mode'][-1]==48 and z['body_elements']==80
    bare=z['bare'][-1]
    check=array(R2/f'coupled_one_4_{f}_8_48.npz','bare')[-1]
    assert np.max(abs(bare-check))<1.e-12
    assert np.max(abs(bare-z['bare'][-2]))<1.e-12
    assert np.max(abs(bare-bare[:1]))<1.e-12
    assert bare.shape==(len(AZ),len(EL),2)
    references=[array(R2/f'direct_{key}_{n}_{f}{fl}.npz') for n in (4,3) for fl in ('','_flip')]
    nominal=references[0]
    whole=level(np.stack(references))
    peak=np.max(whole[0],axis=0)
    all_angles=np.meshgrid(AZ,EL,POL,indexing='ij')
    row=dict(target=key,GHz=f,az_deg=all_angles[0].flatten(),el_deg=all_angles[1].flatten(),
             pol=all_angles[2].flatten(),reference_dBsm=whole[0].flatten(),
             depth_dB=(peak-whole[0]).flatten(),range_dB=np.ptp(whole,axis=0).flatten(),
             settled=(np.ptp(whole,axis=0)<=.5).flatten(),min_dBsm=whole.min(0).flatten(),
             max_dBsm=whole.max(0).flatten())
    for test,db in zip(['flip4','grid3','flip3'],whole[1:]):
        row[test+'_dBsm']=db.flatten()
        row[test+'_delta_dB']=(db-whole[0]).flatten()
    coupled=np.load(R2/f"coupled_{key}_4_{f}_8_64_pulse.npz")
    assert coupled["mode"][-2]==48
    outputs={"bare":bare,"r2":coupled["amp"][-2]}
    for test,(n,length) in CONFIGS.items():
        a=array(HERE/f'{key}_{n}_{length}_{f}.npz')
        b=array(HERE/f'bare_{n}_{length}_{f}.npz')*phase(f,-10 if key=='four' and length!=50 else 0)
        row[test+'_finned_dBsm']=level(a).flatten()
        row[test+'_blank_dBsm']=level(b).flatten()
        inc=a-b
        outputs[test]=bare+inc
        row[test+'_increment_ratio_dB']=(level(inc)-level(nominal-bare)).flatten()
        row[test+'_phase_error_deg']=np.angle(inc*np.conj(nominal-bare),deg=True).flatten()
    for test,a in outputs.items():
        row[test+'_dBsm']=level(a).flatten()
        row[test+'_delta_dB']=(level(a)-whole[0]).flatten()
    row['short40_mesh_change_dB']=(level(outputs['short40'])-level(outputs['short40_coarse'])).flatten()
    d=pd.DataFrame(row)
    assert np.isfinite(d.select_dtypes(include='number')).all().all()
    return d

def save(table,name):
    table.to_csv(HERE/name,index=False,float_format='%.11g')

def tables(df):
    counts,depths=[],[]
    for (case,f,el,pol),g in df.groupby(['target','GHz','el_deg','pol'],sort=False):
        for scope in ['all','settled']:
            block=g if scope=='all' else g[g.settled]
            for m in METHODS:
                common=dict(target=case,GHz=f,el_deg=el,pol=pol,scope=scope,method=m)
                if not len(block):continue
                delta=block[m+'_delta_dB']
                failure=abs(delta)>3
                base=abs(block.bare_delta_dB)>3
                lower=block[m+'_dBsm']-block.max_dBsm
                upper=block[m+'_dBsm']-block.min_dBsm
                worst=abs(delta).idxmax()
                counts.append(dict(**common,n=len(block),over05=(abs(delta)>.5).sum(),
                       over3=failure.sum(),outside_all_4=((lower>3)|(upper< -3)).sum(),
                       outside_any_4=((upper>3)|(lower< -3)).sum(),
                       recovered=(base&~failure).sum(),lost=(~base&failure).sum(),
                       median_abs_dB=abs(delta).median(),p90_abs_dB=abs(delta).quantile(.9),
                       worst_az_deg=block.loc[worst,'az_deg'],worst_delta_dB=delta.loc[worst]))
                for lo,hi in zip((0,10,20,30,40),(10,20,30,40,np.inf)):
                    idx=block.depth_dB.ge(lo)&block.depth_dB.lt(hi)
                    depths.append(dict(**common,min_dB=lo,max_dB=hi,n=idx.sum(),over3=failure[idx].sum(),
                               recovered=(base[idx]&~failure[idx]).sum(),lost=(~base[idx]&failure[idx]).sum()))
    save(pd.DataFrame(counts),'summary.csv')
    save(pd.DataFrame(depths),'depth.csv')

def costs():
    rows=[]
    for path in sorted(HERE.glob('*.npz')):
        target,n,length,f=path.stem.split('_')
        with np.load(path) as z:
            props={k:z[k].item() for k in z if not z[k].ndim}
        rows.append(dict(target=target,GHz=int(f),**props))
    cost=pd.DataFrame(rows)
    save(cost,'cost.csv')
    ref=[]
    for key in CASES:
        for f in [3,5]:
            a=np.load(R2/f'direct_{key}_4_{f}.npz')
            b=np.load(R2/f'coupled_{key}_4_{f}_8_64_pulse.npz')
            ref.append(dict(target=key,GHz=f,triangles=a['triangles'].item(),RWG=a['count'].item(),
               direct_wall_s=a['wall_s'].item(),direct_MiB=a['peak_MiB'].item(),
               r2_wall_s=b['wall_s'][-2],r2_MiB=b['peak_MiB'][-2]))
    save(pd.DataFrame(ref),'r2_cost.csv')

def plot(key,f,d):
    fig,ax=plt.subplots(6,2,figsize=(14,14))
    styles=[('bare','Bare GHOST','#7d7c87',':',1.65),('short30','30 mm, n = 3','#9352ae','--',1.45),
             ('short40','40 mm, n = 4','#c43f1b','-',1.6),
             ('short50','50 mm, n = 3','#2b65b1','-',1.3),
             ('r2','R2 coupled','#12846f','-.',1.5),('reference','Direct, n = 4','#102d4c','-',1.85)]
    handles=[]
    for j,pol in enumerate(POL):
        for i,el in enumerate(EL):
            s=d[(d.pol==pol)&(d.el_deg==el)].sort_values('az_deg')
            x=s.az_deg
            for k in (0,1):
                a=ax[2*i+k,j]
                if k:
                    a.axhspan(-3,3,color='#e0f1ea')
                    a.axhline(0,color='#5a7662',lw=.8)
                else:
                    a.set_title(f'{pol}    /    elevation {el:g}°',loc='left',fontsize=11,weight='bold')
                for m,name,color,style,lw in styles:
                    if k and m=='reference':continue
                    y=s[m+('_delta_dB' if k else '_dBsm')]
                    h,=a.plot(x,y,label=name,color=color,linestyle=style,lw=lw)
                    if i==j==k==0:handles.append(h)
                mask=~s.settled
                if mask.any():
                    a.plot(x[mask],np.full(mask.sum(),1.),'v',color='#363541',ms=3.3,
                           transform=a.get_xaxis_transform(),clip_on=False)
                a.set_xlim(0,360)
                a.set_xticks(np.arange(0,361,45))
                a.grid(color='#e2e5e9',lw=.65)
                a.set_axisbelow(True)
                a.spines[['top','right']].set_visible(False)
                a.yaxis.set_major_locator(MaxNLocator(6))
                if i==2 and k:a.set_xlabel('Azimuth (°)')
                if j==0:a.set_ylabel('Test − direct (dB)' if k else 'Level (dBsm)')
    fig.suptitle(f'{LABELS[key]}     /     {f} GHz',x=.06,y=.99,ha='left',weight='bold',fontsize=16)
    fig.legend(handles=handles,ncol=len(handles),loc='upper left',bbox_to_anchor=(.06,.968,.90,0),
               mode='expand',frameon=False)
    fig.subplots_adjust(left=.072,right=.98,top=.917,bottom=.047,hspace=.52,wspace=.14)
    fig.savefig(HERE/f'{key}_{f}.png',dpi=135)
    plt.close(fig)

if __name__=='__main__':
    shifted=array(HERE/'shifted_3_40_3.npz')
    aligned=array(HERE/'bare_3_40_3.npz')*phase(3,-10)
    print('translated blank max discrepancy (m)',np.max(abs(shifted-aligned)),flush=True)
    np.testing.assert_allclose(shifted,aligned,rtol=0,atol=1.e-10)
    frames=[]
    for key in CASES:
        for f in [3,5]:
            d=collect(key,f)
            plot(key,f,d)
            frames.append(d)
    df=pd.concat(frames,ignore_index=True)
    save(df,'levels.csv')
    tables(df)
    costs()
