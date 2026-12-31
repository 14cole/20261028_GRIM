"""Score the unchanged methods on a cylindrical aft section, preserving all quarter-turn copies."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from candidate import HERE,ROOT
sys.path.insert(0,str(ROOT/'PO_REVIEW_12/R2'))
import analyze as a

KEY=['az_deg','el_deg','pol']
TAB=['po','option']
TRIAL=['T','F']
METHODS=TAB+TRIAL
REF=['F871','S24']
FIELDS=['amp','bare','increment']
R13=ROOT/'PO_REVIEW_13'
R14=ROOT/'PO_REVIEW_14'
HALF=1-10**(-.5/20)

def junction(case):
    """Predict each of the four cylindrical traces without the mesh generator."""
    z=np.linspace(.0508,.2032,19)
    start={'A':12.,'B':19.}[case]
    edges=[]
    for i in range(4):
        phi=np.radians(start+90*i+np.linspace(-1.875,1.875,4))
        outline=[(phi[0],v) for v in z[:-1]]+[(p,z[-1]) for p in phi[:-1]]
        outline.extend([(phi[-1],v) for v in z[:0:-1]]+[(p,z[0]) for p in phi[:0:-1]])
        xyz=[(.1016*np.cos(p),.1016*np.sin(p),v) for p,v in outline]
        for a,b in zip(xyz,xyz[1:]+xyz[:1]):
            edges.append(sorted([a,b]))
    return np.asarray(sorted(edges))

def coupled(case,k):
    file=HERE/f'fields_6_10_16_{case}_{k}.npz'
    with np.load(file) as z:
        v=dict(z)
    last=ROOT/'PO_REVIEW_9/R2'
    if case=='A':
        old=last/('wall/fields_6_10_16_s3_wall.npz' if k=='T' else 'fields_6_10_16_s3_reverse.npz')
    else:
        old=R13/('R8/fields_6_10_16_B_'+('wall' if k=='T' else 'reverse')+'.npz')
    with np.load(old) as z:
        # The aft radius changes. Keep the trace cardinality and seam locations.
        for tag in ['mode','seams','triangles','rows','meridian']:
            np.testing.assert_array_equal(v[tag],z[tag])
        np.testing.assert_allclose(v['root_xyz'],junction(case),atol=1.e-10,rtol=0.)
        assert np.linalg.norm(z['root_xyz'][...,:2],axis=-1).max()<.1016
        assert np.max(abs(z['amp']-v['amp']))>1.e-6
    np.testing.assert_array_equal(v['mode'],[32,40])
    np.testing.assert_allclose(v['seams'],[.2159,.0381],atol=1.e-12)
    assert v['root_xyz'].shape==(168,2,3) and v['meridian']==733
    assert v['triangles']=={'A':7632,'B':8304}[case]
    assert v['rows']=={'A':11544,'B':12552}[case]
    assert max(v['residual'])<1.e-9 and max(v['sym'])<1.e-9 and v['projection']<1.e-9
    assert v['audit'][:,3].max()<1.e-9
    u=v['amp']
    np.testing.assert_array_equal(u,np.tile(u[:,:18],(1,4,1,1)))
    return v

def measure(case):
    d={}; times=[]
    for k,cells in zip(REF,[16,24]):
        v=a.field(HERE.parent/f'R3/{case}_{k}.npz',False)
        assert v['case']==case and v['grid']==k and v['nose']=='ogive' and v['aft']=='cylinder'
        assert v['intervals']==871 and v['M']==96 and v['span_cells']==cells
        np.testing.assert_array_equal(v['rule'],[2,4,6])
        assert v['root_count']==32 and v['roots'].shape==(4,66,108)
        np.testing.assert_array_equal(v['az'],a.AZ)
        np.testing.assert_array_equal(v['el'],a.EL)
        assert max(v['diag'][:,1])<1.e-8
        d[k]={name:v[name] for name in FIELDS}
    np.testing.assert_array_equal(d['F871']['bare'],d['S24']['bare'])
    for k in ['uniform',*TAB]:
        with np.load(HERE/f'{case}_{k}.npz') as z:
            v=dict(z)
        np.testing.assert_array_equal(v['az'],a.AZ)
        np.testing.assert_array_equal(v['el'],a.EL)
        assert v['triangles']=={'A':14752,'B':15072}[case] and v['GHz']==10 and v['warnings']=='[]'
        d[k]=dict(amp=v['amp'])
        times.append(dict(case=case,method=k,triangles=int(v['triangles']),cpu_s=float(v['cpu_s']),
                          wall_s=float(v['wall_s']),MiB=float(v['peak_MiB'])))
        expected='po' if k=='option' else k
        np.testing.assert_allclose(v['po'],d[expected]['amp'],atol=2.e-12,rtol=0.)
    # Different subdivisions of one flat disk should give the same complex PO answer.
    np.testing.assert_allclose(d['uniform']['amp'],d['po']['amp'],atol=2.e-12,rtol=0.)
    np.testing.assert_allclose(v['amp'],v['po']-v['alone']+v['ghost'],atol=2.e-12,rtol=0.)
    for k,b in zip(TAB,[v['alone'],v['ghost']]):
        d[k].update(bare=b,increment=d[k]['amp']-b)
    np.testing.assert_allclose(d['po']['increment'],d['option']['increment'],atol=2.e-12,rtol=0.)
    # The tab uses its local +x axis for the generating contour.
    np.testing.assert_array_equal(v['axis'],[1,0,0])
    np.testing.assert_allclose(v['foot'],[0,0,0],rtol=0.,atol=1.e-10)
    r,z=v['outline'].T
    # The original tab fixture has 36 meridian segments along the tangent ogive.
    station=np.linspace(1.8288,2.4384,37)
    rho=(.1016**2+.6096**2)/(.2032)
    radius=np.interp(z,station,.1016+np.sqrt(rho**2-(station-1.8288)**2)-rho)
    for x,y in [(2.4384,0),(1.8288,.1016),(.254,.1016),(0,.1016),(0,0)]:
        assert np.min(np.hypot(z-x,r-y))<1.e-10
    np.testing.assert_allclose(r[z>0],radius[z>0],rtol=0,atol=1.e-10)
    assert np.all(r[z==0]<=.1016+1.e-10)
    profile=pd.DataFrame(dict(case=case,radius_m=r,height_m=z,shown=v['shown'].item(),
                              sides=v['sides'].item(),radius_error_m=np.where(z>0,r-radius,0)))
    for k in TRIAL:
        u=coupled(case,k)
        d[k]=dict(amp=u['amp'][-1],lower=u['amp'][0])
        delta=a.db(u['amp'][-1])-a.db(u['amp'][0])
        times.append(dict(case=case,method=k,triangles=int(u['triangles']),band_currents=int(u['rows']),
            cpu_s=u['cpu_s'][-1],wall_s=u['wall_s'][-1],MiB=u['peak_MiB'][-1],
            max_res=max(u['residual']),max_sym=max(u['sym']),max_body_condition=max(u['body_cond']),
            cap_dB=abs(delta).max(),cap_over3=(abs(delta)>3).sum()))
    for item in d.values():
        for val in item.values():
            assert val.shape==(72,3,2) and np.isfinite(val).all()
    return d,times,profile

def levels(case,d,draw):
    tables=[]
    for field in FIELDS:
        methods=METHODS if field=='amp' else TAB
        tags=methods+['S24','F871']
        t=a.table(tags,[d[k] for k in tags],field)
        t=t.drop(columns=['all_range_dB','last_range_dB','last_max_phase_deg','last_max_rel'])
        t['case']=case
        t['region']=np.where(t.el_deg==0,'broadside','oblique')
        t['all']=True
        t['range_dB']=abs(t.S24_dB)
        t['relative']=abs(d['S24'][field]/d['F871'][field]-1).ravel()
        t['stable']=t.range_dB<=.5
        for k in methods:
            t[k+'_miss']=abs(t[k+'_dB'])>3
            t[k+'_miss_S24']=abs(t[k+'_dBsm']-t.S24_dBsm)>3
            db=a.db(d[k][field])
            t[k+'_quarter_dB']=(np.roll(db,-18,axis=0)-db).ravel()
        if field=='amp':
            for k in TRIAL:
                t[k+'_32_dBsm']=a.db(d[k]['lower']).ravel()
                t[k+'_cap_dB']=t[k+'_dBsm']-t[k+'_32_dBsm']
                t[k+'_cap_phase_deg']=a.phase(d[k]['amp'],d[k]['lower']).ravel()
            t['flip_dB']=t.F_dBsm-t.T_dBsm
            t['uniform_dBsm']=a.db(d['uniform']['amp']).ravel()
            t['uniform_dB']=t.uniform_dBsm-t.F871_dBsm
            t['uniform_minus_po_dB']=t.uniform_dBsm-t.po_dBsm
            t['uniform_minus_po_m']=abs(d['uniform']['amp']-d['po']['amp']).ravel()
            np.testing.assert_array_equal(t.uniform_dB.abs()>3,t.po_miss)
        tables.append(t)
        if draw:
            for names,tag in [(TAB,'tab'),(TRIAL,'coupled')] if field=='amp' else [(TAB,field)]:
                use=(['po'] if field=='increment' else names)+['S24','F871']
                label={'po':'PO','option':'GHOST option'}
                a.plot(HERE/f'{case}_{tag}.png',[label.get(k,k) for k in use],[d[k] for k in use],field,
                       f'{case}, '+{'amp':'total','bare':'bare','increment':'fin increment'}[field])
    for q in tables:
        q['joint']=np.logical_and.reduce([t.stable for t in tables])
        q['both']=q.joint&np.logical_and.reduce([t.relative<=HALF for t in tables])
    return tables[0],pd.concat(tables[1:],ignore_index=True)

def score(d,group,methods=METHODS):
    rows=[]
    for key,v in d.groupby(group):
        for sel in ['all','stable','joint','both']:
            q=v[v[sel]]
            r=dict(zip(group,key if isinstance(key,tuple) else (key,)))
            r.update(selection=sel,n=len(q),max_span_dB=q.range_dB.max())
            for k in methods:
                m=q[k+'_miss'];n=q[k+'_miss_S24']
                r[k+'_miss']=m.sum()
                r[k+'_miss_S24']=n.sum()
                r[k+'_miss_both']=(m&n).sum()
                r[k+'_gain']=(q.po_miss&~m).sum()
                r[k+'_loss']=(~q.po_miss&m).sum()
                r[k+'_gain_both']=(q.po_miss&q.po_miss_S24&~m&~n).sum()
                r[k+'_loss_both']=(~q.po_miss&~q.po_miss_S24&m&n).sum()
                r[k+'_max_dB']=abs(q[k+'_dB']).max()
                assert r[k+'_miss']==q.po_miss.sum()-r[k+'_gain']+r[k+'_loss']
            if 'T' in methods:
                r.update(flip_over3=(abs(q.flip_dB)>3).sum(),flip_max=abs(q.flip_dB).max())
            rows.append(r)
    return pd.DataFrame(rows)

def changes(d):
    x,y=[d[d.case==c].reset_index(drop=True) for c in ('A','B')]
    pd.testing.assert_frame_equal(x[KEY],y[KEY])
    z=y[KEY+['GHz','region','depth_bin','depth_dB']].copy()
    z['all']=True
    z['A_depth_dB']=x.depth_dB
    z['A_span_dB']=x.range_dB
    z['B_span_dB']=y.range_dB
    for k in REF+METHODS:
        for case,t in zip(['A','B'],[x,y]):
            z[k+'_'+case+'_dBsm']=t[k+'_dBsm']
        z[k+'_change_dB']=y[k+'_dBsm']-x[k+'_dBsm']
    lo=z[['F871_change_dB','S24_change_dB']].min(1)
    hi=z[['F871_change_dB','S24_change_dB']].max(1)
    z['paired_range_dB']=hi-lo
    z['eligible']=x.stable&y.stable&((lo>.5)|(hi<-.5))
    z['both_joint']=z.eligible&x.joint&y.joint
    z['both_complex']=z.both_joint&x.both&y.both
    z['low_dB']=y[['F871_dBsm','S24_dBsm']].min(1)-x[['F871_dBsm','S24_dBsm']].max(1)
    z['high_dB']=y[['F871_dBsm','S24_dBsm']].max(1)-x[['F871_dBsm','S24_dBsm']].min(1)
    z['cross']=z.both_complex&((z.low_dB>.5)|(z.high_dB<-.5))
    for k in METHODS:
        z[k+'_error_dB']=z[k+'_change_dB']-z.F871_change_dB
        z[k+'_error_S24_dB']=z[k+'_change_dB']-z.S24_change_dB
        z[k+'_right']=z[k+'_change_dB']*z.F871_change_dB>0
        z[k+'_right_S24']=z[k+'_change_dB']*z.S24_change_dB>0
        assert ((z[k+'_right']==z[k+'_right_S24'])|~z.eligible).all()
    z['same_direction']=z.T_change_dB*z.F_change_dB>0
    z['prediction_over_half']=(z.T_change_dB.abs()>.5)&(z.F_change_dB.abs()>.5)
    z['same_and_over_half']=z.same_direction&z.prediction_over_half
    z['same_wrong']=z.same_direction&~z.T_right
    z['same_wrong_S24']=z.same_direction&~z.T_right_S24
    z['close']=abs(z.T_change_dB-z.F_change_dB)<=.5
    old=pd.read_csv(R13/'R8/change.csv')
    for k in KEY:np.testing.assert_array_equal(old[k],z[k])
    base=old[(old.el_deg!=0)&old.eligible]
    assert len(base)==188 and base.same_direction.sum()==120 and (base.T_right|~base.same_direction).all()
    for k in ['eligible','same_direction','T_right','F871_change_dB','S24_change_dB']:
        z['taper_'+k]=old[k]
    z['matched']=z.eligible&z.taper_eligible
    z['rank_reversed']=z.matched&(z.F871_change_dB*z.taper_F871_change_dB<0)
    return z

def ranking(z,group):
    rows=[]
    for key,v in z.groupby(group):
        for flag in ['all','eligible','both_joint','both_complex','cross','matched','rank_reversed']:
            g=v[v[flag]]
            r=dict(zip(group,key if isinstance(key,tuple) else (key,)))
            r.update(selection=flag,n=len(g),distinct=len(g[g.az_deg<90]))
            assert len(g)==4*r['distinct']
            for k in METHODS:
                off=g[k+'_error_dB'].abs()>3
                off2=g[k+'_error_S24_dB'].abs()>3
                r[k+'_right']=g[k+'_right'].sum()
                r[k+'_off3']=off.sum()
                r[k+'_off3_both']=(off&off2).sum()
                r[k+'_max_dB']=abs(g[k+'_error_dB']).max()
            r.update(same=g.same_direction.sum(),same_wrong=g.same_wrong.sum(),
                     same_wrong_both=(g.same_wrong&g.same_wrong_S24).sum(),
                     same_over_half=g.same_and_over_half.sum(),
                     same_over_half_wrong=(g.same_and_over_half&g.same_wrong).sum(),
                     close=g.close.sum(),close_wrong=(g.close&~g.T_right&~g.F_right).sum())
            for k in TRIAL:
                r[k+'_same_off3']=(g.same_direction&(g[k+'_error_dB'].abs()>3)).sum()
            rows.append(r)
    return pd.DataFrame(rows)

def run(draw):
    rows=[];parts=[];times=[];fields={};profiles=[]
    for case in ('A','B'):
        data,cost,profile=measure(case)
        fields[case]=data
        profiles.append(profile)
        t,p=levels(case,data,draw)
        rows.append(t);parts.append(p);times.extend(cost)
    d=pd.concat(rows,ignore_index=True)
    b=pd.concat(parts,ignore_index=True)
    z=changes(d)
    assert len(d)==864 and len(b)==1728 and len(z)==432
    if draw:
        from charts import plot
        plot(z,TAB,'tab');plot(z,TRIAL,'coupled')
    from panel_audit import audit
    a.saved(HERE,"panels.csv",audit(),draw)
    from transfer import compare,tracking,tracking_counts
    exchange,rules,failures=compare(z,R13,R14)
    shifted=tracking(exchange)
    if draw:
        from charts import decision_map
        decision_map(exchange)
        plot(shifted,TAB,"aft_tab",aft=True)
        plot(shifted,TRIAL,"aft_coupled",aft=True)
    from stress import test
    hv,hr=test(fields,z,draw,HERE)
    for fn,v in [('tracking.csv',shifted),('tracking_counts.csv',tracking_counts(shifted,['region'])),
                 ('tracking_cuts.csv',tracking_counts(shifted,['el_deg','pol'])),
                 ('tracking_depth.csv',tracking_counts(shifted,['region','depth_bin'])),
                 ('transfer.csv.gz',exchange),('rules.csv',rules),('failures.csv',failures),
                 ('profiles.csv',pd.concat(profiles,ignore_index=True)),('stress.csv',hv),('stress_counts.csv',hr),('levels.csv.gz',d),('parts.csv.gz',b),('timing.csv',pd.DataFrame(times)),
                 ('methods.csv',score(d,['case'])),('cuts.csv',score(d,['case','el_deg','pol'])),
                 ('depth.csv',score(d,['case','depth_bin'])),('part_counts.csv',score(b,['case','field','region'],TAB)),
                 ('part_depth.csv',score(b,['case','field','depth_bin'],TAB)),
                 ('change.csv',z),('design.csv',ranking(z,['region'])),('design_cuts.csv',ranking(z,['el_deg','pol'])),
                 ('design_depth.csv',ranking(z,['region','depth_bin']))]:
        a.saved(HERE,fn,v,draw)
    print('Verified six tab runs, four coupled runs, signed levels and design changes across three hulls.')

if __name__=='__main__':run('generate' in sys.argv[1:])
