"""Save independent run checks and the exact outputs of the compatibility experiments."""
from report77 import read,save,Path,peak,fields,detail,np
from collections import Counter
import csv, json
out=Path('q/results')
records=[]
for k in ('notch','insert'):
    d=Path('data/compat',k)
    source=Path('data/audit',k)
    prior=fields(source/'main.npy',read(source/'main.json'))
    dense=fields(source/'ref.npy',read(source/'ref.json'))
    for mode in ('scalar','flags','python'):
        doc=read(d/(mode+'.json'))
        x=fields(d/(mode+'.npy'),doc)
        assert doc['quality'] and doc['mesh'][0]==read(source/'ref.json')['mesh']
        records.append(dict(case=k,mode=mode,vs_prior=peak(x,prior),vs_dense=peak(x,dense),**detail(doc)))
save('compatibility',records)
print('compat',[(r['case'],r['mode'],r['vs_prior'],r['vs_dense']) for r in records])
for name in ('safety','diff','resources','suite'):
    text=Path('logs',name).read_text()
    text=text.replace(str(Path("rc").resolve()),"GHOST")
    assert 'Traceback' not in text
    (out/(name+'.txt')).write_text(text.rstrip()+'\n')
def timing(name):
    rows=list(csv.DictReader((out/(name+'.csv')).open()))
    a={}
    for r in rows:
        key=r['case'],r['rep']
        a.setdefault(key,{})[r['arm']]=r
    rr=[]
    for (k,i),d in a.items():
        assert len(set((r['rhs'],r['max_rank'],r['coefficients'],r['retained_sum_MiB']) for r in d.values()))==1
        for arm in ('stock','rc1','wave'):
            if arm not in d:continue
            x,y=d[arm],d['rc']
            rr.append(dict(case=k,rep=i,baseline=arm,**{c:100*(float(y[c])/float(x[c])-1) for c in ('wall','cpu','hmatrix_s','solve_s','rss_MiB')}))
    save(name+'_matched_delta_pct',rr)
    for arm in ('stock','rc1','wave'):
        for big in (False,True):
            s=[r for r in rr if r['baseline']==arm and r['case'].startswith('big1_')==big]
            if not s:continue
            print(name,arm,'large' if big else 'panel',len(s),'wins wall & assembly',sum(x['wall']<0 for x in s),sum(x['hmatrix_s']<0 for x in s),'median wall delta %.3f%%'%np.median([x['wall'] for x in s]))
for name in ('time','variants','multi'):
    if (out/(name+'.csv')).exists():timing(name)
