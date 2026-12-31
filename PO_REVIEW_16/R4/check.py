"""Offline audit of the half-taper tab calculations against all four R3 controls."""
import sys
import numpy as np
import pandas as pd
from candidate import HERE,ROOT,RIM,R
sys.path.insert(0,str(ROOT/'PO_REVIEW_12/R2'))
import analyze as a
from classify import changes,ranking,selection,transfer,transfer_count,previous,RULES
from hull_check import audit,check_fin
import stress,interference

TAB=['po','option']
PLAIN=['F871','S24']
FOUR=PLAIN+['fit16','fit24']
FIELDS=['amp','bare','increment']
HALF=1-10**(-.5/20)

def tabs(case):
    times=[];data={}
    for k in ['uniform',*TAB]:
        with np.load(HERE/f'{case}_{k}.npz') as f:v=dict(f)
        np.testing.assert_array_equal(v['az'],a.AZ)
        np.testing.assert_array_equal(v['el'],a.EL)
        assert v['triangles']=={'A':14752,'B':15072}[case] and v['GHz']==10
        assert v['warnings']=='[]' and np.isfinite(v['amp']).all()
        data[k]=dict(amp=v['amp'])
        times.append(dict(case=case,method=k,triangles=int(v['triangles']),cpu_s=float(v['cpu_s']),
                          wall_s=float(v['wall_s']),MiB=float(v['peak_MiB'])))
        np.testing.assert_allclose(v['po'],data['po' if k=='option' else k]['amp'],atol=2.e-12,rtol=0.)
    np.testing.assert_allclose(data['uniform']['amp'],data['po']['amp'],atol=2.e-12,rtol=0.)
    np.testing.assert_allclose(v['amp'],v['po']-v['alone']+v['ghost'],atol=2.e-12,rtol=0.)
    for k,b in zip(TAB,[v['alone'],v['ghost']]):
        data[k].update(bare=b,increment=data[k]['amp']-b)
    np.testing.assert_allclose(data['po']['increment'],data['option']['increment'],atol=2.e-12,rtol=0.)
    np.testing.assert_array_equal(v['axis'],[1,0,0])
    np.testing.assert_allclose(v['foot'],[0,0,0],rtol=0.,atol=1.e-10)
    r,z=v['outline'].T
    # The nose on the submitted STL has 36 straight meridian segments.
    station=np.linspace(1.8288,2.4384,37)
    rho=(R**2+.6096**2)/(2*R)
    radius=np.interp(z,station,R+np.sqrt(rho**2-(station-1.8288)**2)-rho)
    radius=np.where(z<=.254,RIM+(R-RIM)*z/.254,radius)
    for x,y in [(2.4384,0),(1.8288,R),(.254,R),(0,RIM),(0,0)]:
        assert np.min(np.hypot(z-x,r-y))<1.e-10
    np.testing.assert_allclose(r[z>0],radius[z>0],rtol=0,atol=1.e-10)
    assert np.all(r[z==0]<=RIM+1.e-10)
    profile=pd.DataFrame(dict(case=case,radius_m=r,height_m=z,shown=v['shown'].item(),
                              sides=v['sides'].item(),radius_error_m=np.where(z>0,r-radius,0)))
    return data,times,profile

def controls(case,data):
    for k,fit,cells in zip(PLAIN,FOUR[2:],[16,24]):
        with np.load(HERE.parent/f'R3/{case}_{k}.npz') as f:
            assert f['case']==case and f['tag']==case+'_'+k and float(f['MHz'])==10000
            assert f['intervals']==871 and f['span_cells']==cells and f['rim']==RIM
            assert f['panels']=={16:87840,24:89952}[cells] and f['root_edges']==264
            assert f['unknowns']=={16:175584,24:179808}[cells]
            check_fin(f['arm'],case,.5,tab=False)
            meridian=f['meridian'].reshape(-1,3)
            r=np.linalg.norm(meridian[:,:2],axis=1)
            z=meridian[:,2]
            np.testing.assert_allclose([z.min(),z.max(),r[z==0].max(),r.max()],[0,2.4384,RIM,R],
                                       atol=2.e-14,rtol=0)
            aft=(z>0)&(z<=.254)
            np.testing.assert_allclose(r[aft],RIM+z[aft]/15,atol=2.e-14,rtol=0)
            np.testing.assert_array_equal(f['rule'],[2,4,6])
            np.testing.assert_array_equal(f['az'],a.AZ)
            np.testing.assert_array_equal(f['el'],a.EL)
            np.testing.assert_array_equal(f['variants'][2],[1.,1.])
            assert f['roots'].shape==(5,4,66,108) and f['nfit']==48
            assert np.max(f['diag'][:,1])<1.e-7 and np.max(f['fitdiag'][:,1])<1.e-7
            v=f['amp'];b=a.tiles(f['bare'])
            np.testing.assert_array_equal(v,np.tile(v[:,:18],(1,4,1,1)))
            data[k]=dict(amp=v[0],bare=b,increment=v[0]-b)
            data[fit]=dict(amp=v[2])
    np.testing.assert_allclose(data['F871']['bare'],data['S24']['bare'],atol=1.e-12,rtol=0)
    for item in data.values():
        for x in item.values():
            assert x.shape==(72,3,2) and np.isfinite(x).all()
    return data

