"""Tabulate R1 versus R1 + per-rung visibility checks and draw both polarizations."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT=Path(__file__).resolve().parent/'evidence'
keys=['case','GHz','az_deg','el_deg','pol']
data={m:pd.read_csv(OUT/f'{m}.csv') for m in ('cutoff','combined')}
labels={'cutoff':'Cutoff only','combined':'Both patches'}
assert data['combined'][keys].equals(data['cutoff'][keys])
assert np.max(abs(data['combined'].base_dBsm-data['cutoff'].base_dBsm))<1e-8
df = pd.concat([d.assign(mode=m) for m,d in data.items()],ignore_index=True)
df['depth_from_dB']=10*(df.depth_dB//10).astype(int)
df['tight']=df.delta_dB.abs()>1e-6
df['miss']=df.delta_dB.abs()>3
df['absolute']=df.delta_dB.abs()
for name,by in [('summary',['case','pol']),('depth',['depth_from_dB','pol']),('cuts',['case','el_deg','pol'])]:
    a=df.groupby(['mode',*by]).agg(n=('miss','size'),over3=('miss','sum'),over_1e6th=('tight','sum'),
                                  max_abs_dB=('absolute','max')).reset_index()
    a.to_csv(OUT/f'{name}.csv',index=False)
    if name=='summary': print(a)
timing=df.drop_duplicates(['mode','case','el_deg']).groupby('mode').agg(
    cpu_s=('cpu_s','sum'),wall_s=('wall_s','sum'),peak_MiB=('peak_MiB','max'))
print(timing)
timing.to_csv(OUT/'timing.csv')
for label,d in data.items():
    other=d[d.case.str.startswith('hold')]
    print(label,'held out',len(other),int((other.delta_dB.abs()>1e-6).sum()),
          other.loc[other.delta_dB.abs().idxmax()].to_list())
    print(label,'all',len(d),int((d.delta_dB.abs()>1e-6).sum()),d.delta_dB.abs().max())
old=pd.read_csv(OUT.parents[1]/'R1/evidence/candidate_levels.csv')
new=pd.read_csv(OUT/'previous.csv')
assert old[keys].equals(new[keys])
print('prior tests',len(new),new.delta_dB.abs().max(),'change to standalone',abs(old.base_dBsm-new.base_dBsm).max())
assert max(new.delta_dB.abs().max(),data['combined'].delta_dB.abs().max())<1e-6

fig,axes=plt.subplots(4,4,figsize=(16,10),sharex=True)
for col,case in enumerate(('blocked','hold0','hold1','hold2')):
    group=data['cutoff'].query('case==@case')
    el=group.loc[group.delta_dB.abs().idxmax()].el_deg
    axes[0,col].set_title(f'{case}   ·   3.4 GHz   ·   {int(el)}°',fontsize=11,fontweight='bold')
    for line,pol in enumerate(('VV','HH')):
        high,low=axes[2*line:2*line+2,col]
        base=group.query('el_deg==@el and pol==@pol')
        high.plot(base.az_deg,base.base_dBsm,label='Alone',lw=2.8,color='#273341')
        for (mode,d),color,style in zip(data.items(),['#c65813','#007781'],['--',':']):
            cut=d.query('case==@case and el_deg==@el and pol==@pol')
            high.plot(cut.az_deg,cut.batch_dBsm,label=labels[mode]+' batch',color=color,ls=style,lw=1.9)
            low.plot(cut.az_deg,cut.delta_dB,color=color,ls=style,lw=1.9)
        for ax in high,low:
            ax.set_xticks(np.arange(0,361,60))
            ax.set_xlim(0,360)
            ax.grid(alpha=.18)
            ax.spines[['right','top']].set_visible(False)
        if not col:
            high.set_ylabel(pol+'  (dBsm)')
            low.set_ylabel('Change  (dB)')
        if line:low.set_xlabel('Azimuth (degrees)')
fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=3,frameon=False)
fig.tight_layout(rect=(0,0,1,.952))
fig.savefig(OUT/'cuts.png',dpi=130)

mixed=pd.read_csv(OUT/'mixed.csv')
mixed['depth_from_dB']=10*(mixed.depth_dB//10).astype(int)
mixed['tight']=mixed.delta_dB.abs()>1e-6
mixed['miss']=mixed.delta_dB.abs()>3
mixed['absolute']=mixed.delta_dB.abs()
mixed.groupby(['case','pol','depth_from_dB']).agg(n=('miss','size'),over3=('miss','sum'),
    over_1e6th=('tight','sum'),max_abs_dB=('absolute','max')).to_csv(OUT/'mixed_depth.csv')
print(mixed.groupby('case').agg(n=('miss','size'),over3=('miss','sum'),over_1e6th=('tight','sum'),
                                max_abs_dB=('absolute','max')))
print(mixed.loc[mixed.absolute.idxmax()].to_list())
fig,axes=plt.subplots(4,3,figsize=(13,9),sharex=True)
for col,el in enumerate((8,28,50)):
    axes[0,col].set_title(f'Blocked   ·   4 GHz   ·   {el}°',fontweight='bold')
    for line,pol in enumerate(('VV','HH')):
        high,low=axes[2*line:2*line+2,col]
        cut=mixed.query("case=='blocked' and el_deg==@el and pol==@pol")
        high.plot(cut.az_deg,cut.base_dBsm,label='Cutoff only',color='#273341',lw=2.4)
        high.plot(cut.az_deg,cut.combined_dBsm,label='Both patches',color='#c65813',lw=1.6,ls='--')
        low.plot(cut.az_deg,cut.delta_dB,color='#007781')
        for ax in high,low:
            ax.set_xticks(np.arange(0,361,60))
            ax.set_xlim(0,360)
            ax.grid(alpha=.18)
            ax.spines[['right','top']].set_visible(False)
        if not col:
            high.set_ylabel(pol+'  (dBsm)')
            low.set_ylabel('Change  (dB)')
        if line: low.set_xlabel('Azimuth (degrees)')
fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False)
fig.tight_layout(rect=(0,0,1,.952))
fig.savefig(OUT/'mixed.png',dpi=130)
