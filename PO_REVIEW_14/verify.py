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
    def csv(i,filename):return pd.read_csv(P/f'R{i}'/filename)
    levels=csv(1,'levels.csv.gz')
    trial=csv(5,'levels.csv.gz')
    pd.testing.assert_frame_equal(levels[levels.method=='Q346'].reset_index(drop=True),
                                  trial[trial.method=='Q346'].reset_index(drop=True))
    assert not trial[(trial.part=='total')&(trial.method=='Weight 1')].over3.any()
    assert len(trial[(trial.part=='total')&(trial.method=='Weight 1')])==864
    a=csv(3,'paired.csv.gz')
    b=csv(4,'change.csv')
    for key in ['az_deg','el_deg','pol']:np.testing.assert_array_equal(a[key],b[key])
    np.testing.assert_array_equal(a.cone_eligible,b.eligible)
    np.testing.assert_array_equal(a.common,b.matched)
    np.testing.assert_array_equal(a.common & a.ogive_opposite,b.rank_reversed)
    for mesh in ['F871','S24']:
        np.testing.assert_allclose(a['cone_'+mesh+'_change_dB'],b[mesh+'_change_dB'],rtol=0,atol=1.e-10)
    r=csv(6,'levels.csv.gz')
    q=r[(r.method=='Q246')&(r.part=='total')]
    level=10*np.log10(4*np.pi*abs(np.load(P/'R3/A_F871.npz')['bare'])**2)
    np.testing.assert_allclose(q.level_dBsm,level.ravel(),atol=1.e-8,rtol=0)
    for h in 'TF':
        u=np.load(P/f'R2/A_{h}.npz')
        assert 'T_amp' in u and 'F_amp' in u
    print('Checked the shared electric controls, cone amplitudes and design selections.',flush=True)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Verification needs Python assertions enabled.')
    files()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for i in range(1,7):
        subprocess.run([sys.executable,'-B',P/f'R{i}/check.py'],env=env,check=True)
    cross()
    print('All six Round 14 reports verified.')