def levels(case,d,draw):
    tables=[]
    for field in FIELDS:
        tags=TAB+['S24','F871']
        t=a.table(tags,[d[k] for k in tags],field)
        t=t.drop(columns=['all_range_dB','last_range_dB','last_max_phase_deg','last_max_rel'])
        t['case']=case
        t['region']=np.where(t.el_deg==0,'broadside','oblique')
        t['all']=True
        t['range_dB']=abs(t.S24_dB)
        t['relative']=abs(d['S24'][field]/d['F871'][field]-1).ravel()
        t['stable']=t.range_dB<=.5
        for k in TAB:
            t[k+'_miss']=abs(t[k+'_dB'])>3
            t[k+'_miss_S24']=abs(t[k+'_dBsm']-t.S24_dBsm)>3
            db=a.db(d[k][field])
            t[k+'_quarter_dB']=(np.roll(db,-18,axis=0)-db).ravel()
        if field=='amp':
            t['uniform_dBsm']=a.db(d['uniform']['amp']).ravel()
            t['uniform_dB']=t.uniform_dBsm-t.F871_dBsm
            t['uniform_minus_po_dB']=t.uniform_dBsm-t.po_dBsm
            t['uniform_minus_po_m']=abs(d['uniform']['amp']-d['po']['amp']).ravel()
            np.testing.assert_array_equal(t.uniform_dB.abs()>3,t.po_miss)
            for g in FOUR[2:]:
                t[g+'_dBsm']=a.db(d[g][field]).ravel()
                t[g+'_dB']=t[g+'_dBsm']-t.F871_dBsm
                for k in TAB:
                    t[k+'_error_'+g+'_dB']=t[k+'_dBsm']-t[g+'_dBsm']
                    t[k+'_miss_'+g]=abs(t[k+'_error_'+g+'_dB'])>3.
            t['fit_stable']=abs(t.fit16_dBsm-t.fit24_dBsm)<=.5
            t['four_range_dB']=np.ptp(t[[g+'_dBsm' for g in FOUR]].to_numpy(),axis=1)
            t['four_stable']=t.four_range_dB<=.5
        tables.append(t)
        if draw:
            use=(['po'] if field=='increment' else TAB)+['S24','F871']
            label={'po':'PO','option':'GHOST option'}
            a.plot(HERE/f'{case}_{field}.png',[label.get(k,k) for k in use],[d[k] for k in use],field,
                   f'{case}, '+{'amp':'total','bare':'bare hull','increment':'fin increment'}[field])
    for q in tables:
        q['joint']=np.logical_and.reduce([t.stable for t in tables])
        q['both']=q.joint&np.logical_and.reduce([t.relative<=HALF for t in tables])
    return tables[0],pd.concat(tables[1:],ignore_index=True)

def score(d,group,full=True):
    rows=[]
    for key,v in d.groupby(group):
        for sel in ['all','stable','joint','both']+(['fit_stable','four_stable'] if full else []):
            q=v[v[sel]]
            r=dict(zip(group,key if isinstance(key,tuple) else (key,)))
            r.update(selection=sel,n=len(q),max_span_dB=q.range_dB.max())
            for k in TAB:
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
                if full:
                    u=q[k+'_miss_fit16'];w=q[k+'_miss_fit24']
                    r[k+'_miss_fit16']=u.sum()
                    r[k+'_miss_fit24']=w.sum()
                    r[k+'_miss_four']=(m&n&u&w).sum()
                    r[k+'_pass_four']=(~(m|n|u|w)).sum()
                    r[k+'_sensitive']=((m|n|u|w)&~(m&n&u&w)).sum()
            if full:
                sets={k:q[[k+'_miss',k+'_miss_S24',k+'_miss_fit16',k+'_miss_fit24']].to_numpy() for k in TAB}
                r['gain_four']=(sets['po'].all(1)&~sets['option'].any(1)).sum()
                r['loss_four']=(sets['option'].all(1)&~sets['po'].any(1)).sum()
                for k in FOUR:
                    suffix='_miss' if k=='F871' else '_miss_'+k
                    r['gain_'+k]=(q['po'+suffix]&~q['option'+suffix]).sum()
                    r['loss_'+k]=(q['option'+suffix]&~q['po'+suffix]).sum()
            rows.append(r)
    return pd.DataFrame(rows)

