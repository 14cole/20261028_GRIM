"""Verify the fixed-wall comparison on the 10 GHz four-fin drawing."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from topology import HERE,NINE,inspect
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'PO_REVIEW_8'))
from study import c,frame,db,read

DIGITS=(10,15,20)
PAIRS=[('Q10','Q15'),('Q15','Q20'),('Q10','Q20'),('T9','T18'),('F9','F18'),
       ('T9','F9'),('T18','F18'),('Q20','T18'),('Q20','F18'),('Q10','q'),('Q10','az'),('Q10','d'),('Q10','dense')]

def collect():
    walls=inspect()
    fields={};times=[];parts={}
    for name in ('d','c','q','az','dense'):
        path=NINE/'R5'/f'full_10_{name}.npz'
        if name!='c':fields[name]=read(path)
    for n in DIGITS:
        key='Q'+str(n)
        path=HERE/f'span_{n}.npz' if n!=10 else NINE/'R5/full_10_c.npz'
        with np.load(path) as z:
            x=walls[walls.span_cells==n].iloc[0]
            for label in ['n','M','span_cells','intervals','panels','root_edges','unknowns','fin_panels_per_arm']:
                assert int(z[label])==x[label]
            assert z['case']=='full' and int(z['GHz'])==10 and z['drive_order']==4
            np.testing.assert_array_equal(z['az'],c.AZ)
            np.testing.assert_array_equal(z['el'],c.EL)
            np.testing.assert_array_equal(z['rule'],[2,4,6])
            assert z['diag'][:,1].max()<1.e-8 and z['symmetry'].max()<1.e-8
            fields[key]=z['amp']
            if n==10:bare=z['bare']
            np.testing.assert_allclose(z['bare'],bare,atol=1.e-12,rtol=0)
            parts[key]=np.tile(z['sector'].sum(0).reshape(18,3,2),(4,1,1))
            np.testing.assert_allclose(fields[key],parts[key]+bare,atol=1.e-12,rtol=0)
            times.append(dict(method=key,cpu_s=z['cpu_s'].item(),elapsed_s=z['wall_s'].item(),
                peak_MiB=z['peak_MiB'].item(),bare_shift_m=abs(bare-z['bare']).max(),
                bare_phase_deg=abs(np.angle(z['bare']/bare,deg=True)).max(),
                condition=z['diag'][:,0].max(),residual=z['diag'][:,1].max(),symmetry=z['symmetry'].max()))
    tri={'T9':NINE/'R2/wall/fields_6_10_16_s3_wall.npz','F9':NINE/'R2/fields_6_10_16_s3_reverse.npz',
        'T18':HERE.parent/'R2/fields_6_10_16_fin_0.npz','F18':HERE.parent/'R2/fields_6_10_16_fin_1.npz'}
    for key,path in tri.items():
        with np.load(path) as z:
            assert z['mode'][-1]==40
            np.testing.assert_allclose(z['seams'],[.2159,.0381],atol=1e-12)
            fields[key]=z['amp'][-1]
    for key in ['po','option']:fields[key]=read(ROOT/f'PO_REVIEW_8/R2/{key}_3.npz')[:,:,2]
    with np.load(NINE/'R5/smooth_10_12.npz') as g:
        assert g['converged'] and g['GHz']==10
        smooth=g['amp']
    return walls,pd.DataFrame(times),fields,parts,bare,smooth

def levels(fields,parts,bare,smooth,draw):
    ref=db(np.stack([fields[k] for k in ('d','Q10','q','az','dense','Q15','Q20')]))
    span=db(np.stack([fields[k] for k in ['Q10','Q15','Q20']]))
    data=frame('full',10,ref)
    data['region']=np.where(data.el_deg==0,'broadside','oblique')
    data['old_range_dB']=np.ptp(ref[:5],axis=0).ravel()
    data['span_range_dB']=np.ptp(span,axis=0).ravel()
    data['span_pass']=data.span_range_dB<=.5
    data['bare_dBsm']=db(bare).ravel()
    data['bare_control_dBsm']=db(smooth).ravel()
    data['bare_dB']=(db(bare)-db(smooth)).ravel()
    data['bare_phase_deg']=np.angle(bare/smooth,deg=True).ravel()
    data['bare_mm']=1000*abs(bare-smooth).ravel()
    for key,amp in fields.items():
        data[key+'_dBsm']=db(amp).ravel()
        data[key+'_dB']=(db(amp)-ref[0]).ravel()
        data[key+'_phase_deg']=np.angle(amp/fields['d'],deg=True).ravel()
        if key in parts:
            data[key+'_increment_dBsm']=db(parts[key]).ravel()
            data[key+'_cancellation_dB']=20*np.log10(((abs(bare)+abs(parts[key]))/abs(amp)).ravel())
    old=pd.read_csv(NINE/'R5/levels.csv')
    for a,b in [('Q10_dBsm','C_dBsm'),('ref_dBsm','ref_dBsm'),('old_range_dB','range_dB'),('po_dB','po_dB'),('option_dB','option_dB')]:
        np.testing.assert_allclose(data[a],old[b],atol=1.e-10)
    if draw:
        def chart(title,names,r,refname):
            c.chart(HERE,title,'full',10,r,{name:db(fields[name]) for name in names},3.,ref_name=refname)
        chart('span',['Q15','Q20'],span,'Q10')
        chart('last',['Q20'],span[1:],'Q15')
        chart('whole',['Q10','Q15','Q20'],ref,'Whole D')
        chart('grids',['q','az','dense'],ref,'Whole D')
        chart('tab',['po','option','Q20'],ref,'Whole D')
        chart('triangle',['T18','F18'],np.concatenate([span[-1:],ref]),'Q20')
        inc=db(np.stack(list(parts.values())))
        c.chart(HERE,'increment','full',10,inc,{k:db(parts[k]) for k in ['Q15','Q20']},3.,ref_name='Q10 increment')
    return data

def shifts(d,fields,parts):
    frames=[]
    for k,l in PAIRS:
        first,second=fields[k],fields[l]
        v=second-first
        x=d[['az_deg','el_deg','pol','region','screened','range_dB','span_range_dB']].copy()
        x['pair']=k+' to '+l
        x['first_dBsm']=db(first).ravel()
        x['second_dBsm']=db(second).ravel()
        x['depth_dB']=(db(first).max(0)-db(first)).ravel()
        x['depth_from_dB']=10*(x.depth_dB//10)
        x['delta_dB']=x.second_dBsm-x.first_dBsm
        x['change_deg']=np.angle(second/first,deg=True).ravel()
        x['change_mm']=1000*abs(v).ravel()
        x['over3']=abs(x.delta_dB)>3
        x['over_half']=abs(x.delta_dB)>.5
        if k in parts and l in parts:
            np.testing.assert_allclose(v,parts[l]-parts[k],atol=1.e-12,rtol=0)
            x['increment_dB']=(db(parts[l])-db(parts[k])).ravel()
        frames.append(x)
    return pd.concat(frames,ignore_index=True)

def stats(table,by):
    out=[]
    for key,t in table.groupby(['pair']+by):
        val=t.delta_dB.abs()
        out.append(dict(zip(['pair']+by,key),n=len(t),over3=t.over3.sum(),over_half=t.over_half.sum(),
            median_dB=val.median(),maximum_dB=val.max(),rms_mm=np.sqrt(np.mean(t.change_mm**2)),
            max_phase_deg=t.change_deg.abs().max()))
    return pd.DataFrame(out)

def comparisons(level):
    rows=[]
    for key,t in level.groupby(['region','depth_from_dB']):
        for m in ['Q10','Q15','Q20','T18','F18','po','option']:
            old=abs(t.Q10_dB);new=abs(t[m+'_dB'])
            rows.append(dict(region=key[0],depth_from_dB=key[1],method=m,n=len(t),over3=(new>3).sum(),
                over_half=(new>.5).sum(),median_dB=new.median(),maximum_dB=new.max(),
                gained=((new<=3)&(old>3)).sum(),lost=((new>3)&(old<=3)).sum(),worse=(new>old+1.e-6).sum()))
    return pd.DataFrame(rows)

def relation(d,fields):
    # Compare 2x span refinements. Use absolute changes rather than differences in normalized current.
    rows=[]
    q=(fields['Q20']-fields['Q10']).ravel()
    a=(db(fields['Q20'])-db(fields['Q10'])).ravel()
    for k in ['T','F']:
        t=(fields[k+'18']-fields[k+'9']).ravel()
        b=(db(fields[k+'18'])-db(fields[k+'9'])).ravel()
        for side,x in d.groupby('region'):
            for pol,y in [('both',x),*list(x.groupby('pol'))]:
                j=y.index
                same=np.vdot(q[j],t[j])/(np.linalg.norm(q[j])*np.linalg.norm(t[j]))
                rows.append(dict(region=side,tri=k,pol=pol,n=len(j),same_level_sign=(a[j]*b[j]>0).sum(),
                    both_over3=((abs(a[j])>3)&(abs(b[j])>3)).sum(),cosine=same.real,
                    abs_overlap=abs(same),quad_rms_mm=1000*np.sqrt(np.mean(abs(q[j])**2)),
                    tri_rms_mm=1000*np.sqrt(np.mean(abs(t[j])**2))))
    return pd.DataFrame(rows)

def steps(d,fields):
    a,b,g=map(fields.get,('Q10','Q15','Q20'))
    x,y=(b-a).ravel(),(g-b).ravel()
    u,v=(db(b)-db(a)).ravel(),(db(g)-db(b)).ravel()
    out=[]
    for region,t in d.groupby('region'):
        for pol,z in [('both',t),*list(t.groupby('pol'))]:
            j=z.index
            separate=np.divide(np.real(y[j]*x[j].conj()),abs(y[j])*abs(x[j]))
            cos=np.real(np.vdot(x[j],y[j]))/(np.linalg.norm(x[j])*np.linalg.norm(y[j]))
            out.append(dict(region=region,pol=pol,n=len(j),range_under_half=z.span_pass.sum(),
                range_over3=(z.span_range_dB>3).sum(),full_range_under_half=z.screened.sum(),
                full_range_over3=(z.range_dB>3).sum(),max_span_dB=z.span_range_dB.max(),
                rms_ratio=np.linalg.norm(y[j])/np.linalg.norm(x[j]),cosine=cos,
                aligned=(separate>0).sum(),smaller=(abs(y[j])<abs(x[j])).sum(),
                same_dB_sign=(u[j]*v[j]>0).sum(),gained=((abs(u[j])>3)&(abs(v[j])<=3)).sum(),
                lost=((abs(u[j])<=3)&(abs(v[j])>3)).sum(),
                stabilized_unresolved=((abs(v[j])<=.5)&~z.screened).sum()))
    return pd.DataFrame(out)

def compare_plot(table):
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(4,3,figsize=(13.8,9.5),layout='constrained',sharex=True)
    for j,el in enumerate(c.EL):
        for k,pol in enumerate(['VV','HH']):
            x=table[(table.pol==pol)&(table.el_deg==el)]
            u,v=axs[k*2:k*2+2,j]
            u.set_title(f'10 GHz    {pol}    {el:g}° elevation',fontsize=11)
            v.axhspan(-3,3,color='#e2efe8');v.axhline(0,lw=.8,c='#455664')
            for name,color,style in [('Q10 to Q20','#122b49','-'),('T9 to T18','#b84e19','--'),('F9 to F18','#087551','-.')]:
                a=x[x.pair==name]
                u.plot(a.az_deg,a.change_mm,color=color,ls=style,label=name,lw=1.55)
                v.plot(a.az_deg,a.delta_dB,color=color,ls=style,lw=1.55)
            if j==0:
                u.set_ylabel('Field change (mm)')
                v.set_ylabel('Signed level change (dB)')
            if k==1:v.set_xlabel('Azimuth (degrees)')
            u.set_ylim(bottom=0)
            for ax in [u,v]:
                ax.set_xlim(0,360);ax.set_xticks(range(0,361,60))
                ax.grid(alpha=.18)
                ax.spines[['top','right']].set_visible(False)
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=3,frameon=False)
    fig.savefig(HERE/'doubling.png',dpi=125)
    plt.close(fig)

def verify(draw):
    walls,timing,fields,parts,bare,smooth=collect()
    d=levels(fields,parts,bare,smooth,draw)
    z=shifts(d,fields,parts)
    assert len(d)==432 and len(z)==432*len(PAIRS)
    old=pd.read_csv(HERE.parent/'R2/shifts.csv')
    for key,label in [('T9 to T18','refine_orig'),('F9 to F18','refine_rev'),
                      ('T9 to F9','diagonal9'),('T18 to F18','diagonal18')]:
        a=z[z.pair==key]
        b=old[old.change==label]
        np.testing.assert_allclose(a.delta_dB,b.signed_dB,atol=1.e-10)
        np.testing.assert_allclose(a.change_mm,b.field_change_mm,atol=1.e-10)
    np.testing.assert_array_equal(d.screened,d.old_range_dB<=.5)
    for name,table in [('geometry',walls),('timing',timing),('levels',d),('changes',z),
        ('summary',stats(z,['region'])),('depth',stats(z,['depth_from_dB'])),('cuts',stats(z,['el_deg','pol'])),
        ('coverage',comparisons(d)),('steps',steps(d,fields)),('overlap',relation(d,fields))]:
        path=HERE/(name+'.csv')
        if draw:table.to_csv(path,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(path),table,check_dtype=False,rtol=1e-9,atol=1e-9)
    if draw:compare_plot(z)
    assert len(list(HERE.glob('*.png')))==8
    print('Verified the same wall, 168 root edges, continuous bilinear fin surfaces, fixed complex bare field and',len(z),'changes.')
if __name__=='__main__':verify('generate' in sys.argv[1:])
