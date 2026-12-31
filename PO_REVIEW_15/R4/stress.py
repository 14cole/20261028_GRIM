"""Perturb the shared bare term, without modifying either computed fin increment."""
import numpy as np
import pandas as pd
import analyze as a

def test(v,z,draw,path):
    # GHOST is the same body for A and B. The polygon orientation is different.
    h=v['A']['option']['bare']
    np.testing.assert_allclose(h,v['B']['option']['bare'],atol=1.e-8,rtol=0.)
    np.testing.assert_allclose(v['A']['F871']['bare'],v['B']['F871']['bare'],atol=1.e-10,rtol=0.)
    report=[]
    data=z[['az_deg','el_deg','pol','region','GHz','depth_dB','depth_bin','eligible','cross',
            'same_direction','T_right','F871_change_dB','S24_change_dB']].copy()
    deltas=[]
    for grid in ['F871','S24']:
        alt={case:v[case][grid]['increment']+h for case in ['A','B']}
        values=[]
        for case in ['A','B']:
            level=grid+'_'+case+'_dBsm'
            ref=v[case][grid]['amp']
            q=alt[case]
            np.testing.assert_allclose(q-ref,h-v[case][grid]['bare'],atol=1.e-12,rtol=0.)
            data[level]=a.db(ref).ravel()
            data['alt_'+level]=a.db(q).ravel()
            data['diff_'+grid+'_'+case+'_dB']=data['alt_'+level]-data[level]
            data['T_'+case+'_dBsm']=z['T_'+case+'_dBsm']
            data['T_minus_alt_'+grid+'_'+case+'_dB']=data['T_'+case+'_dBsm']-data['alt_'+level]
            data['depth_'+grid+'_'+case+'_dB']=(a.db(ref).max(0)-a.db(ref)).ravel()
            values.append(a.db(q).ravel())
            if draw and grid=='F871':
                a.plot(path/f'{case}_stress.png',['Bare substitution','F871'],[dict(amp=q),dict(amp=ref)],
                       'amp',case+', bare substitution')
        change=values[1]-values[0]
        data['alt_'+grid+'_change_dB']=change
        data['diff_'+grid+'_change_dB']=change-data[grid+'_change_dB']
        deltas.append(change)
    data['alt_sign_reversed']=np.all(
        data.F871_change_dB.to_numpy()[None,:]*np.array(deltas)<0,axis=0)
    data['alt_sign_kept']=np.all(data.F871_change_dB.to_numpy()[None,:]*np.array(deltas)>.0,axis=0)
    data['alt_agrees']=((np.min(deltas,axis=0)>.5)|(np.max(deltas,axis=0)<-.5))&data.alt_sign_kept
    for case in ['A','B']:
        data['alt_agrees']&=abs(data['alt_F871_'+case+'_dBsm']-data['alt_S24_'+case+'_dBsm'])<=.5
    for region,g in data.groupby('region'):
        for sel in ['all','eligible','cross']:
            d=g if sel=='all' else g[g[sel]]
            row=dict(region=region,selection=sel,n=len(d),alt_kept=d.alt_sign_kept.sum(),
                alt_reversed=d.alt_sign_reversed.sum(),alt_qualified=d.alt_agrees.sum(),
                same_qualified=(d.alt_agrees&d.same_direction).sum(),
                same_qualified_wrong=(d.alt_agrees&d.same_direction&~d.T_right).sum())
            for key in ['A','B','change']:
                q=abs(d['diff_F871_'+key+'_dB'])
                row[key+'_over3']=(q>3).sum()
                row[key+'_max']=q.max()
            for case in ['A','B']:
                q=abs(d['T_minus_alt_F871_'+case+'_dB'])
                row['T_vs_alt_'+case+'_over3']=(q>3).sum()
                row['T_vs_alt_'+case+'_max']=q.max()
            report.append(row)
    return data,pd.DataFrame(report)
