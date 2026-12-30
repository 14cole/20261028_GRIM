"""Compare measured numerical sensitivity, fields and root fluxes at the same samples."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from compare import AZ,EL,CASES,db,reference,record,relative,report,chart,source

def data(job):
    with np.load(HERE/('band_'+job.replace('/','_')+'.npz')) as w:
        return {k:w[k] for k in w.files}

def run():
    records=[]
    modes=[]
    refs=[]
    time=[]
    for key,(nf,*_) in CASES.items():
        for f in (3,5):
            ref=source(key,f)
            r,df=reference(key,f)
            w=data(f'{key}/4/{f}/1/32/1')
            c=data(f'{key}/4/{f}/1/16/1/control')
            y=data(f'{key}/3/{f}/1/32/1')
            assert w['mode'][-1]==32 and c['mode'][-1]==w['mode'][1]==16
            assert c['constraint']<1.e-10
            np.testing.assert_array_equal(ref['root_xyz'],w['root_xyz'])
            vals={}
            for label,z in [('coupled',w['amp'][-1]),('blocked',c['root_zero']),('connected16',c['amp'][-1]),
                            ('cut_seam',w['blocked']),('coarse',y['amp'][-1])]:
                vals[label]=record(df,r,label,z)
            for j,h in enumerate(w['mode']):
                if h!=32:record(df,r,'cap'+str(h),w['amp'][j])
            # No threshold changes after the additional n=4 diagonal control.
            alt=source(key,f,4,'_flip')
            other=db(alt['amp'])
            df['range8_dB']=np.ptp(np.concatenate([r,other]),axis=0).ravel()
            df['error8_dB']=np.maximum(df.coupled_worst_dB,abs(other-vals['coupled']).max(axis=0).ravel())
            records.append(df)
            rot=0.
            if nf>1:
                x=w['amp'][-1]
                rot=relative(np.roll(x,len(AZ)//nf,axis=0),x)
            check=abs(db(c['amp'][-1])-db(w['amp'][1])).max()
            time.append(dict(shape=key,GHz=f,rows=int(w['rows']),triangles=int(w['triangles']),meridian=int(w['meridian']),
                      roots=len(w['root_xyz']),upper_mm=w['seams'][0]*1.e3,lower_mm=w['seams'][1]*1.e3,
                      wall_s=w['wall_s'][-1],cpu_s=w['cpu_s'][-1],peak_MiB=w['peak_MiB'][-1],
                      control_wall_s=c['wall_s'][-1],control_cpu_s=c['cpu_s'][-1],control_MiB=c['peak_MiB'][-1],
                      direct_s=float(ref['wall_s']),direct_cpu_s=float(ref['cpu_s']),direct_MiB=float(ref['peak_MiB']),
                      rotation=rot,order16_repeat_dB=check,change16_32_dB=abs(vals['connected16']-vals['coupled']).max(),
                      change_mesh_dB=abs(vals['coarse']-vals['coupled']).max()))
            chart(HERE,'root',key,f,r,{'Root blocked (16)':vals['blocked'],'Root connected (16)':vals['connected16']},3.)
            chart(HERE,'coupled',key,f,r,{'Coarser grid':vals['coarse'],'Fine grid':vals['coupled']},.5)
            chart(HERE,'seams',key,f,r,{'Ring seams blocked':vals['cut_seam'],'Ring seams connected':vals['coupled']},3.)
            for j,p in enumerate(['VV','HH']):
                for form,ext in [('E',0),('C',1)]:
                    for i,h in enumerate(w['mode']):
                        F=w['amp'][i,...,j]
                        J=w['root'][i,...,j]
                        target=ref['root'][ext,...,j]
                        refs.append(dict(shape=key,GHz=f,pol=p,eq=form,mode=h,
                            relative_root=relative(J,target),relative_field=relative(F,ref['amp'][ext,...,j]),
                            root_n=len(J),rms_abs_root=np.sqrt(np.mean(abs(J-target)**2))))
    df=report(HERE,records,['connected16','coupled','blocked','cut_seam','coarse','cap8','cap24'],'blocked')
    pd.DataFrame(time).to_csv(HERE/'timing.csv',index=False)
    pd.DataFrame(refs).to_csv(HERE/'root.csv',index=False)
    for file in sorted(HERE.glob('band_*.npz')):
        _,key,n,f,*_=file.stem.split('_')
        z=data(file.stem[5:])
        if 'bare' in file.name:
            continue
        ref=source(key,int(f),int(n))
        np.testing.assert_array_equal(ref['root_xyz'],z['root_xyz'])
        for j,h in enumerate(z['mode']):
            a=z['amp'][j]
            J=z['root'][j]
            d=abs(db(a)-db(ref['amp'][0]))
            modes.append(dict(run=file.stem,shape=key,GHz=f,n=n,order=h,triangles=int(z['triangles']),
                max_abs_dB=d.max(),over_half=(d>.5).sum(),over3=(d>3).sum(),rel_field=relative(a,ref['amp'][0]),
                rel_root=relative(J,ref['root'][0]),**{k:z[k][j] for k in ['sym','residual','cond','body_cond','cpu_s','wall_s','peak_MiB']}))
    pd.DataFrame(modes).to_csv(HERE/'modes.csv',index=False)
    # Replacing a band of the bare cylinder should preserve rotation symmetry to mesh accuracy.
    b=data('one/2/3/1/24/1/bare')
    q=np.load(HERE.parents[1]/'PO_REVIEW_4/R2/coupled_one_4_3_8_48.npz')
    base=db(q['bare'][-1])
    actual=db(b['amp'][-1])
    steps=[]
    for i,e,j in np.ndindex(base.shape):
        steps.append([AZ[i],EL[e],['VV','HH'][j],base[i,e,j],actual[i,e,j],actual[i,e,j]-base[i,e,j],
                      base[:,e,j].max()-base[i,e,j]])
    pd.DataFrame(steps,columns='az_deg el_deg pol ghost_dBsm band_dBsm delta_dB depth_dB'.split()).to_csv(HERE/'bare.csv',index=False)
    check=data('one/2/3/1/24/1/control')
    assert check['check']<1.e-10
    print('bare',abs(actual-base).max(),'principal reduction',float(check['check']))
    for field in ['coupled_dB','blocked_dB']:
        for scope in [df,df[df.screened]]:
            a=scope.loc[scope[field].abs().idxmax()]
            print(field,len(scope),a[['shape','GHz','az_deg','el_deg','pol','ref_dBsm','depth_dB','range_dB',
                                  'coupled_dB','coupled_dBsm','blocked_dB','blocked_dBsm','connected16_dBsm']].to_dict())
    print('8-way',sum(df.range8_dB<=.5),sum(df.screened&(df.error8_dB<=.5)))
if __name__=='__main__':run()
