"""Verify the two independent control sets without a compiler or GRIM."""
from pathlib import Path
import pandas as pd
import numpy as np
D=Path(__file__).resolve().parent
def check():
    for rule in ['audit','graded']:
        x=pd.read_csv(D/(rule+'_levels.csv'))
        t=pd.read_csv(D/(rule+'_summary.csv'))
        assert len(x)==864 and len(t)==8 and np.isfinite(x.delta_dB).all()
        np.testing.assert_allclose(x.whole_dBsm-x.ref_dBsm,x.delta_dB,atol=2e-12)
        assert np.max(abs(x.trunc_dB))<1e-11
        for a in t.itertuples():
            d=x[(x.GHz==a.GHz)&(x.n==a.n)&(x.control==a.control)]
            assert len(d)==a.samples==108
            peak=d.groupby(['el_deg','pol']).ref_dBsm.transform('max')
            np.testing.assert_allclose(peak-d.ref_dBsm,d.depth_dB,atol=2e-12)
            assert a.residual<1e-9 and abs(abs(d.delta_dB).max()-a.max_dB)<1e-10
            if a.control=='dense':assert a.max_dB<1e-8 and a.relative<1e-9
            if a.n==48:assert a.max_dB<.025 and a.relative<.01
    d=pd.read_csv(D/'audit_depth.csv')
    assert d.nlooks.sum()==1728 and d.over3.sum()==0
    print('R1 controls verified both quadrature rules, 1,728 signed samples and the analytic sphere series truncation.')
if __name__=='__main__':check()
