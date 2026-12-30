"""Offline cross-check of published figures from the stored rows and field arrays."""
import json,sys,subprocess,re
from pathlib import Path
import numpy as np
import pandas as pd

here=Path(__file__).resolve().parent
def table(name):return pd.read_csv(here/name)
def misses(a):return int((abs(a)>3).sum())
def db(a):return 10*np.log10(4*np.pi*abs(a)**2+1e-100)
def check_group(name,values,expected):
    assert tuple(values)==tuple(expected),(name,values,expected)
    print(name,*map(int,values))
if not __debug__:raise RuntimeError('Do not disable assertions')
subprocess.run(['git','diff','--exit-code','c7edff98ee165cc1e925faa015015b7656e497e1','--','GRIM_Backend','tools'],cwd=here.parent,check=True)
for md in here.rglob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)',md.read_text()):
        if '://' not in target and not target.startswith('#'):
            assert (md.parent/target.split('#')[0]).exists(),(md,target)
z=table('R1/levels.csv')
a=z[(z.model=='almond')&z.screen]
check_group('R1 almond screened, EFIE misses, CFIE misses, shared misses',
    [len(a),misses(a.efie_delta),misses(a.cfie_delta),((a.efie_delta.abs()>3)&(a.cfie_delta.abs()>3)).sum()],[1636,22,21,21])
v=table('R1/large/checks.csv')
assert len(v)==888 and v.delta_dB.abs().max()<.000046
totals={3:(68,10,152),5:(39,3,151),10:(15,13,255)}
for f in [3,5,10]:
    p=here/'R1/large'
    d=table(f'R1/large/levels_{f}.csv')
    assert len(d)==288
    cols=[]
    for key in [k for k in d if k.startswith(('EFIE_','CFIE_'))]:
        path=(key.replace('EFIE_','').replace('CFIE_','cf_')+f'_{f}.npz')
        raw=db(np.load(p/path)['amp'][...,:2]).ravel()
        np.testing.assert_allclose(raw,d[key],rtol=0,atol=1e-10)
        if f==10 or key!='EFIE_21':cols.append(raw)
    np.testing.assert_allclose(np.ptp(cols,axis=0),d.range_dB,atol=1e-10)
    po=db(np.load(here.parent/f'PO_REVIEW_2/R4/PO_{f}.npy')).ravel()
    np.testing.assert_allclose(po-d.reference_dBsm,d.delta_dB,atol=1e-10)
    assert np.array_equal(d.within_half,d.range_dB<=.5)
    check_group(f'R1 {f} GHz within range, >3 dB in subset, >3 dB all',
                [d.within_half.sum(),misses(d[d.within_half].delta_dB),misses(d.delta_dB)],totals[f])
pair=table('R1/large/matched.csv')
assert np.array_equal(pair.paired,(pair.range_dB_3<=.5)&(pair.range_dB_5<=.5))
q=pair[pair.paired]
check_group('R1 matched n, misses at 3 and 5 GHz, smaller error at 5 GHz',
            [len(q),misses(q.delta_dB_3),misses(q.delta_dB_5),(abs(q.delta_dB_5)<abs(q.delta_dB_3)).sum()],[25,6,3,12])
for folder,n in [('evidence',8),('combined',2)]:
    q=json.loads((here/f'R2/{folder}/observations.json').read_text())['status']
    check_group('R2 '+folder+' fail, pass',[list(q.values()).count(k) for k in ['FAIL','PASS']],[n,15-n])
v=table('R3/levels.csv')
q=v[(v.method=='full')&v.settled.eq(1)]
check_group('R3 eligible, held out, >0.5 dB',[len(q),(q['shape']!='single').sum(),(abs(q.error_dB)>.5).sum()],[2367,1563,0])
q=table('R3_ghost/convergence.csv')
q=q[(q.n==96)&(q.gap_mm==4)&(q.component=='current')]
assert q[q.error<.01].m.min()==32
q=table('R3_transfer/summary.csv')
q=q[q.n.eq(96)]
check_group('R3 feedback n, >0.5 dB with and without feedback',
 [q[q.method=='M40']['count'].sum(),q[q.method=='M40'].over_half.sum(),q[q.method=='one_pass'].over_half.sum()],[576,0,81])
for case,col,count,expected in [('IVB','diff_IVA_m1',2166,1811),('AA','diff_po_AA',2888,1615)]:
    q=table(f'R4/{case}_levels.csv')
    q=q[q.GHz<=10]
    check_group('R4 '+case+' n, differences, UT misses',[len(q),misses(q[col]),misses(q.diff_archie)],[count,expected,97])
q=table('R5/evidence/summary.csv')
q=q[q.test.str.match('^[ABC][+-]|^R8_')]
check_group('R5 joint n, stock and trial >3 dB',[q.n.sum(),q.stock_over_3dB.sum(),q.trial_over_3dB.sum()],[2232,79,0])
q=table('R6/comparisons.csv.gz')
for w,n,correct in [(0,500,172),(30,249,0)]:
    a=q[q.selected&(q.width==w)]
    check_group('R6 selected, correct at width '+str(w),[len(a),((a.po_AA_open-a.po_AA_closed)*(a.m1_open-a.m1_closed)>0).sum()],[n,correct])
q=table('R7/geometry.csv')
q=q[q.group=='held_out']
check_group('R7 new cases, radii >1% stock and trial',[sum(q.trial==0),*[sum(x.error_pct.abs()>1) for _,x in q.groupby('trial')]],[120,5,0])
q=table('R7/reference/levels.csv')
a=q[q.screen]
assert len(q)==360 and np.array_equal(q.screen,q.spread<=.5)
check_group('R7 eligible, stock and trial >3 dB',[len(a),misses(a.stock_delta),misses(a.trial_delta)],[62,22,24])
q=table('R8/levels.csv')
assert len(q)==816 and (q.saved_dBsm-q.plotted_dBsm).abs().max()<1e-10
print('R8',len(q),'plotted values verified')
q=table('R9/selected.csv')
check_group('R9 n, stock and trial shifts',[len(q),misses(q.delta_dB),misses(q.trial_delta_dB)],[308,22,0])
q=table('R9/ties/summary.csv')
check_group('R9 n, stock, original trial, tie trial',q[['n','stock_over3','signed_over3','pair_over3']].sum(),[272,9,1,0])
print('Saved results agree. This checks the reports only. Run R2/run.py to test application behavior.')
