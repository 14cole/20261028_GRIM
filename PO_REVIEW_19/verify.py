"""Verify stored results in an exported review tree with no GRIM installation."""
from pathlib import Path
import os,re,subprocess,sys
from zipfile import ZipFile
from PIL import Image
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent

def files():
    for page in P.rglob('*.md'):
        for link in re.findall(r'\]\(([^)#]+)',page.read_text(encoding='utf-8')):
            if not link.startswith(('http://','https://')):
                assert (page.parent/link).exists(),(page,link)
    for path in P.rglob('*.py'):compile(path.read_bytes(),str(path),'exec')
    for path in P.rglob('*.sh'):subprocess.run(['bash','-n',path],check=True)
    a=list(P.rglob('*.npz'))
    for path in a:
        with ZipFile(path) as z:assert z.testzip() is None,path
    images=list(P.rglob('*.png'))
    for path in images:
        with Image.open(path) as picture:
            assert picture.width>500 and picture.height>250,path
            picture.verify()
    print('Checked local links, syntax,',len(a),'archives and',len(images),'plots.',flush=True)

def cross():
    def read(i,name):
        return pd.read_csv(P/f'R{i}'/(name+'.csv.gz'))
    def eq(a,b):
        np.testing.assert_array_equal(a,b)
    def match(a,b):
        np.testing.assert_allclose(a,b,rtol=1.e-10,atol=1.e-8)
    def db(u):
        return 10*np.log10(4*np.pi*np.abs(u.ravel())**2)
    keys=['az_deg','el_deg','pol']
    old=read(1,'paired')
    earlier=read(3,'paired')
    assert len(old)==432 and len(earlier)==2592
    for (k,v),x in earlier.groupby(['method','variant'],sort=False):
        eq(x[keys],old[keys])
        eq(x.eligible,old.eligible)
        eq(x.old_stable,old.four_stable)
        eq(x.clear_sign,old.all_clear)
        eq(x.close6,old.six_close)
        match(x.min_dB,old.all_min_dB)
        match(x.max_dB,old.all_max_dB)
        for t,r in [('coarse','F871'),('span','S24'),('ref','Q192'),('fit','fit192'),
                    ('old_fit','fit16'),('span_fit','fit24')]:
            for h in ['A_dBsm','C_dBsm','change_dB']:
                match(x[t+'_'+h],old[r+'_'+h])

    d=pd.concat([read(i,'levels') for i in [3,4,5]],ignore_index=True)
    group=['tag','method','variant']
    assert len(d)==8*432*6 and not d.duplicated(group+keys).any()
    levels={}
    for (t,k,v),x in d.groupby(group,sort=False):
        eq(x[keys],old[keys])
        levels[t,k,v]=x.reset_index(drop=True)
        match(x.level_dBsm,np.tile(x.level_dBsm[:108],4))
        match(x.level_dBsm,db((x.real_m+1j*x.imag_m).to_numpy()))
        match(x.ref_dBsm,db((x.real_ref_m+1j*x.imag_ref_m).to_numpy()))
        match(x.delta_dB,x.level_dBsm-x.ref_dBsm)
        match(x.depth_dB,x.groupby(['el_deg','pol']).ref_dBsm.transform('max')-x.ref_dBsm)
        eq(x.ref_miss,abs(x.delta_dB)>3.)
        eq(x.gain,(abs(x.plain_dBsm-x.ref_dBsm)>3.)&~x.ref_miss)
        eq(x.loss,(abs(x.plain_dBsm-x.ref_dBsm)<=3.)&x.ref_miss)
        ctrl=P/'R1'/(t+'.npz') if t in ('A','C') else P/'R2'/(t+'b.npz')
        with np.load(ctrl) as a:
            match(x.ref_dBsm,db(a['amp'][0]))
            match(x.fit_dBsm,db(a['amp'][2]))
    for (k,v),x in earlier.groupby(['method','variant'],sort=False):
        match(x.A_dBsm,levels['A',k,v].level_dBsm)
        match(x.C_dBsm,levels['C',k,v].level_dBsm)
        match(x.ref_error_dB,levels['C',k,v].delta_dB-levels['A',k,v].delta_dB)

    with np.load(P/'R4/D5.npz') as a:
        for t in ['D3','D7','S5','O5','K5']:
            with np.load(P/('R4' if t[0]=='D' else 'R5')/(t+'.npz')) as b:
                for name in ['root_xyz','mask','modes','orders','labels','variants']:
                    eq(a[name],b[name])
                # Sorting edges by physical coordinates changes their IDs when
                # a fin moves. Check the complete signed incidence permutation.
                left=a['ed']
                right=b['ed']
                ids=np.zeros(1+int(a['N']),dtype=int)
                ids[abs(left)]=np.sign(left)*right
                eq(np.sort(abs(ids)),np.arange(len(ids)))
                eq(ids[abs(left)]*np.sign(left),right)
                eq(ids[abs(a['root'])]*np.sign(a['root']),b['root'])
                eq(a['t'][:4176],b['t'][:4176])
                eq(a['loc'][:79],b['loc'][:79])
                assert np.array_equal(a['t'][4176:],b['t'][4176:])==(t[0]=='D')
    third=read(7,'trials')
    assert len(third)==5184
    with np.load(P/'R7/D7c.npz') as fine:
        assert fine['panels']==59520 and fine['MHz']==7000
        for (k,v,g),q in third.groupby(['method','variant','grid'],sort=False):
            x=levels['D7',k,v]
            eq(q[keys],x[keys])
            match(q.level_dBsm,x.level_dBsm)
            eq(q.ab_close,x.close)
            previous_col='ref' if g=='b' else 'other'
            new='other' if g=='b' else 'ref'
            match(q[previous_col+'_dBsm'],x.ref_dBsm)
            match(q[new+'_dBsm'],db(fine['amp'][0]))
            match(q[('other_fit' if g=='b' else 'fit')+'_dBsm'],db(fine['amp'][2]))
    tests=read(5,'screen')
    assert len(tests)==31104
    for (t,s,h),q in tests.groupby(['tag','scope','screen'],sort=False):
        eq(q[keys],old[keys])
        settings=[s] if s!='both' else ['W1','strong']
        x=[levels[t,k,v] for k in ['T12','G12'] for v in settings]
        a=np.stack([b.level_dBsm.to_numpy() for b in x])
        match(q.spread_dB,a.max(0)-a.min(0))
        eq(q.any_fail,np.any([b.ref_miss for b in x],axis=0))
        eq(q.any_control,np.any([~b.all_pass for b in x],axis=0))
        eq(q.one_fails_all,np.any([b.all_miss for b in x],axis=0))
        eq(q.missed,q.accepted&q.any_fail)
        eq(q.false_alarm,~q.accepted&~q.any_fail)

    pairs=read(6,'paired')
    c=read(2,'paired')
    assert len(pairs)==23328 and len(c)==1296
    for (tag,k,v),q in pairs[pairs.width_deg==0].groupby(['case','method','variant'],sort=False):
        a=levels['D5',k,v]
        b=levels[tag+'5',k,v]
        ref=c[c.case==tag]
        eq(q[keys],a[keys])
        eq(q[keys],ref[keys])
        eq(q.eligible,ref.eligible)
        match(q.D_dBsm,a.level_dBsm)
        match(q.X_dBsm,b.level_dBsm)
        match(q.ordinary_error_dB,b.delta_dB-a.delta_dB)
        match(q.fit_error_dB,b.fit_delta_dB-a.fit_delta_dB)
    print('Matched 20,736 trial levels, 31,104 flags and 10,368 single-look changes across the reports.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions to verify these results.')
    files()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for i in range(1,8):
        subprocess.run([sys.executable,'-B',P/f'R{i}/check.py'],env=env,check=True)
    cross()
    print('All seven Round 19 reports verified.')
