"""Standard library only. Run in the study root with L pointing at the verified 0041 data."""
import csv,hashlib,gzip,json,math,os,sys
from statistics import median
from pathlib import Path
pin=Path(os.environ['L'])
small=['notch','lip','ramp','prism','backed','insert','islands','loose']
other=['contrast','contrast40','shift']
modes=['standard','weighted','tail','fit','both']
def check(x,detail):
    if not x:raise ValueError(str(detail))
def finite(row):
    if isinstance(row,float):check(math.isfinite(row),'non-finite')
    if isinstance(row,dict):finite(list(row.values()))
    if isinstance(row,list):
        for v in row:finite(v)
def read(path):
    with gzip.open(path) as f:
        for line in f:
            r=json.loads(line)
            finite(r)
            yield r
def write(path,rows):
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def prior():
    return {(r['case'],r['rep']):r for p in sorted(pin.glob('main*.gz'))+[pin/'controls0.gz'] for r in read(p) if r['arm']=='base'}
def match(s,t,keys):
    return all(s[k]==t[k] for k in keys.split())
def digest(r):
    return hashlib.sha256(json.dumps({k:r[k] for k in
        'n mesh scene fields backend GHz cap degree seeds rhs precision condition factors angle retries quality warnings'.split()},sort_keys=True).encode()).hexdigest()
def pct(a,b):return 100*(b/a-1)
def fits(extra):
    references=prior()
    out=[]
    for key in small+other:
        files=['fits-'+key+'.gz']
        if extra and key.startswith('contrast'):files.append('extra-'+key+'.gz')
        modes0=['standard','tail']
        if key in ('backed','insert'):modes0=modes[:-1]
        if len(files)>1:modes0=modes
        variants={}
        control=None
        for f in files:
            entries=list(read(f))
            check(all(x['key']==key and 'failed' not in x for x in entries),f)
            ref=entries.pop()
            t=ref['sample']
            check(ref['tag']=='ref' and t['backend']=='cpu' and t['quality'] and t['rhs']==722 and t['precision']=='complex128',f)
            check(sum(b['shape'][1] for b in t['batches'])==722,f)
            if control:check(match(t,control,'mesh scene fields n') and len(t['batches'])==len(control['batches']) and all(match(a,b,'b x shape') for a,b in zip(t['batches'],control['batches'])),'different same-mesh dense reference')
            control=t
            for x in entries:
                tag=x['tag']
                mode,i=tag[:-1],int(tag[-1])
                y=x['sample']
                check(match(y,t,'n scene mesh GHz degree precision') and y['quality'] and not y['retries'] and y['backend']=='cpu_hmatrix' and 0<y['condition']<=1e6,tag)
                check([(b['b'],b['shape']) for b in y['batches']]==[(b['b'],b['shape']) for b in t['batches']],tag)
                for b in y['batches']:
                    check(b['seed']==20261017+i and b['tol']==(1e-13 if mode in ('fit','both') else 1e-12),[key,tag,b])
                    check(b['weighted']==(mode in ('weighted','both')),tag)
                    if mode=='tail':check(b['tail']==.05,tag)
                if i==0 and key in small and mode=='standard':
                    check(y['fields']==references[key,0]['fields'],'baseline drift')
                fields=ref['fields'][tag]
                batches=[r[tag] for r in t['batches']]
                q=y['factors']
                check((mode,i) not in variants and all(0<=b['p_over']<=361 and 0<=b['e_over']<=361 for b in batches),tag)
                check((max(fields['field'])>1e-10)==(fields['misses']>0),'field counts')
                for b in batches:
                    for k,z in [('eq','e_over'),('physical','p_over')]:check((b[k]>1e-12)==(b[z]>0),k)
                variants[mode,i]=dict(seconds=y['seconds'],cold=y['cold'],peak=y['peak'],assembly=y['stages']['hmatrix_assembly'],
                    factor=y['stages']['factorization'],retained=sum(m['retained_bytes'] for m in q)/2**20,
                    coefficients=sum(m['geometry_coefficients'] for m in q),rank=max(m['max_rank'] for m in q),
                    inverse_rank=max(v['max_rank'] for m in q for v in m['inverse']),condition=y['condition'],
                    physical=max(b['physical'] for b in batches),eq=max(b['eq'] for b in batches),
                    p_over=sum(b['p_over'] for b in batches),e_over=sum(b['e_over'] for b in batches),
                    field=max(fields['field']),field_over=fields['misses'],db=fields['db'],phase=fields['phase'],low=fields['low'])
        check(len(variants)==3*len(modes0),key)
        for mode in modes0:
            z=[variants[mode,i] for i in range(3)]
            result=dict(case=key,mode=mode,n=control['n'])
            for k in z[0]:
                if k in ('seconds','cold','peak','assembly','factor','retained','coefficients'):
                    result[k]=median(row[k] for row in z)
                    result[k+'_pct']=median(pct(variants['standard',i][k],z[i][k]) for i in range(3))
                    if len(files)>1 and mode not in ('standard','tail') and k in ('seconds','cold','assembly','factor','peak'):
                        result[k+'_pct']=''
                else:result[k]=(sum if k.endswith('over') or k=='low' else max)(row[k] for row in z)
            out.append(result)
    if extra:write('fits.csv',out)
    return out

