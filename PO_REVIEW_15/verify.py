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
    def table(i,name):return pd.read_csv(P/f'R{i}'/name)
    a=table(3,'paired.csv.gz')
    b=table(4,'change.csv')
    d=table(5,'changes.csv.gz')
    base=d[d.method=='plain']
    np.testing.assert_array_equal(a.cylinder_eligible,b.eligible)
    np.testing.assert_array_equal(a.taper_eligible,base.eligible)
    np.testing.assert_array_equal(a.common,b.matched)
    np.testing.assert_array_equal(a.common&a.taper_opposite,b.rank_reversed)
    for grid in ['F871','S24']:
        for case,y in [('taper',base),('cylinder',b)]:
            np.testing.assert_allclose(a[case+'_'+grid+'_change_dB'],y[grid+'_change_dB'],rtol=0,atol=1.e-7)
    t=table(1,'levels.csv.gz')
    t=t[t.method=='T']
    u=table(2,'levels.csv.gz')
    v=table(5,'levels.csv.gz')
    u=u[(u.test=='F871')&(u.method=='plain')]
    v=v[(v.test=='A_order')&(v.method=='plain')]
    for y in [a,b,base,t,u,v]:
        assert len(y)==432
        for k in ['az_deg','el_deg','pol']:np.testing.assert_array_equal(a[k],y[k])
    for k in [u,v]:
        np.testing.assert_allclose(t.ref_dBsm,k.ref_dBsm,rtol=0,atol=1.e-7)
        np.testing.assert_allclose(t.eight_range_dB,k.control_range_dB,rtol=0,atol=1.e-9)
    np.testing.assert_allclose(u.level_dBsm,v.level_dBsm,rtol=0,atol=1.e-10)
    alt=table(6,'levels.csv.gz')
    des=table(6,'changes.csv.gz')
    trial=table(4,'levels.csv.gz')
    for method in ['T','F','po','option','L12','F12','T12','Q12','G12']:
        x=alt[alt.method==method]
        y=des[des.method==method]
        assert len(x)==864 and len(y)==432
        for flag in ['eligible','matched','cross','rank_reversed']:
            np.testing.assert_array_equal(y[flag],b[flag])
        for key in ['az_deg','el_deg','pol','case','stable','both']:
            np.testing.assert_array_equal(x[key],trial[key])
        if method in ['T','F','po','option']:
            np.testing.assert_allclose(x.level_dBsm,trial[method+'_dBsm'],atol=1.e-8,rtol=0)
        for case in 'AB':
            np.testing.assert_allclose(x[x.case==case].level_dBsm,y[case+'_dBsm'],rtol=0,atol=1.e-10)
    print('Checked shared returns, numerical ranges, paired changes and rank reversals.',flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions to verify these results.')
    files()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for i in range(1,7):
        subprocess.run([sys.executable,'-B',P/f'R{i}/check.py'],env=env,check=True)
    cross()
    print('All six Round 15 reports verified.')
