"""Report primary and finer endpoint counts without double counting the 5 GHz rechecks."""
import pandas as pd
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
rows=[]
for scope in ['primary','fine5']:
    source=[]
    for case in ['R1','R4']:
        base=pd.read_csv(HERE/case/'levels.csv')
        if scope=='fine5':
            fine=pd.read_csv(HERE/case/'refined/levels.csv')
            assert fine[fine.prior_screen].screened.all()
            source.extend([base[base.GHz==3],fine])
        else:
            source.append(base)
    joint=pd.concat(source,ignore_index=True)
    assert len(joint)==1728
    for f,x in [('3+5',joint),('3',joint[joint.GHz==3]),('5',joint[joint.GHz==5])]:
        for method in ['po','option','reduced','coupled']:
            a=abs(x[method+'_dB'])
            valid=x.screened
            rows.append(dict(scope=scope,frequency=f,method=method,total=len(x),screened=valid.sum(),
                all_over3=(a>3).sum(),over3=(a[valid]>3).sum(),over_half=(a[valid]>.5).sum(),
                over3_any=(x.loc[valid,method+'_worst_dB']>3).sum(),
                over3_every=(x.loc[valid,method+'_best_dB']>3).sum()))
frame=pd.DataFrame(rows)
path=HERE/'aggregate.csv'
if 'generate' in sys.argv[1:]:frame.to_csv(path,index=False)
pd.testing.assert_frame_equal(pd.read_csv(path),frame)
print('Verified primary and fine-screen totals without double counting.')
