"""totals.py WORK: the numbers quoted in the report, from the recorded runs."""
import json,sys,numpy as np
from pathlib import Path
W=Path(sys.argv[1]);rows=json.load(open(W/'summary.json'));acc=lambda r,a:r.get(a,{}).get('status')=='accepted'
print('cases',len(rows),'| accepted dense',sum(acc(r,'dense') for r in rows),'fmm',sum(acc(r,'fmm') for r in rows),'compressed',sum(acc(r,'compressed') for r in rows))
print('dense accepts, fmm refuses',[r['name'] for r in rows if acc(r,'dense') and not acc(r,'fmm')]);print('fmm accepts, dense refuses',[r['name'] for r in rows if acc(r,'fmm') and not acc(r,'dense')])
print('all refuse',[r['name'] for r in rows if not acc(r,'dense')])
for a in('fmm','compressed'):
    v=sorted(((max(r[a]['vs_dense']),r['name']) for r in rows if acc(r,a) and 'vs_dense' in r[a]),reverse=True);print(a,'accepted vs dense: n',len(v),'worst',v[:4],'above 1e-10',sum(x[0]>1e-10 for x in v),'above 1e-6',sum(x[0]>1e-6 for x in v))
    v=sorted(((max(r[a]['vs_dense']),r['name']) for r in rows if not acc(r,a) and 'vs_dense' in r[a]),reverse=True);print('  gate off: n',len(v),v[:3])
v=[(max(r['fmm']['vs_series'])-max(r['dense']['vs_series']),r['name']) for r in rows if 'vs_series' in r.get('fmm',{}) and 'vs_series' in r['dense']];print('series compared',len(v),'largest excess of FMM over dense',max(v),'dense',max((max(r['dense']['vs_series']),r['name']) for r in rows if 'vs_series' in r.get('dense',{})))
print('series missing',[r['name'] for r in rows if r['group'] in('series','low','large','null') and 'vs_series' not in r['dense']]);print('series uncertainty max',max((r.get('series_uncertainty',0),r['name']) for r in rows if 'vs_series' in r['dense']))
print('reported residual max',max((r['fmm']['residual'],r['name']) for r in rows if acc(r,'fmm')))
B={}
for r in rows:
    if not acc(r,'fmm') or not acc(r,'dense'):continue
    a,d=(np.load(W/'fields'/f"{r['name']}-{k}.npy") for k in('fmm','dense'))
    for c in(0,1):
        L=20*np.log10(abs(d[:,c])/abs(d[:,c]).max());q=a[:,c]/d[:,c]
        for lo,hi in((-20,1),(-40,-20),(-60,-40),(-999,-60)):
            i=(L>lo)&(L<=hi)
            if i.any():b=B.setdefault((lo,hi),[0,0,0,'']);x=abs(20*np.log10(abs(q[i]))).max();b[0]+=int(i.sum());b[2]=max(b[2],float(abs(np.degrees(np.angle(q[i]))).max()));b[1],b[3]=max((b[1],b[3]),(float(x),r['name']))
for k in sorted(B,reverse=True):print('level',k,'samples',B[k][0],'max dB',B[k][1],B[k][3],'max degrees',B[k][2])
for a in('fmm','dense','compressed'):print(a,'exact zeros',sum(int((np.load(p)==0).sum()) for p in (W/'fields').glob(f'*-{a}.npy')),'non-finite',sum(int((~np.isfinite(np.load(p))).sum()) for p in (W/'fields').glob(f'*-{a}*.npy')))
h=lambda n:next(r['fmm']['sha'] for r in rows if r['name']==n);print('repeat identical',h('trio_60')==h('trio_60_again'),'threads identical',h('trio_60')==h('trio_60_threads4'))
