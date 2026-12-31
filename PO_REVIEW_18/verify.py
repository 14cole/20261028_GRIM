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
    def eq(a,b):np.testing.assert_array_equal(a,b)
    def match(a,b):np.testing.assert_allclose(a,b,rtol=1.e-10,atol=1.e-8)
    keys=['az_deg','el_deg','pol']
    d=pd.concat([read(4,'levels'),read(5,'levels')],ignore_index=True)
    assert len(d)==2*3*5*6*432
    p=read(7,'paired')
    steps=read(6,'changes')
    alt=read(6,'settings')
    ctrl=read(2,'paired')
    assert len(ctrl)==432 and len(p)==12960 and len(d)==len(steps)==len(alt)
    levels={}
    marks=keys+['case','method','variant','tag']
    a=d.set_index(marks).sort_index()
    b=alt.set_index(marks).sort_index()
    eq(a.index.to_numpy(),b.index.to_numpy())
    assert not a.index.duplicated().any()
    for k in ['ref_dBsm','level_dBsm','depth_dB','delta_dB','fit_dBsm','body','tipward']:
        match(a[k],b[k])
    for (c,t,k,v),x in d.groupby(['case','tag','method','variant'],sort=False):
        x=x.reset_index(drop=True)
        levels[c,t,k,v]=x
        eq(x[keys],ctrl[keys])
        match(x.delta_dB,x.level_dBsm-x.ref_dBsm)
        match(x.level_dBsm,10*np.log10(4*np.pi*abs(x.real_m+1j*x.imag_m)**2))
        match(x.level_dBsm,np.tile(x.level_dBsm[:108],4))
        eq(x.over3,abs(x.delta_dB)>3)
        eq(x.gain,(abs(x.original_error_dB)>3)&~x.over3)
        eq(x.loss,(abs(x.original_error_dB)<=3)&x.over3)
        eq(x.joint_gain,x.gain&x.body_better&(x.tipward_better if v=='near' else x.fin_better))
        if t=='center':
            match(x.ref_dBsm,ctrl['F871_'+c+'_dBsm'])
            match(x.fit_dBsm,ctrl['fit16_'+c+'_dBsm'])
    for (c,k,v,f,g),x in steps.groupby(['case','method','variant','first','second'],sort=False):
        u=levels[c,f,k,v];w=levels[c,g,k,v]
        eq(x[keys],u[keys])
        match(x.first_dBsm,u.level_dBsm);match(x.second_dBsm,w.level_dBsm)
        match(x.step_error_dB,w.delta_dB-u.delta_dB)
    for (t,k,v),x in p.groupby(['tag','method','variant'],sort=False):
        eq(x[keys],ctrl[keys])
        eq(x.eligible,ctrl.eligible)
        match(x.A_dBsm,levels['A',t,k,v].level_dBsm)
        match(x.C_dBsm,levels['C',t,k,v].level_dBsm)
        match(x.change_dB,x.C_dBsm-x.A_dBsm)
    screen=read(6,'center_agreement')
    for c,n in [('A',4),('C',5)]:
        x=read(n,'center_refinement')
        m=screen[screen.case==c].reset_index(drop=True)
        eq(m[keys],ctrl[keys])
        references=[]
        for k,v in [('Q16','F871'),('Q24','S24'),('fit16','fit16'),('fit24','fit24')]:
            r=ctrl[v+'_'+c+'_dBsm'].to_numpy()
            references.append(r)
            match(m[k+'_dBsm'],r)
            match(x[k+'_dBsm'],np.tile(r,30))
            match(x[k+'_delta_dB'],x.level_dBsm-np.tile(r,30))
        errors=np.abs(np.stack([levels[c,'center',k,'W1'].level_dBsm.to_numpy()
                                for k in ['T12','G12']])[:,None,:]-np.stack(references))
        eq(m.any_miss,errors.max((0,1))>3.)
        match(m.worst_W1_dB,errors.max((0,1)))
        eq(m.one_trial_misses_all,(errors.min(1)>3.).any(0))
        for (k,v),y in x.groupby(['method','variant'],sort=False):
            eq(y[keys],ctrl[keys])
            match(y.level_dBsm,levels[c,'center',k,v].level_dBsm)
            if k in ('T12','G12'):match(m[k+'_'+v+'_dBsm'],y.level_dBsm)
    for t in ['center','low','high']:
        with np.load(P/'R4'/(t+'.npz')) as x,np.load(P/'R5'/(t+'.npz')) as y:
            eq(x['t'][:4176],y['t'][:4176])
            assert not np.array_equal(x['t'][4176:],y['t'][4176:])
            eq(x['root_xyz'],y['root_xyz'])
            eq(x['loc'][:79],y['loc'][:79])
            eq(x['modes'],y['modes'])
            eq(x['orders'],y['orders'])
    print('Verified 77,760 shared levels, all frequency and design changes, controls and mesh invariants.')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions to verify these results.')
    files()
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    for i in range(1,8):
        subprocess.run([sys.executable,'-B',P/f'R{i}/check.py'],env=env,check=True)
    cross()
    print('All seven Round 18 reports verified.')
