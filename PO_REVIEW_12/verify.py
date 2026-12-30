"""Run every check on the saved fields. No compiler, network or solver runs."""
from pathlib import Path
from zipfile import ZipFile
import re
import subprocess
import sys
import numpy as np
import pandas as pd
from PIL import Image

ROOT=Path(__file__).resolve().parent

def check_files():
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
        with ZipFile(path) as z:
            assert z.testzip() is None,path
    figures=list(ROOT.rglob('*.png'))
    for path in figures:
        with Image.open(path) as picture:
            assert picture.width>800 and picture.height>300,path
            picture.verify()
    print('Verified report links, syntax,',len(archives),'archives and',len(figures),'plots.',flush=True)

def cross_check():
    bare=[('R1/replay32','frozen32'),('R2/n40','frozen40'),('R2/n48','frozen48'),
          ('R2/n56','frozen56'),('R5/aft','aft'),('R7/span24','frozen56')]
    err=0
    for grid,name in bare:
        with np.load(ROOT/(grid+'.npz')) as f, np.load(ROOT/'R3'/(name+'.npz')) as b:
            assert f['intervals']==b['meridian'] and f['M']==b['M']==96
            assert f['drive_order']==b['drive_order']==4 and f['root_edges']==264
            np.testing.assert_array_equal(f['rule'],[2,4,6])
            np.testing.assert_array_equal(f['rule'],b['rule'])
            for x,y in [('bare','bare'),('bare_modes','orders')]:
                err=max(err,float(np.max(abs(f[x]-b[y]))))
            assert err<1.e-12
    print(f'Maximum bare amplitude or paired order discrepancy {err:.3g} m.',flush=True)
    t=pd.read_csv(ROOT/'R8/controls.csv')
    assert t.shape[0]==432 and t[t.el_deg==0].historical.all()
    o=t[t.el_deg!=0]
    assert list(o[['forward','aft','order','six','joint','amplitude','both','historical']].sum())==[260,240,188,152,24,16,12,0]
    report=(ROOT/"R8/README.md").read_text(encoding="utf-8")
    labels=["forward","aft","order","six","joint","amplitude","both"]
    assert "|Oblique only|"+"|".join(map(str,o[labels].sum()))+"|" in report
    orig=pd.read_csv(ROOT/"R2/coverage.csv").query("group=='oblique'")
    assert list(orig[["full","all_fields","complex_check"]].sum())==[260,168,104]
    h=o[o.joint]
    assert (h.el_deg==-60).all() and h.pol.eq('HH').all()
    d=pd.read_csv(ROOT/'R8/levels.csv.gz')
    v=d[d.method=='option']
    assert v[v.joint].gained_all.sum()==0
    assert list(v[v.six][['po_miss','miss','gained','lost','gained_all','lost_all']].sum())==[76,56,32,12,28,12]
    print('Verified coverage and pass changes against the round summary.',flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use Python without -O to keep checks enabled.')
    check_files()
    cross_check()
    for i in range(1,10):
        script=ROOT/f'R{i}'/('verify.py' if i==9 else 'check.py')
        subprocess.run([sys.executable,'-B',script],check=True)
    print('All nine Round 12 reports verified.')
