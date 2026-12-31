"""Compare signed and complex refinement steps across all three integrations."""
from results import *

def steps(folder,operators,make):
    moves=[]
    for k in MODES:
        pairs=list(dict.fromkeys([(a,b) for path in PATHS for a,b in zip(path,path[1:])]+[('8','8c'),('10','10c')]))
        for a,b in pairs:
            t=base()
            t['first']=k+a
            t['second']=k+b
            amps=[];currents=[]
            for name,z in operators.items():
                p,q=[z[k+g+'_amp'] for g in [a,b]]
                r,s=[z[k+g+'_root'] for g in [a,b]]
                t[name+'_first_dBsm']=db(p).ravel()
                t[name+'_second_dBsm']=db(q).ravel()
                t[name+'_step_dB']=(db(q)-db(p)).ravel()
                t[name+'_current']=repeat(relative(s,r))
                t[name+'_amp_m']=abs(q-p).ravel()
                amps.append((p,q));currents.append((r,s))
            p,q=amps[-1];r,s=currents[-1]
            t['depth_dB']=(db(p).max(0)-db(p)).ravel()
            t['bin_dB']=10*(t.depth_dB//10).astype(int)
            x=t[[name+'_step_dB' for name in operators]].to_numpy()
            t['range_dB']=np.ptp(x,axis=1)
            t['same_sign']=(x.min(1)>0)|(x.max(1)<0)
            t['all_over3']=(abs(x)>3).all(axis=1)
            t['flip3']=(abs(x)>3).any(axis=1)&~t.all_over3
            t['all_root10']=(t[[name+'_current' for name in operators]]>.10).all(axis=1)
            t['all_large']=t.all_over3&t.same_sign
            t['low_spread']=t.range_dB<=.5
            # Compare the effect of releasing constraints with the effect of
            # updating integration at a fixed resolution. Use absolute complex
            # differences so both sides have the same units and denominator.
            for j,key in enumerate(['base','higher']):
                x,y=amps[j]
                u,v=currents[j]
                t[key+'_amp_dominates']=(abs(q-p)>np.maximum(abs(q-y),abs(p-x))).ravel()
                t[key+'_root_dominates']=repeat(norm(s-r)>np.maximum(norm(s-v),norm(r-u)))
            moves.append(t)
    z=pd.concat(moves,ignore_index=True)
    save(folder,'interaction.csv.gz',z,make)
    fields={n:(n,'sum') for n in z.columns if z[n].dtype==bool}
    fields.update(n=('pol','size'),median_dB=('range_dB','median'),max_dB=('range_dB','max'),
        root_min=('direct_current','min'),root_median=('direct_current','median'))
    for suffix,by in [('',[]),('_cuts',['el_deg','pol']),('_depth',['bin_dB'])]:
        save(folder,'interaction'+suffix+'.csv',z.groupby(['first','second']+by,sort=False).agg(**fields).reset_index(),make)
