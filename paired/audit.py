"""Audit comparisons and cost from stored outputs. No GHOST import or rerun."""
import csv,json
from score import *
def load(path):return json.loads(path.read_text())
def equivalent(current,prior,role='match'):
    a=np.load(current.with_suffix('.npz'));b=np.load(prior.with_suffix('.npz'))
    x=a[role+'_diff'];y=b[role+'_diff']
    return np.max(abs(db(x/y)),axis=1)
def controls():
    out=[]
    for folder in ['controls','lip128']:
        for path in sorted((root/folder).glob('*.json')):
            m=load(path);t=m['tag'];f=m['f']
            if 'match' not in m:
                print('no control pair',path.name,m['reason']);continue
            for role in ['base','match'] if 'base' in m else ['match']:
                prior=file(t,f,'raw','study') if 'base' in m else selected(t,f,'lip32')
                rows=metrics(path,role,folder,'extra')
                delta=equivalent(path,prior,role)
                for i,pol in enumerate(('HH','VV')):
                    sub=[r for r in rows if r['pol']==pol]
                    err=max(sub,key=lambda r:abs(r['err_db']))
                    out.append(dict(path=str(path.relative_to(root)),method=role,pol=pol,
                        max_difference_from_primary_db=delta[i],worst_error_db=err['err_db'],
                        angle=err['angle'],below_peak_db=err['depth'],mag_pct=err['mag_pct']))
    save('checks',out)
    for r in out:print('control',r['path'],r['method'],r['pol'],'change %.7g, actual %+.7g dB'%(r['max_difference_from_primary_db'],r['worst_error_db']))
def stats():
    with (root/'availability.csv').open() as stream:attempts=list(csv.DictReader(stream))
    with (root/'angles.csv').open() as stream:data=list(csv.DictReader(stream))
    for g in ['original','holdout','dense']:
        for method in ['automatic','shared','graded_first','graded','shared_checked']:
            attempts1=[r for r in attempts if r['group']==g and r['method']==method]
            if not attempts1:continue
            passed=[r for r in attempts1 if r['gate']=='True']
            fail=[r for r in data if r['group']==g and r['method']==method and r['fail']=='True']
            rejected=[r for r in attempts1 if r['status']!='scored']
            print(g,method,len(attempts1),'pairs, no pair',len(rejected),'pass check',len(passed),
                  'missed points',len(fail),'of which accepted',sum(r['gate']=='True' for r in fail))
    for p in ['HH','VV']:
        a=[r for r in data if r['method']=='graded' and r['pol']==p]
        print('graded',p,'max condition',max(float(r['cond']) for r in a),'deepest',max(float(r['depth']) for r in a),
              'max error w.r.t. second reference',max(abs(float(r['err_vs_boundary_db'])) for r in a))
    print('all whole fields, peak-normalized complex error against both reference methods')
    for t,f in [('A',3),('D',3.02),('E',3)]:
        m=file(t,f,'raw','study');b=np.load(m.with_suffix('.npz'))
        fem=np.load(root/'fem'/'out'/f'{t}_{f:g}_64.npz');layer=np.load(root/'boundary'/f'{t}_{f:g}_320.npy')
        for k in ['base','fill']:
            u=fem['plain']+(fem['filled'] if k=='fill' else 0);v=layer[2]+(layer[0] if k=='fill' else 0)
            print(t,f,k,'percent',np.max(100*abs(b[k]-u)/peak(u),axis=1),np.max(100*abs(b[k]-v)/peak(v),axis=1))
def costs():
    rows=[]
    for path in (root/'cost').glob('*.json'):
        m=load(path);t,f,step,mode=[m[k] for k in ('tag','f','step','mode')]
        method='base' if mode=='base' else 'match'
        name=file(t,f,'cost/'+mode,method,m['caps'][-1],step)
        results=dict(tag=t,f=f,step=step,mode=mode,attempts=len(m['caps']),cap=m['caps'][-1],
                status=m['status'],pair_gate=m['ok'],panels_filled=m['fill'],panels_plain=m['intact'],
                seconds=m['seconds'],wall_s=m['wall_s'],cpu_s=m['process_s'],peak_mib=m['peak_mib'],
                HH=None,VV=None,max_repeat_change=None)
        if m['status']=='complete':
            scored=metrics(name,method,mode,'cost')
            for p in ['HH','VV']:
                results[p]=max(abs(r['err_db']) for r in scored if r['pol']==p)
            if step==5:
                prior=(selected(t,f,'lip32') if mode=='graded' else selected(t,f,'raw') if mode=='refined' else file(t,f,'raw','study'))
                results['max_repeat_change']=max(equivalent(name,prior,method))
        rows.append(results)
    rows.sort(key=lambda r:(r['tag'],r['f'],-r['step'],r['mode']))
    save('timings',rows)
    def key(r):return (r['tag'],r['f'],r['step'])
    base={key(r):r for r in rows if r['mode']=='base'}
    new={key(r):r for r in rows if r['mode']=='graded'}
    assert base.keys()==new.keys() and len(new)==35
    assert all(m['status']=='complete' for m in [*base.values(),*new.values()])
    assert all(m['pair_gate'] and m['HH']<3 and m['VV']<3 for m in new.values())
    print('max repeat change dB',max(r['max_repeat_change'] or 0 for r in rows))
    for mask in ['ABCDE','F','A','B','C','D','E','dense','below','above','all']:
        def keep(k):
            if mask=='dense':return k[2]==.5
            if k[2]!=5:return False
            if mask=='all':return True
            if mask in ['below','above']:
                return (load(file(*k[:2],'raw','study'))['fill']['ref']<512)==(mask=='below')
            return k[0] in mask
        keys=[k for k in new if keep(k)]
        print(mask,len(keys),'s / wall / max MiB')
        for role in [base,new]:
            print(' '.join('%.3f'%agg(role[k][col] for k in keys) for col,agg in [('seconds',sum),('wall_s',sum),('peak_mib',max)]))
        print('ratios',*[round(sum(new[k][z] for k in keys)/sum(base[k][z] for k in keys),4) for z in ['seconds','wall_s']])
    for k in base:
        a,b=base[k],new[k]
        print(k,'old %.3f new %.3f ratio %.2f RSS %.0f/%.0f attempts %d'%(
            a['seconds'],b['seconds'],b['seconds']/a['seconds'],a['peak_mib'],b['peak_mib'],b['attempts']))
if __name__=='__main__':
    controls();stats();costs()
