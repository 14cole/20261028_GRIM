"""Rebuild the R6 ranks directly from R2, R4 and R5 complex amplitude archives."""
import sys
from levels19 import *
import changes19,screen19,choices19

def integrity(p,flags):
    """Verify sign, magnitude and screens independently from stored scalar columns."""
    for col in ['D_dBsm','X_dBsm','change_dB','ordinary_error_dB','fit_error_dB']:
        v=p[col].to_numpy().reshape(-1,4,108)
        equal(v,np.broadcast_to(v[:,:1],v.shape))
    close(p.change_dB,p.X_dBsm-p.D_dBsm)
    for pre,name in [('ordinary_','b'),('fit_','fit_b')]:
        expected=p[name+'_X_dBsm']-p[name+'_D_dBsm']
        close(p[pre+'error_dB'],p.change_dB-expected)
        equal(p[pre+'right'],np.sign(expected)*np.sign(p.change_dB)==1)
        equal(p[pre+'over3'],abs(p.change_dB-expected)>LIMIT)
    for scope,models in screen19.GROUPS.items():
        q=pd.concat([p[(p.method==k)&(p.variant==v)] for k,v in models])
        g=q.groupby(PAIRKEY+KEY,sort=False)
        t=flags[flags.scope==scope]
        equal(g.size().to_numpy(),t.trial_count)
        equal(g.size().index.to_numpy(),t.set_index(PAIRKEY+KEY).index.to_numpy())
        agree=(g.change_dB.min()>TOL)|(g.change_dB.max()<-TOL)
        equal(agree,t.same)
        close_D=g.D_dBsm.max()-g.D_dBsm.min()<=TOL
        close_X=g.X_dBsm.max()-g.X_dBsm.min()<=TOL
        equal(agree&close_D&close_X,t.same_close)
        equal((g.X_dBsm.min()-g.D_dBsm.max()>TOL)|(g.X_dBsm.max()-g.D_dBsm.min()<-TOL),
              t.cross_signal)
        equal(g.ordinary_right.all(),t.ordinary_right)
        equal(g.ordinary_over3.any(),t.ordinary_miss)
        equal(g.all16_wrong.all().to_numpy()&t.same&t.ref_same_sign,t.all16_opposed&t.same)

def tables(folder):
    ref,levels,trial=load(folder)
    d=changes19.pairs(ref,trial)
    flags=screen19.scores(d)
    integrity(d,flags)
    out={'paired.csv.gz':d,'joint.csv.gz':flags}
    coverage=ref.groupby(PAIRKEY,sort=False)
    h=coverage[MASK+['ref_same_sign','ref_signal']].sum()
    h['n']=coverage.size()
    out['coverage.csv']=h.reset_index()
    for name,cols in [('summary',[]),('cuts',['el_deg','pol']),('region',['region']),
                      ('depth',['depth_bin']),('size',['size_bin'])]:
        out[name+'.csv']=changes19.totals(d,cols)
    out['joint_counts.csv']=screen19.counts(flags)
    out['choices.csv.gz'],out['choice_counts.csv']=choices19.choices(levels,trial)
    out['choice_agreement.csv']=choices19.agreement(out['choices.csv.gz'])
    return out

def run(folder,make):
    data=tables(folder)
    data['timing.csv']=shared_cost(folder.parent)
    for name,d in data.items():
        assert len(d)>0 and np.isfinite(d.select_dtypes(include=np.number)).all().all(),name
        if make:
            d.to_csv(folder/name,index=False,compression=(
                dict(method='gzip',mtime=1) if name.endswith('.gz') else None))
        pd.testing.assert_frame_equal(pd.read_csv(folder/name),d.reset_index(drop=True),
                                     check_dtype=False,check_exact=False,rtol=1.e-9,atol=1.e-9)
    if make:
        from cuts19 import cuts
        cuts(folder,data['paired.csv.gz'])
    print('Verified',len(data['paired.csv.gz']),'signed changes with all 16 reference combinations,',
          len(data['joint.csv.gz']),'agreement decisions and',
          len(data['choices.csv.gz']),'four-design choices with 256 control combinations.')

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['generate'])
    run(HERE,sys.argv[1:]==['generate'])
