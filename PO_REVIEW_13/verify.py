"""Check every saved result from the review checkout, without field solves."""
from pathlib import Path
from zipfile import ZipFile
from PIL import Image
import os,re,subprocess,sys
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
def files():
    for page in ROOT.rglob('*.md'):
        for name in re.findall(r'\]\(([^)#]+)',page.read_text(encoding='utf-8')):
            if not name.startswith(('http://','https://')):
                assert (page.parent/name).exists(),(page,name)
    for path in ROOT.rglob('*.py'):
        compile(path.read_bytes(),str(path),'exec')
    for path in ROOT.rglob('*.sh'):
        subprocess.run(['bash','-n',path],check=True)
    archives=list(ROOT.rglob('*.npz'))
    for path in archives:
        with ZipFile(path) as z:assert z.testzip() is None,path
    figures=list(ROOT.rglob('*.png'))
    for path in figures:
        with Image.open(path) as picture:
            assert picture.width>500 and picture.height>250,path
            picture.verify()
    print('Verified report links, syntax,',len(archives),'archives and',len(figures),'plots.',flush=True)

def cross():
    a=pd.read_csv(ROOT/'R4/roots.csv')
    assert list(a[a.el_deg!=0][['total','joint','complex','both']].sum())==[148,24,16,12]
    d=pd.read_csv(ROOT/'R8/design.csv')
    for k,n in [('eligible',188),('eight_joint',12)]:
        assert d[(d.selection==k)&(d.region=='oblique')].n.item()==n
    cols=['po_right','option_right','po_off3','option_off3']
    f=pd.read_csv(ROOT/'R5/ranking.csv').rename(columns={'po_over3':'po_off3','option_over3':'option_off3'})
    for s in ['eligible','both_joint','historical_joint','historical_complex']:
        x=f[(f.selection==s)&(f.field=='amp')&(f.region=='oblique')]
        y=d[(d.selection==s)&(d.region=='oblique')]
        np.testing.assert_array_equal(x[cols].to_numpy(),y[cols].to_numpy())
    counts=pd.read_csv(ROOT/'R8/methods.csv')
    z=counts[(counts['case']=='B')&(counts.selection=='stable')].iloc[0]
    assert (z.n,z.po_miss,z.option_miss,z.T_miss,z.F_miss)==(396,126,108,76,112)
    t=pd.read_csv(ROOT/'R9/summary.csv')
    assert t[t.component=='total'].over_three.tolist()==[72,216]
    b=pd.read_csv(ROOT/'R10/summary.csv')
    assert b.gain.sum()==0
    print('Verified shared subsets, design counts, whole response and power test.',flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use Python without -O to enable checks.')
    files()
    cross()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    for j in range(1,11):
        subprocess.run([sys.executable,'-B',ROOT/f'R{j}/check.py'],env=env,check=True)
    print('All ten Round 13 reports verified.')
