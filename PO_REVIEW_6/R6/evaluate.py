"""Compare cyclic and unsplit calculations for the same discretization."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R5'))
from score import c
import matplotlib.pyplot as plt
def run():
    rows=[]; stats=[]
    for n,f,M in [(2,3,16),(3,3,32),(4,3,32),(4,5,32)]:
        ref=np.load(HERE.parent/'R5'/f'band_quad_{n}_{f}_1_{M}_1_control.npz')
        z=np.load(HERE/f'sector_{n}_{f}_{M}.npz')
        np.testing.assert_array_equal(ref['root_xyz'],z['root_xyz'])
        np.testing.assert_array_equal(ref['mode'],z['mode'])
        for j,h in enumerate(z['mode']):
            a,b=c.db(ref['amp'][j]),c.db(z['amp'][j])
            diff=b-a
            assert np.max(abs(diff))<1e-6
            stats.append(dict(n=n,GHz=f,cap=h,rows=int(z['rows']),sector=int(z['rows'])//4,triangles=int(z['triangles']),
                   max_abs_dB=abs(diff).max(),rel_field=c.relative(z['amp'][j],ref['amp'][j]),
                   rel_root=c.relative(z['root'][j],ref['root'][j]),kernel_MiB=float(z['kernel_bytes'])/2**20,
                   **{k:z[k][j] for k in ['cpu_s','wall_s','peak_MiB','cond','body_cond','sym','residual']},
                   **{'original_'+k:ref[k][j] for k in ['cpu_s','wall_s','peak_MiB','cond']}))
        az,el,pol=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
        rows.append(pd.DataFrame(dict(n=n,GHz=f,az_deg=az.ravel(),el_deg=el.ravel(),pol=pol.ravel(),
                  full_dBsm=a.ravel(),sector_dBsm=b.ravel(),delta_dB=diff.ravel(),depth_dB=(a.max(0)-a).ravel())))
        fig,axes=plt.subplots(4,3,figsize=(13,8),sharex=True,layout='constrained')
        for i,e in enumerate(c.EL):
            for j,p in enumerate(['VV','HH']):
                hi,lo=axes[2*j:2*j+2,i]
                if not j:hi.set_title(f'{f} GHz   /   n = {n}   /   {e:g}°')
                hi.plot(c.AZ,a[:,i,j],lw=2.7,color='#112e4b',label='Unsplit band')
                hi.plot(c.AZ,b[:,i,j],ls='--',lw=1.4,color='#d69242',label='Four sectors')
                lo.plot(c.AZ,diff[:,i,j]*1e12,color='#157065')
                if not i:hi.set_ylabel(p+'   dBsm');lo.set_ylabel('Δ   (10⁻¹² dB)')
                if j:lo.set_xlabel('Azimuth   (degrees)')
                for ax in hi,lo:ax.grid(alpha=.2);ax.set_xticks(range(0,361,60));ax.set_xlim(0,360)
        fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',frameon=False,ncol=2)
        fig.savefig(HERE/f'comparison_{n}_{f}.png',dpi=120)
        plt.close(fig)
    s=pd.DataFrame(stats)
    s.to_csv(HERE/'diagnostics.csv',index=False)
    print(s.groupby(['n','GHz']).tail(1).round(6).to_string(index=False))
    d=pd.concat(rows,ignore_index=True)
    d.to_csv(HERE/'levels.csv',index=False)
    d['band']=10*(d.depth_dB//10)
    d['over3']=abs(d.delta_dB)>3
    d.groupby(['n','GHz','band','pol']).agg(n_looks=('delta_dB','size'),miss=('over3','sum'),
            max_abs=('delta_dB',lambda v:v.abs().max())).to_csv(HERE/'depth.csv')
    print(d.loc[d.delta_dB.abs().idxmax()].to_dict())
    print(s[['max_abs_dB','rel_field','rel_root']].max())
if __name__=='__main__':run()