def crosscheck(z):
    # R3 computes the comparison subsets from the quadrilateral archives independently.
    p=pd.read_csv(HERE.parent/'R3/paired.csv.gz')
    for k in ['az_deg','el_deg','pol','fit_eligible','four_eligible','four_stable','four_cross']:
        np.testing.assert_array_equal(z[k],p[k])
    for src,dst in [('eligible','half_eligible'),('cross','half_robust'),('all_hulls','three_eligible')]:
        np.testing.assert_array_equal(z[src],p[dst])
    for k in ['A_depth_dB','depth_dB','fit_low_dB','fit_high_dB','four_low_dB','four_high_dB']:
        np.testing.assert_allclose(z[k],p[k],atol=1.e-10,rtol=0)
    for i,k in enumerate(PLAIN):
        for src,dst in [(k,'half_'+k),(FOUR[2+i],'fit_'+k),('taper_'+k,'taper_'+k),('cylinder_'+k,'cylinder_'+k)]:
            np.testing.assert_allclose(z[src+'_change_dB'],p[dst+'_change_dB'],atol=1.e-10,rtol=0)

def run(draw):
    rows=[];parts=[];times=[];profiles=[];archive={}
    for case in ('A','B'):
        data,cost,profile=tabs(case)
        profiles.append(profile)
        archive[case]=controls(case,data)
        t,p=levels(case,archive[case],draw)
        rows.append(t);parts.append(p);times.extend(cost)
    d=pd.concat(rows,ignore_index=True)
    b=pd.concat(parts,ignore_index=True)
    z=changes(d)
    assert len(d)==864 and len(b)==1728 and len(z)==432
    crosscheck(z)
    track=transfer(z)
    history=previous(z)
    shifted=stress.perturb(archive,z,a,draw)
    swaps=interference.decompose(archive,z,a)
    if draw:
        from figures import plot,rule_map,swap_plot
        swap_plot(swaps)
        plot(z,'change')
        plot(track,'tracking',tracking=True)
        rule_map(z)
    results={'geometry.csv':audit(),'profiles.csv':pd.concat(profiles,ignore_index=True),
             'levels.csv.gz':d,'parts.csv.gz':b,'timing.csv':pd.DataFrame(times),
             'methods.csv':score(d,['case']),'cuts.csv':score(d,['case','el_deg','pol']),
             'depth.csv':score(d,['case','depth_bin']),
             'part_counts.csv':score(b,['case','field','region'],False),
             'part_depth.csv':score(b,['case','field','depth_bin'],False),
             'change.csv':z,'design.csv':ranking(z,['region']),
             'design_cuts.csv':ranking(z,['region','el_deg','pol']),
             'design_depth.csv':ranking(z,['region','depth_bin']),
             'history.csv.gz':history,
             'history_counts.csv':selection(history,['hull','region'],['eligible','common'],RULES[:-1]),
             'rules.csv':selection(z,['region']),'rule_cuts.csv':selection(z,['el_deg','pol']),
             'interference.csv.gz':swaps,
             'interference_counts.csv':interference.counts(swaps,['region']),
             'interference_depth.csv':interference.counts(swaps,['region','depth_bin']),
             'interference_cuts.csv':interference.counts(swaps,['el_deg','pol']),
             'stress.csv.gz':shifted,'stress_counts.csv':stress.groups(shifted,['region']),
             'stress_depth.csv':stress.groups(shifted,['region','depth_bin']),
             'stress_cuts.csv':stress.groups(shifted,['el_deg','pol']),
             'tracking.csv.gz':track,'tracking_counts.csv':transfer_count(track,['region']),
             'tracking_depth.csv':transfer_count(track,['region','depth_bin']),
             'tracking_cuts.csv':transfer_count(track,['el_deg','pol'])}
    for name,q in results.items():
        a.saved(HERE,name,q,draw)
    print('Verified six tab runs, four numerical controls, geometry and design decisions on three aft sections.')

if __name__=='__main__':run('generate' in sys.argv[1:])
