"""Endpoint counts, one record per angle, frequency, drawing and polarization."""
from pathlib import Path
import pandas as pd
import sys

HERE=Path(__file__).resolve().parent
def panel(name,source,k):
    a=source[['shape','GHz','az_deg','el_deg','pol','depth_from_dB','screened','range_dB','ref_dBsm']].copy()
    a['method']=name
    a['abs_error']=source[k+'_dB'].abs()
    a['over3']=a.abs_error>3
    a['over_half']=a.abs_error>.5
    a['worst_error']=source[k+'_worst_dB']
    a['any_over3']=a.worst_error>3
    return a
def check(draw):
    d=[]
    for file,method in [('R1','compact'),('R5','denser')]:
        x=pd.read_csv(HERE/file/'levels.csv')
        for name,field in [('po','po'),('option','option'),('denser',method)]:
            d.append(panel(name,x,field))
    t=pd.concat(d,ignore_index=True)
    assert len(t)==3*3*2*432
    assert not t.duplicated(['shape','GHz','az_deg','el_deg','pol','method']).any()
    assert (t.screened==(t.range_dB<=.5)).all()
    w=pd.concat([t.assign(scope='all'),t[t.screened].assign(scope='screened')])
    out=[]
    for keys in [[],['shape','GHz'],['pol','el_deg'],['depth_from_dB']]:
        rows=w.groupby(['scope','method']+keys).agg(n=('screened','size'),over3=('over3','sum'),
             over_half=('over_half','sum'),any_over3=('any_over3','sum'),maximum=('abs_error','max'),
             worst_control=('worst_error','max')).reset_index()
        rows['group']='_'.join(keys) if keys else 'total'
        out.append(rows)
    result=pd.concat(out,ignore_index=True)
    path=HERE/'aggregate.csv'
    if draw:result.to_csv(path,index=False)
    pd.testing.assert_frame_equal(pd.read_csv(path),result,check_dtype=False,rtol=1.e-10,atol=1.e-10)
    print(result[result.group=='total'].iloc[:,:8].round(4).to_string(index=False))
if __name__=='__main__':check('generate' in sys.argv[1:])
