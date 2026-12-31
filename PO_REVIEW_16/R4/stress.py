"""Perturb only the common bare field in the two unweighted reference grids."""
import numpy as np
import pandas as pd
from candidate import HERE
from classify import KEY,PLAIN,TAB

def perturb(v,z,a,draw):
    # One shared value prevents any effect due solely to different axially
    # symmetric hull extractions. No change is made to the fin increments.
    bare=v['A']['option']['bare']
    np.testing.assert_allclose(bare,v['B']['option']['bare'],atol=1.e-8,rtol=0)
    np.testing.assert_allclose(v['A']['F871']['bare'],v['B']['F871']['bare'],atol=1.e-10,rtol=0)
    table=z[KEY+['GHz','region','A_depth_dB','depth_dB','depth_bin','all','eligible','cross','four_cross',
                 'same_direction','large','close_change','close_levels','six_signs','same_wrong']].copy()
    for grid in PLAIN:
        for c in 'AB':
            db=grid+'_'+c+'_dBsm'
            h=v[c][grid]
            alt=h['increment']+bare
            np.testing.assert_allclose(alt-h['amp'],bare-h['bare'],atol=1.e-12,rtol=0)
            table[db]=z[db]
            table['alt_'+db]=a.db(alt).ravel()
            table['diff_'+grid+'_'+c+'_dB']=table['alt_'+db]-table[db]
            for k in TAB:
                table[k+'_'+c+'_dBsm']=z[k+'_'+c+'_dBsm']
                table[k+'_minus_alt_'+grid+'_'+c+'_dB']=table[k+'_'+c+'_dBsm']-table['alt_'+db]
            if draw and grid=='F871':
                a.plot(HERE/(c+'_stress.png'),['Bare substitution','F871'],[dict(amp=alt),h],
                       'amp',c+', bare substitution')
        key=grid+'_change_dB'
        table[key]=z[key]
        table['alt_'+key]=table['alt_'+grid+'_B_dBsm']-table['alt_'+grid+'_A_dBsm']
        table['diff_'+key]=table['alt_'+key]-table[key]
        for k in TAB:
            table[k+'_change_dB']=z[k+'_change_dB']
            table[k+'_minus_alt_'+key]=table[k+'_change_dB']-table['alt_'+key]
    d=table[['alt_'+g+'_change_dB' for g in PLAIN]].to_numpy()
    table['alt_sign_kept']=np.all(d*table.F871_change_dB.to_numpy()[:,None]>0,axis=1)
    table['alt_sign_reversed']=np.all(d*table.F871_change_dB.to_numpy()[:,None]<0,axis=1)
    table['alt_eligible']=(d.min(axis=1)>.5)|(d.max(axis=1)<-.5)
    for c in 'AB':
        table['alt_eligible']&=abs(table['alt_F871_'+c+'_dBsm']-table['alt_S24_'+c+'_dBsm'])<=.5
    table['alt_agrees']=table.alt_eligible&table.alt_sign_kept
    for k in TAB:
        table[k+'_alt_right']=table[k+'_change_dB']*table.alt_F871_change_dB>0
    return table

def groups(t,by):
    rows=[]
    for key,sub in t.groupby(by,sort=False):
        for sel in ['all','eligible','cross','four_cross']:
            g=sub[sub[sel]]
            row=dict(zip(by,key if isinstance(key,tuple) else (key,)))
            row.update(selection=sel,n=len(g),alt_kept=g.alt_sign_kept.sum(),alt_reversed=g.alt_sign_reversed.sum(),
                       alt_still_eligible=g.alt_eligible.sum(),alt_qualified=g.alt_agrees.sum(),
                       same_qualified=(g.same_direction&g.alt_agrees).sum(),wrong_qualified=(g.same_wrong&g.alt_agrees).sum())
            for k in ['A','B','change']:
                u=abs(g['diff_F871_'+k+'_dB'])
                row[k+'_over3']=(u>3).sum()
                row[k+'_max_dB']=u.max()
                for method in TAB:
                    row[method+'_over3_'+k]=(abs(g[method+'_minus_alt_F871_'+k+'_dB'])>3).sum()
            for k in TAB:
                row[k+'_alt_right']=g[k+'_alt_right'].sum()
            rows.append(row)
    return pd.DataFrame(rows)
