"""Read the stored cutoffs and levels, score each mode and plot common azimuth cuts."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent/'evidence'
modes = ['stock','round3','candidate']
keys = ['case','GHz','az_deg','el_deg','pol']
data = {m:pd.read_csv(OUT/f'{m}_levels.csv') for m in modes}
old = pd.read_csv(OUT.parents[2]/'PO_REVIEW_3/R5/evidence/levels.csv.gz').rename(columns={'test':'case'})
for m,d in data.items():
    assert d[keys].equals(data['stock'][keys])
    assert np.allclose(d.base_dBsm,data['stock'].base_dBsm,rtol=0,atol=1e-8)
    if m!='candidate':
        prior = d.merge(old,on=keys,validate='one_to_one')
        assert len(prior)==2232
        assert np.max(abs(prior.batch_dBsm-prior['stock_dBsm' if m=='stock' else 'trial_dBsm']))<1e-8
    assert np.allclose(d.batch_dBsm-d.base_dBsm,d.delta_dB,atol=1e-10)
    print(m,len(d),int((d.delta_dB.abs()>3).sum()),int((d.delta_dB.abs()>1e-6).sum()),d.delta_dB.abs().max())
assert data['candidate'].delta_dB.abs().max()<1e-6

def save(name,d,groups):
    d=d.assign(over3=d.delta_dB.abs()>3,over1e6th=d.delta_dB.abs()>1e-6,absolute=d.delta_dB.abs())
    table=d.groupby(groups,sort=False).agg(n=('delta_dB','size'),over3=('over3','sum'),
               over1e6th=('over1e6th','sum'),max_abs_dB=('absolute','max')).reset_index()
    table.to_csv(OUT/f'{name}.csv',index=False)
    return table

df = pd.concat(data.values(),ignore_index=True)
df['family']=df.case.str.replace(r'^([ABC])[+-]\d+$',r'\1',regex=True)
save('summary',df,['mode','case','pol'])
df['depth_from_dB'] = (df.depth_dB//10*10).astype(int)
save('depth',df,['mode','depth_from_dB','pol'])
print(save('family',df,['mode','family','pol']).query("mode=='stock'").to_string(index=False))
print(df.query("mode=='stock'").groupby('depth_from_dB').delta_dB.agg(['size',lambda x: (x.abs()>3).sum()]))
j=data['candidate']
jump=j[j.case.str.endswith('+0')].copy()
jump['batch_dBsm']=j[j.case.str.endswith('+1')].base_dBsm.to_numpy()
jump['delta_dB']=jump.batch_dBsm-jump.base_dBsm
jump['case']=jump.case.str[0]
jump.rename(columns={'base_dBsm':'cutoff_dBsm','batch_dBsm':'higher_dBsm'}).to_csv(OUT/'jump.csv',index=False)
print('jump',len(jump),int((jump.delta_dB.abs()>3).sum()),jump.loc[jump.delta_dB.abs().idxmax()].to_list())
jump['depth_from_dB']=(jump.depth_dB//10*10).astype(int)
save('jump_depth',jump,['depth_from_dB','pol'])
shadow=pd.read_csv(OUT/'shadow.csv')
shadow['depth_from_dB']=(shadow.depth_dB//10*10).astype(int)
save('shadow_depth',shadow,['mode','blocked','depth_from_dB','pol'])
print('shadow',shadow.loc[shadow.delta_dB.abs().idxmax()].to_list())
print(shadow.groupby(['blocked','mode']).delta_dB.agg(['size', lambda x:(x.abs()>1e-6).sum(),lambda x:x.abs().max()]))

def cut(label,title):
    return title,{m:d[d.case==label] for m,d in data.items()}

def chart(filename,columns,labels):
    fig,axes=plt.subplots(4,len(columns),figsize=(5*len(columns),10),sharex=True,squeeze=False)
    for col,(title,rows) in enumerate(columns):
        axes[0,col].set_title(title,fontsize=11,pad=10,fontweight='bold')
        for row,pol in enumerate(['VV','HH']):
            high,low=axes[2*row:2*row+2,col]
            head=next(iter(rows.values()))
            head=head[head.pol==pol]
            high.plot(head.az_deg,head.base_dBsm,color='#273341',lw=2.7,label=labels[0])
            low.axhspan(-3,3,color='#ddf2ee',alpha=.65)
            for (mode,d),label,color,style,width in zip(rows.items(),labels[1:],['#c65813','#8a55ab','#007781'],['-','--',':'],[1.9,1.65,2.0]):
                c=d[d.pol==pol]
                high.plot(c.az_deg,c.batch_dBsm,color=color,ls=style,lw=width,label=label)
                low.plot(c.az_deg,c.delta_dB,color=color,ls=style,lw=width)
            if not col:
                high.set_ylabel(pol+'  (dBsm)')
                low.set_ylabel('Change  (dB)')
            for line in high,low:
                line.grid(alpha=.2)
                line.set_xlim(0,360)
                line.set_xticks(np.arange(0,361,60))
                line.spines[['top','right']].set_visible(False)
            if row: low.set_xlabel('Azimuth (degrees)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=len(labels),frameon=False)
    fig.tight_layout(rect=(0,0,1,.956))
    fig.savefig(OUT/f'{filename}.png',dpi=135)
    plt.close(fig)
labels=['Alone','Stock batch','Round 3 batch','Patch batch']
chart('contact',[cut('R8_auto','R8 auto   ·   3.4 GHz   ·   40°'),cut('pilot','1 mm lip   ·   3.4 GHz   ·   40°'),
                 cut('E','E   ·   2.3 GHz   ·   43°')],labels)
abc=[('A','7.0 GHz   ·   33°'),('B','1.8 GHz   ·   47°'),('C','9.8 GHz   ·   25°')]
chart('previous',[cut(m+'+0',m+'   ·   '+t) for m,t in abc],labels)
chart('jump',[(m+'   ·   '+t,{'jump':jump[jump.case==m]}) for m,t in abc],['At cutoff','1 μm higher'])
chart('shadow',[(f'Blocked   ·   3.4 GHz   ·   {el}°',{'blocked':shadow.query("mode=='candidate' and blocked==1 and el_deg==@el")})
                for el in [8,28,50]],['Alone','Patch batch'])
