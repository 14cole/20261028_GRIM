"""Separate a wrong complex design difference from interference with the mean field."""
import numpy as np
import pandas as pd
from classify import KEY,TAB,REF

def decompose(v,z,a):
    # Use the same phase origin and co-polar basis as in the bare-field check.
    def pair(k):
        x,y=(v[c][k]['amp'] for c in 'AB')
        return (x+y)/2,y-x
    def restore(m,d):
        x,y=m-d/2,m+d/2
        np.testing.assert_allclose(2*(d*m.conj()).real,abs(y)**2-abs(x)**2,rtol=1.e-11,atol=1.e-13)
        change=a.db(y)-a.db(x)
        np.testing.assert_array_equal(np.sign(change),np.sign((d*m.conj()).real))
        return a.db(x).ravel(),a.db(y).ravel(),change.ravel()
    rows=[]
    for k in TAB:
        m,d=pair(k)
        for ref in REF:
            center,delta=pair(ref)
            q=z[KEY+['GHz','region','A_depth_dB','depth_dB','depth_bin','all','eligible','cross',
                     'four_eligible','four_stable','four_cross','same_wrong','close_levels','close_change']].copy()
            q['method']=k
            q['control']=ref
            for label,f in [('mean',center),('difference',delta),('tab_mean',m),('tab_difference',d)]:
                q[label+'_real_m']=f.ravel().real
                q[label+'_imag_m']=f.ravel().imag
            for label,u,w in [('ref',center,delta),('tab',m,d),('replace_mean',m,delta),('replace_difference',center,d)]:
                x,y,change=restore(u,w)
                q[label+'_A_dBsm']=x
                q[label+'_B_dBsm']=y
                q[label+'_change_dB']=change
                if label=='ref':
                    np.testing.assert_allclose(change,z[ref+'_change_dB'],rtol=0,atol=1.e-9)
                else:
                    q[label+'_A_error_dB']=x-q.ref_A_dBsm
                    q[label+'_B_error_dB']=y-q.ref_B_dBsm
                    q[label+'_change_error_dB']=change-q.ref_change_dB
                    q[label+'_right']=change*q.ref_change_dB>0
            np.testing.assert_allclose(q.tab_change_dB,z[k+'_change_dB'],rtol=0,atol=1.e-9)
            only_m=~q.replace_mean_right
            only_d=~q.replace_difference_right
            q['category']=np.select([q.tab_right,only_m&only_d,only_m,only_d],
                                    ['right','either','mean','difference'],default='joint')
            rows.append(q)
    result=pd.concat(rows,ignore_index=True)
    result['agrees_four']=result.groupby(KEY+['method']).category.transform('nunique')==1
    assert len(result)==len(z)*len(TAB)*len(REF)
    return result

def counts(t,by):
    cols=by+['method','control']
    rows=[]
    for key,g in t.groupby(cols,sort=False):
        for select in ['all','eligible','cross','four_eligible','four_stable','four_cross']:
            u=g[g[select]]
            x=dict(zip(cols,key))
            x.update(selection=select,n=len(u),wrong=(~u.tab_right).sum(),agrees_four=u.agrees_four.sum())
            for label in ['right','difference','mean','either','joint']:
                f=u.category==label
                x[label]=f.sum()
                x[label+'_agrees_four']=(f&u.agrees_four).sum()
                x[label+'_both_wrong']=(f&u.same_wrong).sum()
            assert x['wrong']==x['difference']+x['mean']+x['either']+x['joint']
            for label in ('tab','replace_mean','replace_difference'):
                for c in ('A','B','change'):
                    x[label+'_'+c+'_over3']=(u[label+'_'+c+'_error_dB'].abs()>3).sum()
            rows.append(x)
    return pd.DataFrame(rows)
