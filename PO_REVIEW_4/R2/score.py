"""Rebuild comparisons from the archived complex amplitudes and root currents."""
from reference import *
from matplotlib.ticker import MaxNLocator

def rel(a,b):
    return np.linalg.norm(a-b)/np.linalg.norm(b)

def rotation(a,nf):
    if nf==1:return 0.
    return rel(np.roll(a,(len(a)//nf,len(AZ)//nf),(0,1)),a) if a.ndim==4 else rel(np.roll(a,len(AZ)//nf,0),a)

def rows(key,f,R,amp,control,bare,refined,tail):
    frame=grid(key,f,R)
    for label,x in [('joined',amp),('blocked',control),('bare',bare),('fine_body',refined),('m64',tail)]:
        frame[label+'_dBsm']=db(x).ravel()
        frame[label+'_dB']=frame[label+'_dBsm']-frame.ref_dBsm
    frame['worst_vs_four_dB']=abs(db(amp)-R).max(axis=0).ravel()
    frame['depth_from_dB']=10*(frame.depth_dB//10)
    return frame

def counts(df,cols):
    dd=df.copy()
    aggregations=dict(samples=('screened','size'),passing_screen=('screened','sum'),
             max_abs_dB=('abs_dB','max'),pass_half=('pass_half','sum'),all_four_half=('all_four_half','sum'))
    dd['abs_dB']=abs(dd.joined_dB)
    dd['pass_half']=dd.abs_dB<=.5
    dd['all_four_half']=dd.worst_vs_four_dB<=.5
    for name in ['bare','blocked','joined','fine_body','m64']:
        dd[name]=(abs(dd[name+'_dB'])>3)
        aggregations[name+'_over3']=(name,'sum')
    dd['gained']=dd.blocked&~dd.joined
    dd['lost']=~dd.blocked&dd.joined
    dd['larger']=abs(dd.joined_dB)>abs(dd.blocked_dB)
    for name in ['gained','lost','larger']:
        aggregations[name]=(name,'sum')
    return dd.groupby(cols).agg(**aggregations).reset_index()

def summarize(levels,base):
    levels.to_csv(base/'levels.csv',index=False)
    for file,cols in [('depth',['shape','GHz','pol','depth_from_dB']),('summary',['shape','GHz','pol'])]:
        counts(levels,cols).to_csv(base/(file+'.csv'),index=False)
    print(counts(levels,['shape','GHz']).to_string(index=False))
    print(counts(levels,['depth_from_dB']).to_string(index=False))
    print(counts(levels,['screened','pol']).to_string(index=False))
    print('Worst joined and blocked comparisons')
    for col in ['joined_dB','blocked_dB']:
        print(levels.loc[levels[col].abs().idxmax()].to_dict())

def main():
    records=[]
    modes=[]
    frames=[]
    costs=[]
    for key,(nf,*_) in CASES.items():
        for f in [3,5]:
            R=refs(key,f)
            good=np.ptp(R,axis=0)<=.5
            ref=direct(key,4,f)
            def variant(s):
                return np.load(HERE/f'coupled_{key}_4_{f}_{s}.npz')
            x=variant('8_64_pulse')
            y=variant('16_48_pulse')
            z=variant('8_48_pulse_lift_scale')
            basic=variant('8_48')
            unref=variant('16_48')
            a=x['amp'][-2]
            root=x['root'][-2]
            assert x['mode'][-2]==48 and z['mode'][-1]==48
            frames.append(rows(key,f,R,a,x['free'][-2],x['bare'][-2],y['amp'][-1],x['amp'][-1]))
            draw(key,f,R[0],{'Root blocked':db(x['free'][-2]),'Coupled':db(a)},'cut',3.,good)
            draw(key,f,R[0],{'Order 8':db(x['amp'][1]),'Order 48':db(a),
                 'Order 64':db(x['amp'][-1])},'orders',.5,good)
            def delta(b):
                return abs(db(b)-db(a)).max()
            # Pair the primary result with the actual matching n=4 root coefficients.
            def perblade(j):
                return j.reshape(nf,-1,*j.shape[1:]).sum(axis=1)
            err=delta(z['amp'][-1])
            current=rel(z['root'][-1],root)
            assert err<1.e-6 and current<1.e-6
            rc=rel(root,ref['root'])
            angular=max(rotation(t,nf) for t in [root,a,ref['root'],ref['amp']])
            assert angular<1.e-9
            q=variant('8_48_pulse_fine') if f==5 else None
            coarse=np.load(HERE/f'coupled_{key}_3_{f}_6_48_pulse.npz')
            records.append(dict(shape=key,GHz=f,relative_field=rel(a,ref['amp']),relative_root=rc,
                relative_root_sum=rel(perblade(root),perblade(ref['root'])),rotation=angular,
                rescale_dB=err,rescale_root=current,cap64_dB=delta(x['amp'][-1]),
                cap64_root=rel(x['root'][-1],root),body160_dB=delta(y['amp'][-1]),
                body160_root=rel(y['root'][-1],root),coarse_dB=delta(coarse['amp'][-1]),
                fine_quad_dB=delta(q['amp'][-1]) if q else None,
                fine_quad_root=rel(q['root'][-1],root) if q else None,
                bare_change_dB=abs(db(x['bare'][-2])-db(basic['bare'][-1])).max(),
                no_pulse160_root=rel(unref['root'][-1],ref['root']),
                no_pulse160_max_dB=abs(db(unref['amp'][-1])-R[0]).max()))
            costs.append(dict(shape=key,GHz=f,triangles=int(x['triangles']),size=int(x['count']),
                roots=int(x['roots']),direct_s=float(ref['wall_s']),direct_MiB=float(ref['peak_MiB']),
                coupled_s=float(z['wall_s'][-1]),coupled_cpu_s=float(z['cpu_s']),coupled_MiB=float(z['peak_MiB'][-1]),
                original_body_condition=x['body_cond'][-2],scaled_body_condition=z['body_cond'][-1],
                schur_condition=z['schur_cond'][-1],symmetry=x['sym'][-2],residual=x['residual'][-2]))
            for file in sorted(HERE.glob(f'coupled_{key}_?_{f}_*.npz')):
                n=int(file.stem.split('_')[2])
                target=direct(key,n,f)
                with np.load(file) as w:
                    for j,h in enumerate(w['mode']):
                        de=abs(db(w['amp'][j])-R[0])
                        modes.append(dict(run=file.stem,shape=key,GHz=f,n=n,order=h,
                            max_abs_dB=de.max(),over_half=(de>.5).sum(),over_half_screened=(de[good]>.5).sum(),
                            over3=(de>3).sum(),rel_root=rel(w['root'][j],target['root']),
                            wall_s=w['wall_s'][j],peak_MiB=w['peak_MiB'][j],
                            **{p:w[p][j] for p in ('body_cond','schur_cond','sym','residual')}))
    levels=pd.concat(frames,ignore_index=True)
    summarize(levels,HERE)
    table=pd.DataFrame(modes)
    table.to_csv(HERE/'modes.csv',index=False)
    assert table.run.nunique()==54
    for file,data in [('validation',records),('costs',costs)]:
        t=pd.DataFrame(data)
        t.to_csv(HERE/(file+'.csv'),index=False)
        print(file,t.round(6).to_string(index=False))
    primary=table[table.run.str.endswith('_8_64_pulse')]
    print(primary.groupby('order').agg(dict(over_half='sum',over_half_screened='sum',over3='sum',
                 rel_root='max',max_abs_dB='max')))
    fig,ax=plt.subplots(1,2,figsize=(10.5,4),layout='constrained')
    for form,label,color in [('_16_48','Body hats only','#b65231'),('_16_48_pulse','Added root pulses','#19776f')]:
        r=table[table.run=='coupled_one_4_5'+form]
        for a,col in zip(ax,['max_abs_dB','rel_root']):
            a.plot(r.order,r[col],'.-',lw=2,ms=8,color=color,label=label)
            a.set_xlabel('Highest absolute Fourier order')
            a.xaxis.set_major_locator(MaxNLocator(integer=True))
            a.grid(alpha=.2)
            a.spines[['right','top']].set_visible(False)
    ax[0].set_ylabel('Largest absolute RCS difference   (dB)')
    ax[1].set_ylabel('Relative L2 error in root flux')
    ax[1].set_yscale('log')
    ax[0].legend(frameon=False)
    fig.suptitle('Single fin   /   5 GHz   /   160 body elements')
    fig.savefig(HERE/'stability.png',dpi=140)
    plt.close(fig)
if __name__=='__main__':main()
