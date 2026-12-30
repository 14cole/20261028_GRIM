"""Check the archived solver outputs, ray identities, complex terms and all scores."""
from pathlib import Path
import pandas as pd
from cases import *

HERE=Path(__file__).resolve().parent
PREV=HERE.parents[1]/'PO_REVIEW_6/R5'
def rows(name):return pd.read_csv(HERE/(name+'.csv'))
def db(x):return 10*np.log10(4*np.pi*abs(x)**2)
def equal(x,y,tol=1e-8):
    np.testing.assert_allclose(np.ravel(x),np.ravel(y),rtol=0,atol=tol)

def symmetry(prefix):
    d=rows(prefix+'levels')
    families=METHODS if not prefix else METHODS[:4]
    tests=ACTIONS[1:] if not prefix else ['mirror']
    assert len(d)==(14112 if not prefix else 1248)
    assert not d.duplicated(['case','method','test','az_deg','GHz','pol']).any()
    for method in families:
        with np.load(HERE/f'{prefix}{method}.npz') as z:
            for i in (DEV if prefix else jobs(method)):
                x=z[f'{i}_base']
                for tag in tests:
                    selected=d[(d.case==i)&(d.method==method)&(d.test==tag)]
                    y=z[f'{i}_{tag}']
                    equal(selected.ref_dBsm,db(x))
                    equal(selected.level_dBsm,db(y))
                    equal(selected.delta_dB,db(y)-db(x))
                    equal(selected.field_shift_m,abs(y-x))
                    equal(selected.depth_dB,db(x).max(0)-db(x))
                    equal(selected.miss,abs(db(y)-db(x))>3)
    stats=rows(prefix+'totals')
    for s in stats.itertuples():
        q=d[(d.method==s.method)&(d.test==s.test)]
        assert s.over3==q.miss.sum() and s.n==len(q)
        assert s.stock_gain==q.stock_gain.sum() and s.stock_loss==q.stock_loss.sum()
    if not prefix:
        assert (d[d.method=='combined'].abs_dB<3).all()
    print('Checked',len(d),'sweep' if prefix else 'original grid','comparisons.')

def trace():
    foot=rows('footprints')
    check=rows('conservation')
    details=rows('different_splits')
    saved=rows('decisions')
    assert len(details)==72
    assert saved[saved.method=='combined'].different.sum()==0
    assert saved[saved.method=='quartered'].different.sum()==72
    assert details.groupby('case').size().to_dict()=={1043:44,1057:28}
    assert details.gap_m.max()<1e-11
    assert details.bend_change.sum()==36 and details.fan_change.sum()==36
    assert not (details.split_base==details.split_mirror).any()
    k=2*np.pi*5e9/299792458.
    events=pd.read_csv(HERE/'rays.csv.gz')
    for label,d in events.groupby('method'):
        indices='uvw' if label=='combined' else 'uv'
        fan=d[['fan_'+j for j in indices]].max(axis=1)
        equal(d.split,((k>d.bend_limit)|(fan>.5))&(d.halves<3))
    for rec in check.itertuples():
        a=foot[(foot.method==rec.method)&(foot.case==rec.case)]
        both=(a.base_piece>=0)&(a.mirror_piece>=0)
        v=[]
        for label in ['base','mirror']:
            z=a[rec.pol+'_'+label+'_re_m']+1j*a[rec.pol+'_'+label+'_im_m']
            equal(z.sum(),getattr(rec,label+'_re_m')+1j*getattr(rec,label+'_im_m'),1e-12)
            v.append(z)
        diff=v[1]-v[0]
        equal(abs(diff.sum()),rec.shift_m,1e-12)
        equal(abs(diff[both].sum()),rec.matched_shift_m,1e-12)
        equal(abs(diff[~both].sum()),rec.unmatched_shift_m,1e-12)
        with np.load(HERE/f'{rec.method}.npz') as q:
            az=np.flatnonzero(AZ==rec.az_deg)[0]
            pol=int(rec.pol=='HH')
            total=(q[f'{rec.case}_mirror']-q[f'{rec.case}_base'])[az,1,pol]
            equal(diff.sum(),total,1e-11)
    j=rows('junction')
    sel=j[j.piece_before_refinement.isin((4207,3903))]
    assert sel[sel.method=='quartered'].refine.tolist()==[0,1]
    assert sel[sel.method=='combined'].refine.tolist()==[1,1]
    with np.load(HERE/'residual.npz') as q,np.load(HERE/'combined.npz') as z:
        for key in q.files:
            equal(q[key][0],z[key],1e-12)
            equal(q[key][0],q[key][1:].sum(0),1e-12)
        for (i,op),d in rows('residual').groupby(['case','test']):
            changes=q[f'{i}_{op}']-q[f'{i}_base']
            for j,k in enumerate(['full','surface','edge','later']):
                equal(abs(changes[j]),d[k+'_shift_m'],1e-12)
        for (i,op),r in rows('edge_groups').groupby(['case','test']):
            recorded=(r.after_re-r.base_re+1j*(r.after_im-r.base_im)).sum()
            k=np.flatnonzero(AZ==r.az_deg.iloc[0])[0]
            expected=(q[f'{i}_{op}']-q[f'{i}_base'])[2,k,0,1]
            equal(recorded,expected,1e-12)
        for (i,probe),d in rows('edge_probes').groupby(['case','probe']):
            ref=d.loc[d.test=='base','level_dBsm'].item()
            for t in d.itertuples():
                k=np.flatnonzero(AZ==t.az_deg)[0]
                full,surface,edge,later=q[f'{i}_{t.test}'][:,k,0,1]
                recorded=t.edge_re_m+1j*t.edge_im_m
                if probe=='as_built':equal(recorded,edge,1e-12)
                equal(db(recorded+surface+later),t.level_dBsm)
                equal(t.level_dBsm-ref,t.delta_dB)
    print('Checked split decisions and complex field conservation on both ray traces.')

def scale():
    d=rows('reference/levels')
    assert len(d)==1728 and d.screened.sum()==1091
    for key in ('quad','offset'):
        for j,f in enumerate([3,5]):
            frame=d[(d['shape']==key)&(d.GHz==f)]
            r=[]
            for n,tag in [(4,''),(3,''),(3,'_flip')]:
                with np.load(PREV/f'ref_{key}_{n}_{f}{tag}.npz') as z:r.extend(db(z['amp']))
            equal(frame.ref_dBsm,r[0])
            equal(frame.range_dB,np.ptp(r,axis=0))
            equal(frame.screened,np.ptp(r,axis=0)<=.5)
            for method in ('stock','local','combined'):
                with np.load(HERE/f'scale_{key}_{method}.npz') as z:
                    levels=db(z['amp'][:,:,j])
                    equal(frame[method+'_dBsm'],levels)
                    equal(frame[method+'_dB'],levels-r[0])
    print('Checked 1,728 nominal whole-body comparisons per method.')

if __name__=='__main__':
    symmetry('')
    symmetry('sweep_')
    trace()
    scale()
