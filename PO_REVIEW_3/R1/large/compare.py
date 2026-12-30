"""Compare all levels on the scaled example. Keep EFIE-only tests separate."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from validate import db
HERE=Path(__file__).resolve().parent

def compare(f):
    po=db(np.load(HERE.parents[2]/f'PO_REVIEW_2/R4/PO_{f}.npy'))
    assert po.shape==(72,2,2)
    grid=pd.MultiIndex.from_product([np.arange(0,360,5),[0.,15.],['VV','HH']],
            names=['az_deg','el_deg','pol'])
    df=grid.to_frame(index=False).assign(GHz=f,po=po.ravel())
    costs=[]
    by={}
    pitches=[21,15] if f==10 else [21,15,11]
    for eq,cuts in [('EFIE',pitches),('CFIE',pitches[1:] if f in (3,5) else [])]:
        for step in cuts:
            key=f'{eq}_{step}'
            name=('cf_' if eq=='CFIE' else '')+f'{step}_{f}.npz'
            with np.load(HERE/name) as z:
                az,el=z['az'],z['el']
                assert np.array_equal(az,np.arange(0,360,5)) and np.array_equal(el,[0,15])
                a=db(z['amp'][...,:2])
                assert np.isfinite(a).all()
                by[key]=a
                df[key]=a.ravel()
                l=z['edge_mm']
                costs.append(dict(GHz=f,equation=eq,spacing_mm=step,triangles=int(z['triangles']),
                    unknowns=int(z['unknowns']),workers=int(z['workers']),edge_p50_mm=l[0],edge_p90_mm=l[1],
                    edge_max_mm=l[2],p50_lambda=l[0]*f/299.792458,max_lambda=l[2]*f/299.792458,
                    smallest_rcond=min(z['rcond']),sector_MiB=float(z['packed_bytes'])/2**20,
                    formation_s=float(z['formation_s']),total_s=float(z['elapsed_s']),
                    peak_MiB=float(z['peak_MiB']),disk_backed=bool(z.get('disk_backed',False))))
    ref=by[f'EFIE_{pitches[-1]}']
    prior=by[f'EFIE_{pitches[-2]}']
    screen_keys=['EFIE_15','EFIE_11','CFIE_15','CFIE_11'] if f in (3,5) else list(by)
    screen_values=np.array([by[key] for key in screen_keys])
    spread=np.ptp(screen_values,axis=0)
    df['reference_dBsm']=ref.ravel()
    df['depth_dB']=(ref.max(axis=0)-ref).ravel()
    df['delta_dB']=(po-ref).ravel()
    df['last_EFIE_change_dB']=(ref-prior).ravel()
    df['range_dB']=spread.ravel()
    df['all_range_dB']=np.ptp(list(by.values()),axis=0).ravel()
    df['within_half']=df.range_dB<=.5
    df['over_3']=abs(df.delta_dB)>3
    df['outside_all_3']=((po>screen_values.max(axis=0)+3)|(po<screen_values.min(axis=0)-3)).ravel()
    df['inside_all_3']=(np.max(abs(po-screen_values),axis=0)<=3).ravel()
    df['depth_from_dB']=(df.depth_dB//10).astype(int)*10
    df.to_csv(HERE/f'levels_{f}.csv',index=False)
    costs=pd.DataFrame(costs)
    costs.to_csv(HERE/f'cost_{f}.csv',index=False)
    def summary(keys):
        return df.groupby(keys).agg(n=('pol','size'),over_3=('over_3','sum'),
          over_3_for_entire_range=('outside_all_3','sum'),within_3_for_entire_range=('inside_all_3','sum'),
          range_max=('range_dB','max'),largest_abs_difference=('delta_dB',lambda x:x.abs().max()))
    summary(['within_half','pol','depth_from_dB']).to_csv(HERE/f'depth_{f}.csv')
    summary(['within_half','pol','el_deg']).to_csv(HERE/f'cuts_{f}.csv')
    print(costs.to_string(index=False))
    print('Last two EFIE p50 p90 max, n within 0.5',np.percentile(abs(ref-prior),[50,90,100]),(abs(ref-prior)<=.5).sum())
    print('Range p50 p90 max',np.percentile(spread,[50,90,100]),'all pass',sum(df.all_range_dB<=.5))
    print(summary(['within_half','pol']).to_string())
    print(summary(['within_half','depth_from_dB']).to_string())
    q=df[df.within_half&df.over_3]
    if len(q):print(q.nsmallest(1,'depth_dB').to_string(index=False))
    print(df.nlargest(1,'range_dB').to_string(index=False))
    fig,axes=plt.subplots(4,2,sharex=True,layout='constrained',figsize=(14,10))
    for i,j in np.ndindex(2,2):
        top,bot=axes[2*i:2*i+2,j]
        top.set_title(f"{f} GHz · {int(el[i])}° elevation · {('VV','HH')[j]}")
        k=slice(None),i,j
        for (key,a),col in zip(by.items(),['#9198a0','#177a96','#002c57','#93b269','#377046']):
            top.plot(az,a[k],lw=1.15,color=col,label=key.replace('_',' ')+' mm')
        top.plot(az,po[k],color='#b44a21',lw=1.3,label='PO')
        delta=po-ref
        bot.plot(az,delta[k],color='#b44a21',lw=1.4,label='PO − finest EFIE')
        keep=spread[k]<=.5
        bot.scatter(az[keep],delta[k][keep],color='#002c57',s=20,zorder=5,
                    label=('Both equations' if f in (3,5) else 'EFIE only')+' ≤0.5 dB range')
        bot.axhspan(-3,3,color='#d7eae4',zorder=-1)
        for ax in [top,bot]:
            ax.grid(alpha=.22)
            ax.set_xticks(range(0,361,60))
        if not j:
            top.set_ylabel('RCS (dBsm)')
            bot.set_ylabel('Difference (dB)')
        if i:bot.set_xlabel('Azimuth (degrees)')
    top_h,top_l=axes[0,0].get_legend_handles_labels()
    bot_h,bot_l=axes[1,0].get_legend_handles_labels()
    fig.legend(top_h+bot_h,top_l+bot_l,ncol=4,fontsize=9,loc='outside upper center',frameon=False)
    fig.savefig(HERE/f'cuts_{f}.png',dpi=125)
    plt.close(fig)

if __name__=='__main__':
    for f in sys.argv[1:]:compare(int(f))
