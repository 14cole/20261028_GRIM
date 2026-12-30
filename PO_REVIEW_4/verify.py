"""Offline review checks from the branch root. No GRIM imports or writes."""
from pathlib import Path
import re
import subprocess
import sys
import zipfile
import numpy as np
import pandas as pd

here=Path(__file__).resolve().parent
repo=here.parent
def check(*cmd):
    subprocess.run(cmd,cwd=repo,check=True)
def read(path):
    return pd.read_csv(here/path)

def totals(path,key,cols):
    x=read(path)
    return {k:tuple(v) for k,v in x.groupby(key)[cols].sum().iterrows()}

def main():
    check('git','diff','--exit-code','c7edff98ee165cc1e925faa015015b7656e497e1','--','GRIM_Backend','tools')
    check('git','apply','--check','PO_REVIEW_4/R1/cutoff.patch','PO_REVIEW_4/R5/split.patch')
    check(sys.executable,'-B',str(here/'R1_new/confirm.py'))
    for page in here.rglob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',page.read_text()):
            if not link.startswith(('https://','#')):
                assert (page.parent/link.split('#')[0]).exists(),(page,link)
    for script in here.rglob('*.sh'):
        check('bash','-n',str(script))
    for script in here.rglob('*.py'):
        compile(script.read_bytes(),str(script),'exec')
    traces=list(here.rglob('*.npz'))
    for file in traces:
        with zipfile.ZipFile(file) as z:
            assert z.testzip() is None,file
    assert totals('R1/evidence/summary.csv','mode',['n','over3','over1e6th'])=={
           'stock':(3456,99,2304),'round3':(3456,20,792),'candidate':(3456,0,0)}
    assert totals('R5/evidence/summary.csv','mode',['n','over3','over_1e6th'])=={
           'cutoff':(2160,0,310),'combined':(2160,0,0)}
    for name,scope,expect in [('changes','all',[(144,8,0),(144,8,0)]),
                                ('levels','screened',[(246,64,60),(246,70,70)])]:
        t=read('R3/'+name+'_summary.csv')
        assert [tuple(x) for x in t[(t.set==scope)&(t.pol=='both')].groupby('bounce')[
           ['looks','checked_miss','taper_miss']].sum().to_numpy()]==expect
    for path,methods in [('R4',dict(coupled=0,unconstrained=133,node_only=10,piece20=267,piece36=218)),
                          ('R6',dict(r2=0,short30=594,short40=432,short50=123,bare=816))]:
        x=read(path+'/summary.csv')
        if path=='R4':
            x=x[x.cut=='elevation']
        z=x[x.scope=='all'].groupby('method')['misses_gt3' if path=='R4' else 'over3'].sum()
        for k,v in methods.items():assert z[k]==v,(k,z[k])
    for path,expect in [('R2',(2592,2577,518,0,2577,2569)),('R7',(864,821,199,1,820,806))]:
        frames=read(path+'/levels.csv')
        a=frames[frames.screened]
        assert (len(frames),len(a),sum(abs(frames.blocked_dB)>3),sum(abs(frames.joined_dB)>3),
                sum(abs(a.joined_dB)<=.5),sum(a.worst_vs_four_dB<=.5))==expect
        for (key,f),df in frames.groupby(['shape','GHz']):
            assert len(df)==432 and not df.duplicated(['az_deg','el_deg','pol']).any()
            def levels(stem,label,idx=None):
                with np.load(here/path/(stem+'.npz')) as w:
                    z=w[label]
                    if idx is not None:
                        assert w['mode'][idx]==48
                        z=z[idx]
                return 10*np.log10(4*np.pi*abs(z.ravel())**2)
            d=f'direct_{key}_4_{f}' if path=='R2' else f'direct_4_{f}'
            c=f'coupled_{key}_4_{f}_8_64_pulse' if path=='R2' else f'hybrid_4_{f}'
            r=levels(d,'amp')
            np.testing.assert_allclose(df.ref_dBsm,r,rtol=0,atol=1.e-8)
            for label,col in [('amp','joined_dB'),('free','blocked_dB'),('bare','bare_dB')]:
                np.testing.assert_allclose(df[col],levels(c,label,-2)-r,rtol=0,atol=1.e-8)
            if path=='R7':
                assert df.loc[df.screened,['coupled5_minus_n5_dB','coupled5_minus_n5_flip_dB']].abs().max().max() < .422
                np.testing.assert_allclose(df.coupled5_dBsm,levels(f'hybrid_5_{f}','amp',-2),atol=1.e-8)
                for suffix in ['','_flip']:
                    np.testing.assert_allclose(df['n5'+suffix+'_dBsm'],levels(f'direct_5_{f}'+suffix,'amp'),atol=1.e-8)
    print('Verified R1 through R7, local links, both diffs and',len(traces),'archives. Backend and tools match c7edff98.')

if __name__=='__main__':main()
