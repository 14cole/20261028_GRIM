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
    def read(i,name):return pd.read_csv(P/f'R{i}'/name)
    def equal(x,y):np.testing.assert_array_equal(x,y)
    def match(x,y):np.testing.assert_allclose(x,y,atol=1.e-8,rtol=0)
    a=read(1,'levels.csv.gz')
    b=read(6,'levels.csv.gz')
    s=read(6,'integration.csv.gz')
    for k in ['az_deg','el_deg','pol','region','method','eight','components']:
        equal(a[k],b[k])
        equal(a[k],s[k])
    for k in ['F871_dBsm','S24_dBsm','fit_F871_dBsm','fit_S24_dBsm','eight_range_dB','four_range_dB']:
        match(a[k],b[k])
    match(s.ref_dBsm,a.level_dBsm)
    match(s.level_dBsm,b.level_dBsm)
    match(s.delta_dB,b.delta_dB-a.delta_dB)
    equal(s.gain,a.over3&~b.over3)
    equal(s.loss,~a.over3&b.over3)
    for t,store in [(a,P.parent/'PO_REVIEW_15/R1/A_S.npz'),(b,P/'R2/A_S.npz')]:
        with np.load(store) as z:
            for k in 'TLG':
                v=t[t.method==k+'12']
                match(v.real_m+1j*v.imag_m,z[k+'_amp'].ravel())
    r=read(3,'paired.csv.gz')
    u=read(4,'change.csv')
    f=read(5,'paired.csv.gz')
    g=read(5,'levels.csv.gz')
    for k,v in f.groupby('method',sort=False):
        for name,control in [('eligible','half_eligible'),('cross','half_robust'),
                           ('four_eligible','four_eligible'),('four_cross','four_cross'),('four_stable','four_stable')]:
            equal(v[name],r[control])
            equal(v[name],u[name])
        match(v.F871_change_dB,r.half_F871_change_dB)
        for name in ['po','option','F871','S24','fit16','fit24']:
            match(v[name+'_change_dB'],u[name+'_change_dB'])
        for c in 'AB':
            p=g[(g.method==k)&(g.case==c)]
            match(v[c+'_dBsm'],p.level_dBsm)
            match(v[c+'_error_dB'],p.delta_dB)
        match(v.B_dBsm-v.A_dBsm,v.change_dB)
        match(v.B_error_dB-v.A_error_dB,v.delta_dB)
        equal(v.over3,v.delta_dB.abs()>3)
        equal(v.right,v.change_dB*v.F871_change_dB>0)
    assert len(f)==len(a)==432*21 and len(g)==2*len(f)
    print('Verified matching reference levels, endpoint replays, paired changes and selection masks.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions to verify these results.')
    files()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for i in range(1,7):
        subprocess.run([sys.executable,'-B',P/f'R{i}/check.py'],env=env,check=True)
    cross()
    print('All six Round 16 reports verified.')
