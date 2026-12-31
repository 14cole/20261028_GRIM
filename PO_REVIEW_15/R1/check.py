"""Recompute the comparison and independent checks from the field archives."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from audit import audit,bound,peak
from flux import MODES,spaces

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
R14=BASE/'PO_REVIEW_14/R2'
R13=BASE/'PO_REVIEW_13'
R12=BASE/'PO_REVIEW_12'
ID=['az_deg','el_deg','pol','GHz']
TESTS=['all','stable','eight','components']
SHAPES='TFS'
CONTROLS=['F641','F756','F871','A905','H871','S24','C40','T3']
ANCHORS=['po','option','T','F','TT','TF','TX']

def db(z):
    return 10*np.log10(4*np.pi*abs(z.ravel())**2)

def rms(z):
    return np.sqrt(np.mean(abs(z)**2))

def load(path):
    with np.load(path,allow_pickle=False) as archive:
        return dict(archive)

def controls():
    previous=pd.read_csv(R14/'levels.csv.gz')
    old=pd.read_csv(R12/'R8/controls.csv')
    for k in ID:np.testing.assert_array_equal(old[k],previous[k])
    d=previous[ID+['region','ref_dBsm','depth_dB','depth_bin','range_dB',
                    'eight_range_dB']+TESTS].copy()
    expected=pd.MultiIndex.from_product([np.arange(0,360,5),[-60,0,60],['VV','HH'],[10]])
    assert pd.MultiIndex.from_frame(d[ID]).equals(expected)
    for k in CONTROLS[:6]:
        d[k+'_dBsm']=old[k+'_amp_dBsm']
    for k,p in [('T3','R4/T3'),('C40','R3/chord40')]:
        with np.load(R13/(p+'.npz')) as f:
            d[k+'_dBsm']=db(f['amp'])
    with np.load(R12/'R2/n56.npz') as f:
        ref=f['amp'].ravel()
    np.testing.assert_allclose(db(ref),d.ref_dBsm,atol=1.e-11,rtol=0)
    np.testing.assert_allclose(d.F871_dBsm,d.ref_dBsm,atol=1.e-11,rtol=0)
    c=d[[k+'_dBsm' for k in CONTROLS]].to_numpy()
    np.testing.assert_allclose(np.ptp(c,axis=1),d.eight_range_dB,atol=1.e-11,rtol=0)
    cut=d.groupby(['el_deg','pol']).ref_dBsm
    np.testing.assert_allclose(cut.transform('max')-d.ref_dBsm,d.depth_dB,atol=1.e-11,rtol=0)
    np.testing.assert_array_equal(d.stable,abs(d.S24_dBsm-d.ref_dBsm)<=.5)
    np.testing.assert_array_equal(d.eight,d.eight_range_dB<=.5)
    assert (d[TESTS].sum().to_numpy()==[432,416,292,168]).all()
    d['ref_real_m']=ref.real
    d['ref_imag_m']=ref.imag
    return d,previous,ref

def inputs():
    data={s:load(HERE/f'A_{s}.npz') for s in SHAPES}
    audit_rows=[]
    timing=[]
    fields={}
    currents={}
    for s,x in data.items():
        fine=s=='S'
        np.testing.assert_array_equal(x['root_xyz'],data['T']['root_xyz'])
        n=2232 if fine else 1728
        assert len(x['sides'])==n and x['n_tri']==4176+4*n
        assert x['n_edges']==(19752 if fine else 16728)
        assert x['root_xyz'].shape==(168,2,3)
        assert x['projected_error']<1.e-9 and peak(x['audit'][:,-1])<1.e-9
        assert np.isfinite(x['body_cond']) and x['body_cond']>1
        audit_rows.append(audit('A_'+s,x))
        if fine:
            assert x['window_check']<1.e-13
        else:
            old=load(R14/f'A_{s}.npz')
            for k in ['root_xyz','sides','ratio','points']:
                np.testing.assert_allclose(x[k],old[k],atol=1.e-13,rtol=0)
            # Independent replay of X checks the whole assembly and the
            # field/flux extraction, including correct sector pairing.
            for k in ['X_amp','X_root']:
                err=peak(x[k]-old[k])/peak(old[k])
                assert err<1.e-8
                audit_rows[-1][k+'_relative_replay']=err
            for t in 'TF':
                fields[s+t]=old[t+'_amp'].ravel()
                currents[s+t]=old[t+'_root']
        extra=sum(x[k+'_extra_cpu'].item() for k in spaces(fine))
        common=x['cpu_s'].item()-extra
        assert common>x['assembly']>0
        for kind,sel in spaces(fine).items():
            label=s+kind
            z={k[len(kind)+1:]:v for k,v in x.items() if k.startswith(kind+'_')}
            assert z['dof']==x['n_edges']-(4-len(sel))*n
            assert z['amp'].shape==(72,3,2) and z['root'].shape==(168,18,3,2)
            assert np.isfinite(z['amp']).all() and np.isfinite(z['root']).all()
            np.testing.assert_array_equal(z['amp'],np.tile(z['amp'][:18],(4,1,1)))
            assert max(z['projected'],z['residual'],z['commute'])<1.e-8
            assert 1<z['cond']<1.e15 and z['extra_cpu']>0
            fields[label]=z['amp'].ravel()
            currents[label]=z['root']
            row=dict(method=label,span=12 if fine else 9,patches=n,
                     **{k:x[k].item() for k in ['n_tri','n_edges','assembly','cpu_s',
                          'wall_s','peak_MiB','body_cond','projected_error']},
                     **{k:v.item() for k,v in z.items() if k not in ['amp','root']},
                     table_error=peak(x['audit'][:,-1]),shared_cpu_s=common,
                     only_one_estimate_s=common+z['extra_cpu'].item())
            timing.append(row)
    audit_rows.append(audit('B_geometry',load(R14/'B_geometry.npz')))
    return (pd.DataFrame(audit_rows),pd.DataFrame([bound(data['T'],data['S'])]),
            pd.DataFrame(timing),fields,currents)

def levels(fields):
    controls_table,previous,ref=controls()
    batch=[]
    for label in ['po','option','T','F',*fields]:
        t=controls_table.copy()
        t['method']=label
        if label in fields:
            z=fields[label]
            t['level_dBsm']=db(z)
            t['real_m']=z.real
            t['imag_m']=z.imag
            t['phase_deg']=np.angle(z*ref.conj(),deg=True)
            t['error_mm']=abs(z-ref)*1.e3
            if label+'_dBsm' in previous:
                np.testing.assert_allclose(t.level_dBsm,previous[label+'_dBsm'],atol=1.e-7,rtol=0)
        else:
            t['level_dBsm']=previous[label+'_dBsm']
        for k in CONTROLS:
            t[k+'_dB']=t.level_dBsm-t[k+'_dBsm']
        t['miss_count']=np.sum(abs(t[[k+'_dB' for k in CONTROLS]])>3,axis=1)
        for h in ANCHORS:
            t['delta_'+h+'_dB']=t.level_dBsm-previous[h+'_dBsm']
            t['miss_'+h]=abs(previous[h+'_dB'])>3
        batch.append(t)
    return pd.concat(batch,ignore_index=True)

def score(d,by):
    rows=[]
    for selection in TESTS:
        for keys,t in d[d[selection]].groupby(['method',*by],sort=False):
            z=abs(t.F871_dB)
            miss=z>3
            row=dict(selection=selection,**dict(zip(['method',*by],keys)),
                     n=len(t),miss=miss.sum(),over_half=(z>.5).sum(),
                     median_dB=z.median(),max_dB=z.max(),miss_all8=(t.miss_count==8).sum(),
                     miss_any8=(t.miss_count>0).sum())
            for k in CONTROLS:
                row['miss_'+k]=(abs(t[k+'_dB'])>3).sum()
            for h in ANCHORS:
                m=t['miss_'+h]
                row['gain_'+h]=(m&~miss).sum()
                row['loss_'+h]=(~m&miss).sum()
            rows.append(row)
    return pd.DataFrame(rows)

def pairs(fields,currents):
    # Add a loop and the two charge gradients in either order, then
    # release the final interior flux. Hold each assembly fixed.
    links=[]
    for s in SHAPES:
        for a,b in ['QL','QG','GD','LD','DX','QX']:
            links.append(('space',s+a,s+b))
    for kind in MODES:
        links.append(('surface','T'+kind,'F'+kind))
        links.append(('span','T'+kind,'S'+kind))
    links.extend([('parent',s+'T',s+'F') for s in SHAPES])
    links.extend([('span','TT','ST'),('span','TF','SF')])
    for k in MODES:
        links.append(('replace','TT','T'+k))
        links.append(('replace','FF','F'+k))
        links.append(('replace','ST','S'+k))
        links.append(('replace','SF','S'+k))
    table,_,_=controls()
    batch=[]
    for kind,a,b in links:
        x,y=fields[a],fields[b]
        J,K=currents[a],currents[b]
        flux=np.linalg.norm(J-K,axis=0)/np.linalg.norm(J,axis=0)
        rel=np.tile(flux,(4,1,1)).ravel()
        t=table[ID+['region','ref_dBsm','eight_range_dB','depth_dB','eight','components']].copy()
        t['kind']=kind
        t['first']=a
        t['second']=b
        t['first_dBsm']=db(x)
        t['second_dBsm']=db(y)
        t['change_dB']=db(y)-db(x)
        t['first_depth_dB']=np.tile(db(x).reshape((72,6)).max(0),72)-db(x)
        t['depth_bin']=np.minimum(30,10*np.floor(t.first_depth_dB/10)).astype(int)
        t['phase_deg']=np.angle(y*x.conj(),deg=True)
        t['movement_mm']=1.e3*abs(y-x)
        t['flux_rel']=rel
        t['first_miss']=abs(t.first_dBsm-t.ref_dBsm)>3
        t['second_miss']=abs(t.second_dBsm-t.ref_dBsm)>3
        batch.append(t)
    return pd.concat(batch,ignore_index=True)

def summary(d,by):
    rows=[]
    for keys,t in d.groupby(['kind','first','second',*by],sort=False):
        z=abs(t.change_dB)
        a,b=t.first_miss,t.second_miss
        close=z<=.5
        rows.append(dict(**dict(zip(['kind','first','second',*by],keys)),n=len(t),
                         over3=(z>3).sum(),over_half=(z>.5).sum(),median_dB=z.median(),
                         max_dB=z.max(),median_flux=t.flux_rel.median(),
                         rms_mm=rms(t.movement_mm),gain=(a&~b).sum(),loss=(~a&b).sum(),
                         close=close.sum(),close_both_miss=(close&a&b).sum(),
                         close_both_miss_eight=(close&a&b&t.eight).sum()))
    return pd.DataFrame(rows)

def outputs():
    audits,geometry,timing,fields,currents=inputs()
    d=levels(fields)
    p=pairs(fields,currents)
    sl=d[d.method=='SL']
    assert len(sl)==432 and (abs(sl.F871_dB)>3).sum()==24
    assert (sl.miss_count==8).sum()==20 and (sl.miss_count>0).sum()==36
    assert (sl.loc[sl.eight,'miss_count']==0).all()
    assert sl.loc[abs(sl.F871_dB)>3,'depth_bin'].eq(10).all()
    assert (abs(p[(p['first']=='ST')&(p.second=='SF')].change_dB)>3).sum()==196
    # Check the diagonal comparison independently, look by look.
    surface=p[p.kind=='surface']
    assert len(surface)==432*len(MODES)
    assert (surface.first_miss==surface.second_miss).all()
    assert abs(surface.change_dB).max()<.162
    for label,count in zip(MODES,[124,100,108,140,132]):
        assert surface[surface['first']=='T'+label].first_miss.sum()==count
    point=d[(d.az_deg==55)&(d.el_deg==60)&(d.pol=='HH')&d.method.isin(['TG','FG'])]
    assert len(point)==2 and point.eight.all() and point.depth_dB.max()<1.e-9
    assert point.F871_dB.max() < -26.33
    return {'timing.csv':timing,'audit.csv':audits,'geometry.csv':geometry,
            'levels.csv.gz':d,'scores.csv':score(d,[]),
            'score_cuts.csv':score(d,['el_deg','pol']),
            'score_depth.csv':score(d,['depth_bin']),
            'changes.csv.gz':p,'summary.csv':summary(p,[]),
            'regions.csv':summary(p,['region']),'cuts.csv':summary(p,['el_deg','pol']),
            'depth.csv':summary(p,['depth_bin'])}

def main(write):
    results=outputs()
    for name,d in results.items():
        f=HERE/name
        if write:d.to_csv(f,index=False)
        else:
            old=pd.read_csv(f)
            pd.testing.assert_frame_equal(old,d,check_dtype=False,rtol=1.e-8,atol=2.e-10)
    if write:
        from plots import render
        render(results,HERE)
    else:
        from PIL import Image
        for name in ['surface','span','T','F','S','parents','patterns']:
            with Image.open(HERE/(name+'.png')) as im:im.verify()
    print('Checked three assemblies, five symmetric spaces, two diagonal controls, both span grids, eight controls and eight corner orderings.')

if __name__=='__main__':
    assert sys.argv[1:] in [[],['generate']]
    main(len(sys.argv)>1)