def timing(corrected=True):
    refs=prior()
    out=[]
    prefix='fixed' if corrected else 'timing'
    runs=[r for cpu in range(4 if corrected else 3) for r in read(prefix+'%d.gz'%cpu)]
    names=small+['notch10','magnet10','p2']
    check(len(runs)==len(names)*6,'timing count')
    for key in names:
        lines=[r for r in runs if r['key']==key]
        check([x['rep'] for x in lines]==[0,0,1,1,2,2] and lines[0]['arm']==lines[3]['arm']==lines[4]['arm'],key)
        for r in lines:
            arm=r['arm']
            check(r['sha']=={'base':'10f6f02dee62f943f3375be99eb6631632d930c93fd25695ab8cdf3846f62155','trial':'ecba72d0f09081859eed29a8f05a34e5331ca9b2d9c3dfbf146b8622ecd1dcaf' if corrected else 'e9734c97170c1d2eda3e7b19a2a5fbd09b32c3cd2822c3bd609056cd2edfe3e3'}[arm],arm)
            ref=refs[key,r['rep']]
            check(r['gates'] and r['matches'] and r['digest']==digest(ref) and match(r,ref,'n condition fields backend'),key)
        check(all({a['arm'],b['arm']}=={'base','trial'} and a['affinity']==b['affinity'] for a,b in zip(lines[::2],lines[1::2])),key)
        base,trial=([v for v in lines if v['arm']==arm] for arm in ('base','trial'))
        row=dict(case=key,n=lines[0]['n'],backend=lines[0]['backend'],first=lines[0]['arm'])
        for k in ('elapsed','cold','operators','assembly','factor','rss'):
            d=[pct(a[k],b[k]) for a,b in zip(base,trial)]
            row[k+'_main']=median(x[k] for x in base)
            row[k+'_test']=median(x[k] for x in trial)
            row[k+'_pct']=median(d)
            if k in ('elapsed','cold'):
                row[k+'_wins']=sum(v<0 for v in d)
                row[k+'_worst']=max(d)
                row[k+'_best']=min(d)
        out.append(row)
    write('timing.csv' if corrected else 'rejected.csv',out)
    return out
if __name__=='__main__':
    z=fits(True)
    print('fits',len(z),'triplets')
    timing(False)
    trial=timing()
    for group in (small,['notch10','magnet10'],['lip','backed','insert','islands','loose']):
        r=[x for x in trial if x['case'] in group]
        print(group,sum(x['elapsed_wins'] for x in r),sum(x['cold_wins'] for x in r),
          {k:round(median(x[k+'_pct'] for x in r),4) for k in ('elapsed','cold','assembly','operators','rss')})
