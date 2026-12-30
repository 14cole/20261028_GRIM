"""Reproduce the held-out scores from the complex amplitudes and root fluxes."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import compare as c

def source(key,f,n=4,suffix=''):
    assert key=='three'
    with np.load(HERE/f'ref_{n}_{f}{suffix}.npz') as w:
        assert w['n']==n and w['GHz']==f and w['sectors']==(1 if suffix=='_dense' else 3)
        return {k:w[k] for k in w.files}

def run():
    frames,metrics,checks,tabtime=[],[],[],[]
    cyclic=source('three',3,2)
    dense=source('three',3,2,'_dense')
    np.testing.assert_array_equal(cyclic['root_xyz'],dense['root_xyz'])
    for i,eq in enumerate(['EFIE','CFIE']):
        checks.append(dict(eq=eq,max_dB=abs(c.db(cyclic['amp'][i])-c.db(dense['amp'][i])).max(),
                     rel_field=c.relative(cyclic['amp'][i],dense['amp'][i]),
                     rel_root=c.relative(cyclic['root'][i],dense['root'][i])))
        assert max(list(checks[-1].values())[1:])<1e-9
    pd.DataFrame(checks).to_csv(HERE/'rotation.csv',index=False)
    for f in (3,5):
        ref=source('three',f)
        r,d=c.reference('three',f,loader=source)
        rev=c.db(source('three',f,4,'_flip')['amp'])
        z=np.load(HERE/f'mix_4_{f}.npz')
        np.testing.assert_array_equal(z['root_xyz'],ref['root_xyz'])
        np.testing.assert_array_equal(z['mode'],[8,16,24,32])
        assert z['constraint']<1e-10
        coupled=c.record(d,r,'coupled',z['amp'][-1])
        blocked=c.record(d,r,'blocked',z['root_zero'])
        lower=c.record(d,r,'cap16',z['amp'][1])
        d['range8_dB']=np.ptp(np.concatenate([r,rev]),axis=0).ravel()
        d['error8_dB']=np.maximum(d.coupled_worst_dB,abs(rev-coupled).max(axis=0).ravel())
        d['EFIE_range_dB']=np.ptp(r[::2],axis=0).ravel()
        app={}
        for name in ('po','option'):
            with np.load(HERE/f'three_4_{name}.npz') as tab:
                assert tab['triangles']==ref['triangles']
                app[name]=c.record(d,r,name,tab['amp'][:,:,(f-3)//2])
                if f==3:
                    tabtime.append(dict(method=name,**{k:tab[k].item() for k in tab.files if k!='amp'}))
        c.chart(HERE,'tab','three',f,r,{'PO':app['po'],'PO with GHOST':app['option']},3.)
        frames.append(d)
        c.chart(HERE,'root','three',f,r,{'Root blocked':blocked,'Root connected':coupled},3.)
        c.chart(HERE,'coupled','three',f,r,{'Order 16':lower,'Order 32':coupled},.5)
        for j,h in enumerate(z['mode']):
            q=z['amp'][j]
            metrics.append(dict(GHz=f,order=h,relative_field=c.relative(q,ref['amp'][0]),
                relative_root=c.relative(z['root'][j],ref['root'][0]),
                equations_root=c.relative(ref['root'][1],ref['root'][0]),
                root_vs_cfie=c.relative(z['root'][j],ref['root'][1]),
                rotation=c.relative(np.roll(q,len(c.AZ)//3,axis=0),q),
                delta32_dB=abs(c.db(q)-coupled).max(),cpu_s=z['cpu_s'][j],
                wall_s=z['wall_s'][j],peak_MiB=z['peak_MiB'][j],cond=z['cond'][j],
                body_cond=z['body_cond'][j],residual=z['residual'][j],sym=z['sym'][j],
                direct_cpu_s=float(ref['cpu_s']),direct_wall_s=float(ref['wall_s']),
                direct_peak_MiB=float(ref['peak_MiB'])))
        z.close()
    pd.DataFrame(metrics).to_csv(HERE/'diagnostics.csv',index=False)
    d=c.report(HERE,frames,['coupled','blocked','cap16'],'blocked')
    (HERE/'tab').mkdir(exist_ok=True)
    c.report(HERE/'tab',frames,['po','option','coupled'],'po')
    d['first_az_deg']=d.az_deg%120
    groups=d.groupby(['GHz','first_az_deg','el_deg','pol'])
    assert (groups.size()==3).all()
    spans=groups[[x+'_dBsm' for x in ['ref','coupled','po','option']]].agg(lambda x:x.max()-x.min())
    spans.columns=[k.replace('_dBsm','_range_dB') for k in spans.columns]
    spans.to_csv(HERE/'symmetry.csv')
    pd.DataFrame(tabtime).to_csv(HERE/'tab/timing.csv',index=False)
    for label in ('coupled','blocked'):
        for a in (d,d[d.screened]):
            row=a.loc[a[label+'_dB'].abs().idxmax()]
            print(len(a),label,row.iloc[:16].to_dict())
    print('eight-way',sum(d.range8_dB<=.5),sum(d.screened&(d.error8_dB<=.5)))

if __name__=='__main__':run()
