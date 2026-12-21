"""Offline integrity and arithmetic checks. Standard library only. No network."""
from pathlib import Path
from collections import Counter
import hashlib, json, csv, math
root=Path(__file__).resolve().parent
base=root/'tables'
def check(expr):
    if not expr: raise ValueError("evidence check failed")
def read(fn):
    return json.loads((base/fn).read_bytes())
def csvdata(fn):
    with (base/(fn+'.csv')).open(newline='') as f: return list(csv.DictReader(f))
def check_hashes():
    seen=set()
    for row in (root/'SHA256SUMS').read_text().splitlines():
        sha,key=row.split(maxsplit=1)
        p=root/key
        check(key not in seen and p.resolve().is_relative_to(root) and p.is_file() and not p.is_symlink())
        seen.add(key)
        check(hashlib.sha256(p.read_bytes()).hexdigest()==sha)
    check(all(x.relative_to(root).as_posix() in seen for x in base.glob('*')))
    print(len(seen),'artifact hashes verified')

def solutions():
    data=read('solves.json')
    rows=csvdata('solution')
    check(len(rows)==28 and len({(x['tag'],x['channel'])for x in rows})==28)
    for key,expected in [('s',(2166,0)),('sd',(722,0)),('tail',(0,16)),('scale',(0,61)),('w',(0,0)),('pair',(0,0))]:
        sel=[x for x in rows if x['tag'].rstrip('12')==key]
        check(len(sel)==(2 if key in ('pair','sd') else 6))
        check(tuple(sum(int(x[q])for x in sel)for q in ['eq_over','f_over'])==expected)
    a,b=data['ref'],data['ref2']
    check(a['fields']==b['fields'])
    for x in rows:
        k=x['tag']
        d=data[k]
        check(d['mesh']==a['mesh']==b['mesh'] and d['quality'] and d['backend']=='cpu_hmatrix')
        ref=a if k in a['batches'][0]['tests'] else b
        t=0 if x['channel']=='VV' else 2
        rr=ref['batches'][t:t+2]
        check([p['shape'] for p in rr]==[[12000,256],[12000,105]])
        check(all(r['b']==p['b'] for r,p in zip(rr,d['batches'][t:t+2])))
        tests=[p['tests'][k]for p in rr]
        for key,sub,metric in [('physical','total','p'),('equilibrated','total','q'),('retained','retained','q'),('operator','operator','q')]:
            check(float(x[key])==max(r[sub][metric]for r in tests))
        check(int(x['eq_over'])==sum(r['total']['qq']for r in tests))
        check(float(x['physical'])<=1e-12 and float(x['retained'])<3e-16)
        check(all(float(x[key])<=1e-5 for key in ('degrees','db')) and int(x['nulls'])==0)
    for src,length in [('timing',6),('single',4)]:
        times=csvdata(src)
        check(len(times)==length)
        for x in times:
            key=x['mode'] if src=='single' else x['tag']
            check(x['field_hash']==data[key]['fields'])
            check(all(0<float(x[k])<math.inf for k in ('solver','peak_mib','assembly','factor')))
    for pol in ('VV','HH'):
        vals={x['tag']:float(x['field']) for x in csvdata('boundary') if x['channel']==pol}
        check(vals['source0']<1e-13)
        check(all(3.8<vals[t]/vals[r]<4.1 for t,r in [('mesh750','mesh1500'),('mesh1500','ref')]))
    print('12k dense audits, timing identities and mesh ratios verified')

def wing():
    rows=csvdata('rows')
    check(len(rows)==356*2*5)
    tab=csvdata('wing')
    check(len(tab)==10)
    for rec in tab:
        k=rec['tag']
        data=read('wing-'+k+'.json')
        pol=rec['pol']
        part=[r for r in rows if r['variant']==k and r['pol']==pol]
        check(len(set(r['dof']for r in part))==356)
        for name,key in [('physical','ph_over'),('scaled','sc_over')]:
            vals=[float(r[name])for r in part]
            check(all(0<=v<math.inf for v in vals) and max(vals)==float(rec[name]))
            check(sum(v>1e-11 for v in vals)==int(rec[key]))
        x,=[r for r in data['details'] if r['pol']==pol]
        check(x['sc_over']==int(rec['sc_over']) and x['matches']==1)
        if k in ('stock','observe','tail'):
            check(x['input_rank']==19 and x['frozen'][-1]['over']==(25 if pol=='TE' else 47))
            check(x['sc_over']==(26 if pol=='TE' else 48))
        else: check(x['sc_over']==0 and rec['gate']=='pass')
    c=read('coverage.json')
    for k in ['observe','strata']:
        check(c[k]['trace']['count']==103 and c[k]['trace']['rank_guess']==70)
        check(sorted(set(c[k]['trace']['selected'])&set(c['positions']))==c[k]['hits'])
    check(len(c['positions'])==59 and len(c['observe']['hits'])==0 and len(c['strata']['hits'])==6)
    check(min(c['observe']['share_of_squared_error'].values())>.999)
    a=csvdata('sensitivity')
    check(len(a)==1164 and len(set((r['seed'],r['guess'],r['method'])for r in a))==1164)
    bad={(r['method'],r['guess'],r['seed'])for r in a if max(float(r['te']),float(r['tm']))>1e-11}
    check(Counter(k for k,_,_ in bad)==dict(stock=7,local=8,strata=5,jitter=5))
    check(all(('stock',g,s) not in bad for k,g,s in bad if k=='strata'))
    print('Targeted rows, frozen fits, sampling coverage and 1164 sensitivity probes verified')
if __name__=='__main__':
    check_hashes()
    solutions()
    wing()
