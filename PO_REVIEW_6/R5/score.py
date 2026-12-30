"""Replay the mixed, whole and submitted PO comparisons from complex fields."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import vehicle as g
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_5'))
import compare as c
c.AZ,c.EL=g.AZ,g.EL

def source(key,f,n=4,suffix=''):
    with np.load(HERE/f'ref_{key}_{n}_{f}{suffix}.npz') as z:
        return {k:z[k] for k in z.files}

def mixed(key,f,n=4):
    with np.load(HERE/f'band_{key}_{n}_{f}_1_32_1_control.npz') as z:
        return {k:z[k] for k in z.files}

def run():
    frames,diag,times=[],[],[]
    for key in g.CASES:
        for j,f in enumerate([3,5]):
            ref=source(key,f)
            v,df=c.reference(key,f,loader=source)
            upper=mixed(key,f)
            lower=mixed(key,f,3)
            z={}
            for k,a in [('coupled',upper['amp'][-1]),('coarse',lower['amp'][-1]),
                       ('blocked',upper['root_zero']),('order16',upper['amp'][1])]:
                z[k]=c.record(df,v,k,a)
            for name in ('po','option'):
                with np.load(HERE/f'{key}_4_{name}.npz') as w:
                    if not j:times.append(dict(shape=key,method=name,**{k:w[k].item() for k in w.files if k!='amp'}))
                    assert int(w['triangles'])==ref['triangles']
                    z[name]=c.record(df,v,name,w['amp'][:,:,j])
            df['mesh_movement_dB']=(z['coupled']-z['coarse']).ravel()
            df['mode_movement_dB']=(z['coupled']-z['order16']).ravel()
            frames.append(df)
            for tag,pairs in [('mixed',{'Coarse':z['coarse'],'Fine':z['coupled']}),
                    ('root',{'Blocked':z['blocked'],'Connected':z['coupled']}),
                    ('tab',{'PO':z['po'],'Option':z['option']})]:
                c.chart(HERE,tag,key,f,v,pairs,.5 if tag=='mixed' else 3.)
            for n,w in [(3,lower),(4,upper)]:
                a=source(key,f,n)
                np.testing.assert_array_equal(a['root_xyz'],w['root_xyz'])
                assert w['constraint']<1e-10
                for i,h in enumerate(w['mode']):
                    diag.append(dict(shape=key,GHz=f,n=n,mode=h,relative_E_root=c.relative(w['root'][i],a['root'][0]),
                      relative_C_root=c.relative(w['root'][i],a['root'][1]),relative_E_field=c.relative(w['amp'][i],a['amp'][0]),
                      ref_root_C_E=c.relative(a['root'][1],a['root'][0]),sectors=int(a['sectors']),
                      full_tri=int(a['triangles']),band_tri=int(w['triangles']),band_rows=int(w['rows']),
                      meridian=int(w['meridian']),root_edges=len(w['root_xyz']),seam_low_mm=1000*w['seams'][1],
                      seam_high_mm=1000*w['seams'][0],**{k:w[k][i] for k in ['cpu_s','wall_s','peak_MiB','cond','body_cond','residual','sym']},
                      **{'full_'+k:a[k].item() for k in ['cpu_s','wall_s','peak_MiB']}))
    pd.DataFrame(diag).to_csv(HERE/'diagnostics.csv',index=False)
    pd.DataFrame(times).to_csv(HERE/'timing.csv',index=False)
    d=c.report(HERE,frames,['coupled','coarse','order16','blocked','po','option'],'po')
    for a in (d,d[d.screened]):
        for k in ['coupled','blocked']:
            i=a[k+'_dB'].abs().idxmax()
            print(len(a),a.loc[i,['shape','GHz','az_deg','el_deg','pol','ref_dBsm','depth_dB','range_dB',
                   'coupled_dBsm','coupled_dB','blocked_dBsm','blocked_dB','po_dBsm','po_dB','option_dBsm','option_dB']].to_dict())
if __name__=='__main__':run()
