"""Offline verification with NumPy and pandas. No application imports or downloads."""
from pathlib import Path
import numpy as np
import pandas as pd
from lips7 import EXTRA
HERE=Path(__file__).resolve().parent
PREV=HERE.parents[1]/'PO_REVIEW_6/R2'
if not __debug__:
    raise RuntimeError('Use Python with assertions enabled.')

def close(a,b):
    np.testing.assert_allclose(np.ravel(a),np.ravel(b),atol=1.e-8,rtol=0)

def read(name):
    return pd.read_csv(HERE/(name+'.csv'))

def amp(path,key):
    with np.load(path,allow_pickle=False) as data:
        return data[key]

def level(a):
    assert np.isfinite(a).all() and (abs(a)>0).all()
    return 10*np.log10(4*np.pi*abs(a)**2)

def geometry():
    for mode in ['new','retry','raw']:
        d=read(mode+'_contacts')
        assert len(d)==401 and d.expected.sum()==222
        assert (d.expected==d.actual).all() and (d.expected==d.grouped_hit).all()
        close(d[d.expected].found_mm,d[d.expected].nearest_mm)
        q=read(mode+'_gaps')
        assert len(q)==9
        close(q.found_mm,q.expected_mm)
        g=read(mode+'_tests')
        assert len(g)==11 and g.ran.sum()==11 and g.errors.sum()==0 and g.failures.sum()==0
    p=read('pressure')
    assert len(p)==4*288
    assert (p.thickness_mm>p.weld_mm).all()
    assert not p.false_hit.any() and not p.list_change.any()
    for tag,(miss,wrong) in {'new':(77,34),'retry':(40,19),'local':(40,19),'raw':(0,0)}.items():
        q=p[p.method==tag]
        assert len(q)==288 and q.expected.sum()==198
        assert q.miss.sum()==miss and q.wrong_place.sum()==wrong
        assert ((q.target_mm<=q.cut_mm)==q.expected).all()
        assert (q.miss==(q.expected & ~np.isfinite(q.found_mm))).all()
        assert (q.wrong_place==(q.expected & np.isfinite(q.found_mm) & (abs(q.target_mm-q.found_mm)>1.e-7))).all()
        if tag=='raw':
            close(q.target_mm,q.found_mm)
            close(q[q.expected].reported_gap_mm,np.where(q[q.expected].gap_mm<=q[q.expected].play_mm,q[q.expected].gap_mm,0.))
        if tag=='new':
            z=q[q.expected & (q.gap_mm==0.)]
            assert ((z.thickness_mm<z.skip_mm)==(z.miss|z.wrong_place)).all()
            z=q[q.expected & (q.gap_mm==.12)]
            assert ((z.prepared_faces==0)==(z.miss|z.wrong_place)).all()
    s=read('short')
    assert s.groupby('method').rim_mm.sum().round(6).to_dict()==dict(local=0,new=1040,raw=0,retry=650,union=0)
    g=read('guard').set_index('method')
    assert 'invalid value' in g.loc['new','error'] and g.loc[['raw','local','retry'],'error'].isna().all()
    p=read('pipes')
    assert len(p)==45
    close(p.rim_mm,np.where((p.method=='new')&(p.wall_mm<.18),p.total_mm,0.))
    b=read('boundary')
    assert len(b)==108
    assert b[b.offset_um<0].retained.all() and not b[b.offset_um>0].retained.any()
    print('R2 contact replay, 72 new assemblies, small steps, pipe rims and three runs of the 11 joint tests passed.')

def fields():
    d=read('levels')
    assert d.groupby('group').size().to_dict()==dict(prior=3168,whole=576,pipe=288,extra=1728)
    assert not d.duplicated(['group','case','bounce','az_deg','pol']).any()
    for (tag,key,bounce),z in d.groupby(['group','case','bounce'],sort=False):
        close(z.az_deg,np.repeat(np.arange(0.,360.,5.),2))
        assert list(z.pol)==['VV','HH']*72
        ref=z.whole_dBsm if tag=='whole' else z.union_dBsm
        close(z.depth_dB,ref.groupby(z.pol).transform('max')-ref)
        close(z.screened,z.range_dB<=.5)
        if tag=='whole':
            data=[]
            for n in range(2 if key=='F' else 3):
                data.extend(level(amp(PREV/f'whole_{key}_{n}.npz','amp')[:,:,0,:2]))
            close(ref,data[-2])
            close(z.range_dB,np.ptp(data[-4:],axis=0))
            close(z.range_all_dB,np.ptp(data,axis=0))
        else:
            close(z.range_dB,abs(z.union_dBsm-z.union_flip_dBsm))
        for mode in ['new','retry','raw','union','union_flip','old']:
            if mode=='old' and tag in ('extra','pipe'):continue
            if tag=='pipe':
                path=HERE/'pipes.npz'
                a=amp(path,mode+'_'+key[4:])
            else:
                path=PREV/'base.npz' if mode=='old' else HERE/(('extra_' if tag=='extra' else '')+mode+'.npz')
                label=f'{key}_{bounce}_'
                a=amp(path,label+'amp')
                close(z[mode+'_repeat_dB'],level(amp(path,label+'batch'))-level(a))
                if tag=='extra' and mode!='union_flip':
                    close(a,amp(HERE/f'time_{mode}.npz',label+'amp'))
            close(z[mode+'_dBsm'],level(a))
            close(z[mode+'_dB'],level(a).ravel()-ref)
    close(d.raw_dBsm,d.retry_dBsm)
    z=d[d.group.isin(['prior','whole'])]
    close(z.raw_dBsm,z.new_dBsm)
    for col in d.filter(like='_repeat_dB'):
        close(d[col].dropna(),np.zeros(d[col].count()))
    for record in read('totals').itertuples():
        q=d[d.group==record.group]
        if record.scope=='screened':q=q[q.screened]
        delta=abs(q[record.method+'_dB'])
        old=abs(q.new_dB)>3
        assert len(q)==record.n and (delta>3).sum()==record.miss
        assert ((delta>3)&~old).sum()==record.loss_vs_new
        assert ((delta<=3)&old).sum()==record.gain_vs_new
    assert (abs(d[d.group=='prior'].old_dB)>3).sum()==143
    assert (abs(d[d.group=='prior'].new_dB)>3).sum()==2
    assert (abs(d[d.group=='extra'].new_dB)>3).sum()==284
    assert (abs(d[d.group=='extra'].raw_dB)>3).sum()==179
    assert (abs(d[d.group=='pipe'].raw_dB)>3).sum()==52
    print('R2 reconstructed 5,760 signed comparison rows with reference spread and depth.')

if __name__=='__main__':
    geometry()
    fields()
