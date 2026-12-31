"""Extra center diagnostic. W1 decisions under four reference choices."""
import numpy as np
import pandas as pd

def sensitivity(here):
    keys=['az_deg','el_deg','pol']
    fields=['Q16','fit16','Q24','fit24']
    frames=[]
    for i in [4,5]:
        v=pd.read_csv(here.parent/f'R{i}/center_refinement.csv.gz')
        v=v[v.method.isin(['T12','G12'])].reset_index(drop=True)
        assert len(v)==2*6*432
        base=v[(v.method=='T12')&(v.variant=='W1')].reset_index(drop=True)
        x=base[keys+['case','GHz','depth_dB','bin_dB','four_range_dB','four_close']+
            [k+'_dBsm' for k in fields]].copy()
        refs=x[[k+'_dBsm' for k in fields]].values
        assert len(x)==432
        levels={}
        for (k,w),a in v.groupby(['method','variant']):
            a=a.reset_index(drop=True)
            pd.testing.assert_frame_equal(a[keys],base[keys])
            np.testing.assert_array_equal(a[[k+'_dBsm' for k in fields]],refs)
            y=a.level_dBsm.to_numpy()
            x[k+'_'+w+'_dBsm']=y
            levels[k,w]=y
        u=np.stack([levels[k,'W1'] for k in ('T12','G12')],axis=1)
        x['basis_span_dB']=np.ptp(u,axis=1)
        x['weight_span_dB']=np.ptp(np.stack([y for (k,v),y in levels.items()
            if v in ('W1','weak','strong')]),axis=0)
        x['all_span_dB']=np.ptp(np.stack([y for (k,v),y in levels.items() if v!='plain']),axis=0)
        assert (x.all_span_dB>=x.weight_span_dB).all() and (x.weight_span_dB>=x.basis_span_dB).all()
        # Same decisions for all three screens. Only the input spreads vary.
        errors=np.abs(u[:,:,None]-refs[:,None,:])
        x['worst_W1_dB']=np.max(errors,axis=(1,2))
        x['any_miss']=x.worst_W1_dB>3.
        x['one_trial_misses_all']=(errors>3.).all(axis=2).any(axis=1)
        x['both_miss_all']=(errors>3.).all(axis=(1,2))
        x['Q16_miss']=(errors[:,:,0]>3.).any(axis=1)
        for tag in ('basis','weight','all'):
            h=x[tag+'_span_dB']>.5
            x[tag+'_flag']=h
            x[tag+'_hit']=h&x.any_miss
            x[tag+'_false']=h&~x.any_miss
            x[tag+'_quiet_miss']=~h&x.any_miss
            x[tag+'_quiet_close_miss']=~h&x.any_miss&x.four_close
            x[tag+'_quiet_pass']=~h&~x.any_miss
            assert (x[tag+'_hit']|x[tag+'_false']|x[tag+'_quiet_miss']|x[tag+'_quiet_pass']).all()
        frames.append(x)
    x=pd.concat(frames,ignore_index=True)
    counts={k:(k,'sum') for k in x.select_dtypes('bool').columns}
    return {'center_agreement.csv.gz':x,**{
        'agreement'+k+'.csv':x.groupby(['case']+by,sort=False).agg(n=('pol','size'),**counts).reset_index()
        for k,by in [('',[]),('_depth',['bin_dB']),('_cuts',['el_deg','pol'])]}}
