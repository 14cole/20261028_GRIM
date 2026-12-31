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
    def read(i,name):return pd.read_csv(P/f'R{i}'/(name+'.csv.gz'))
    def equal(x,y):np.testing.assert_array_equal(x,y)
    def match(x,y):np.testing.assert_allclose(x,y,atol=1.e-8,rtol=0)
    key=['az_deg','el_deg','pol']
    a=read(1,'levels')
    for i,count in [(1,2),(5,3),(7,4)]:
        v=read(i,'levels')
        d=read(i,'paired')
        m=read(i,'changes')
        assert len(v)==count*432*6 and len(d)==count*432*3
        assert len(m)==count*(count-1)*432*3
        pd.testing.assert_frame_equal(a,v[v.stage.isin(['base','higher'])].reset_index(drop=True))
        for (_,stage),q in d.groupby(['method','stage']):
            for c in 'AB':
                s=v[(v.case==c)&(v.stage==stage)&(v.method==q.method.iloc[0])]
                equal(s[key],q[key])
                match(s.level_dBsm,q[c+'_dBsm'])
                match(s.delta_dB,q[c+'_error_dB'])
            match(q.B_dBsm-q.A_dBsm,q.change_dB)
            match(q.B_error_dB-q.A_error_dB,q.delta_dB)
            equal(q.over3,q.delta_dB.abs()>3)
            equal(q.right,q.F871_change_dB*q.change_dB>0)
            assert q.eligible.sum()==296
        j=read(i,'joint')
        g=d[d.method.isin(['T12','G12'])].groupby(key,sort=False)
        equal(j.all_right,g.right.min())
        equal(j.change_pass,~g.over3.max())
        equal(j.level_pass,g.levels_pass.min())
        match(j.min_cross,g.B_dBsm.min()-g.A_dBsm.max())
        match(j.max_cross,g.B_dBsm.max()-g.A_dBsm.min())
        equal(j.cross_signal,(j.min_cross>.5)|(j.max_cross<-.5))
        for (case,stage1,stage2,method),q in m.groupby(['case','first','second','method']):
            s=v[(v.case==case)&(v.method==method)]
            x=s[s.stage==stage1].reset_index(drop=True)
            y=s[s.stage==stage2].reset_index(drop=True)
            equal(x[key],q[key]);equal(y[key],q[key])
            match(q.delta_dB,y.delta_dB-x.delta_dB)
            equal(q.gained,x.over3&~y.over3)
            equal(q.lost,~x.over3&y.over3)
    print('Checked common fields, design comparisons, joint screens and integration steps.')
    freq=read(6,'levels')
    inside=read(4,'levels')
    control=read(6,'controls')
    ref=read(3,'levels')
    for (f,m),v in freq.groupby(['GHz','method']):
        p=inside[(inside.GHz==f)&(inside.method==m)]
        assert len(p)==len(v)==432
        equal(v[key],p[key])
        match(v.level_dBsm,p.level_dBsm);match(v.ref_dBsm,p.ref_dBsm)
        match(v.fit_dBsm,p.W1_dBsm);equal(v.over3,p.over3)
    for tag,test in [('low','down'),('high','up')]:
        for label,method in [('plain','plain'),('fit','w1')]:
            q=ref[(ref.test==test)&(ref.field=='total')&(ref.method==method)]
            r=control[(control.tag==tag)&(control.method==label)]
            assert len(q)==len(r)==432
            equal(q[key],r[key])
            match(q.signed_dB,r.delta_dB)
            for name,field in [('first','ref_dBsm'),('second','level_dBsm')]:
                z=q[name+'_real_m']+1j*q[name+'_imag_m']
                match(10*np.log10(4*np.pi*abs(z)**2),r[field])
    print('Checked all shared frequency controls, complex levels and interior comparisons.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions to verify these results.')
    files()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for i in range(1,8):
        subprocess.run([sys.executable,'-B',P/f'R{i}/check.py'],env=env,check=True)
    cross()
    print('All seven Round 17 reports verified.')
