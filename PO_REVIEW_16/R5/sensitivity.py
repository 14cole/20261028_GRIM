"""Hold the accepted directions fixed while moving the numerical comparison."""
import pandas as pd
import numpy as np

def sensitivity(pairs):
    rows=[]
    for method,a in pairs.groupby('method',sort=False):
        for flag in ['eligible','four_eligible','four_stable','four_cross']:
            for region in ['both','oblique','broadside']:
                t=a[a[flag]]
                if region!='both':t=t[t.region==region]
                b=t.change_dB
                for k in ['F871','S24','fit16','fit24']:
                    r=t[k+'_change_dB']
                    y=b-r
                    miss=y.abs()>3
                    rows.append(dict(method=method,selection=flag,region=region,reference=k,n=len(t),
                        right=(b*r>0).sum(),over3=miss.sum(),over_half=(y.abs()>.5).sum(),
                        max_dB=y.abs().max(),median_dB=y.abs().median(),
                        gain=(~miss&t.over3).sum(),loss=(miss&~t.over3).sum(),
                        weak_prediction=(b.abs()<=.5).sum(),weak_reference=(r.abs()<=.5).sum(),
                        all_pairs_pass=(np.maximum(abs(b-t.four_low_dB),abs(b-t.four_high_dB))<=3).sum()))
    return pd.DataFrame(rows)
