"""Standard-library offline verification and table generation. Python 3.13, -I."""
import csv,gzip,io,json,math,sys
from collections import defaultdict
from pathlib import Path
from statistics import median

root=Path(__file__).resolve().parents[1]
def read(stem):
    with gzip.open(root/'raw'/(stem+'.gz')) as f:
        return list(map(json.loads,f))
def table(name,header,rows):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(header.split())
    for row in rows:
        assert len(row)==len(header.split())
        w.writerow(row)
    out=root/(name+'.csv')
    if '--write' in sys.argv:out.write_text(buf.getvalue())
    else:assert out.read_text()==buf.getvalue(),name

def err(r):
    checks=[t['total'] for t in r['checks']]
    return [sum(t[2] for t in checks),sum(t[3] for t in checks),r['over']]
def maxima(r):
    return [max(c['total'][i] for c in r['checks']) for i in (0,1)]+[max(r['field']),r['db'],r['phase']]
def signatures(records):
    for r in records:
        assert len(r['digest'])==64 and math.isfinite(r['condition']) and r['wall']>0
        assert [c['columns'] for c in r['checks']]==[256,105,256,105]
        assert r['backend']=='cpu_hmatrix' or r['arm']=='dense'
        assert all(math.isfinite(v) and v>=0 for v in maxima(r))
        if r['arm']!='dense':
            for c in r['checks']:
                for i in (0,1):
                    assert c['total'][i]<=c['solve'][i]+c['operator'][i]+1.e-23
def summary(data,arms):
    for arm in arms:
        rr=[r for r in data if r['arm']==arm]
        print(arm,len(rr),'clean',sum(not any(err(r)) and r['gates'] for r in rr),'misses',*[sum(q) for q in zip(*map(err,rr))],
              'worst',*['%.4g'%max(q) for q in zip(*map(maxima,rr))],
              'corrected',sum(c[4] for r in rr for c in r['weights']),'low',sum(r['low'] for r in rr))
def main():
    arms=['dense','stock','Nq','W','Wq']
    records=sum((read(s) for s in ['attribution','first','rest','controls']),[])
    signatures(records)
    items={}
    for r in records:
        key=(r['case'],r['arm'])
        if key in items:assert r['digest']==items[key]['digest'] and r['arm']=='dense'
        else:items[key]=r
    names=sorted(set(k for k,a in items))
    assert len(names)==29
    data=[items[k,m] for k in names for m in arms]
    if '--previous' in sys.argv:
        z=Path(sys.argv[sys.argv.index('--previous')+1])
        for key in names:
            for arm in ('dense','stock'):
                prev=json.loads((z/'raw'/(key+'-'+arm+'.json')).read_text())
                assert prev['digest']==items[key,arm]['digest']
        print('58 matched previous digests')
    summary(data,arms)
    assert [sum(q) for q in zip(*(err(items[k,'stock']) for k in names))]==[186,5163,1525]
    def audit(r):
        return [r['case'],4*r['n']*r['degree'],r['frequency'],r['degree'],r['arm'],r['gates'],r['condition'],*err(r),*maxima(r),*r['field'],r['low'],r['low_error'],
                sum(c[3] for c in r['weights']),sum(c[4] for c in r['weights']),r['retained'],r['requests'],max(r['ranks'],default=0),r['inverse']]
    hdr='case n GHz degree arm gate condition phys_miss eq_miss field_miss physical equilibrated field dB deg VV HH below80 abs_low selected corrected op_MiB counter_sum max_rank max_inverse'
    table('audit',hdr,[audit(r) for r in data]+[audit(r) for r in records if r['arm']=='N'])
    detail=[]
    for r in data:
        for i,q in enumerate(r.get('trace',[])):
            if r['arm']=='dense':continue
            assert q['parts_vs_obs']<5.e-13
            assert q['pred_vs_obs']<1.e-13
            assert abs(q['pred'][0]-r['field'][i])<1.e-13
            assert abs(sum(complex(z[1],z[2]) for z in q['parts'].values())-complex(*q['at_peak']))<=q['parts_vs_obs']+1.e-20
            name=max(q['cells'],key=lambda k:q['cells'][k][0])
            levels=[q['parts'].get(k,[0])[0] for k in ('near','full','far','solve','dense')]
            detail.append([r['case'],r['arm'],q['pol'],q['peak'],r['field'][i],*levels,name,q['cells'][name][0],q['lists'],q['top'][0][0],q['top'][0][4],*q['omit'],q['parts_vs_obs']])
    assert len(detail)==64
    table('attribution','case arm pol angle field near dense_far low_rank retained_solve dense_solve dominant_cell cell list_count top_node top_list omit_1 omit_2 omit_4 closure',detail)
    print('decomposition closure',max(v[-1] for v in detail))
    if '--initial' in sys.argv:return
    swaps=read('swap')+read('balanced')
    signatures(swaps)
    effect=[]
    for r in sorted(swaps,key=lambda q:q['case']):
        assert r['digest']==items[r['case'],r['arm']]['digest']
        if r['arm']=='dense':continue
        for q in r['trace']:
            if q.get('balanced'):assert q['replay']['dense_A'][0]<1.e-13
            for action,res in q['replay'].items():
                effect.append([r['case'],q['pol'],q.get('balanced',False),action,*res]+([] if len(res)==3 else ['']))
    assert len(effect)==80
    table('substitution','case pol equilibrated_LU change field misses field_shift_from_dense_H',effect)
    other=read('mesh')+read('seeds')
    signatures(other)
    for r in other:
        if '@' in r['case'] and r['arm']=='dense':
            assert items[r['case'].split('@')[0],'dense']['digest']==r['digest']
        if 'mesh' in r:assert items[r['case'][:-4],'dense']['digest']==r['coarse']
    assert len(other)==32
    table('extensions',hdr+' mesh_VV mesh_HH',[audit(r)+r.get('mesh',{}).get('field',['','']) for r in sorted(other,key=lambda r:(r['case'],r['arm']))])
    print('additional seeds')
    summary(read('seeds'),['W','Wq'])
    print('refined')
    summary(read('mesh'),['stock','W','Wq'])
    series=[]
    for m in arms:
        start=items['ring288',m]['series']['error']
        for n in (288,416,576):
            r=items['ring'+str(n),m]['series']
            series.append([m,n,*r['error'],*r['db'],*r['deg']])
        assert all(3.9<v/w<4.1 for v,w in zip(start,r['error']))
    table('cylinder','arm panels VV HH dB_VV dB_HH phase_VV phase_HH',series)
    if '--audit' in sys.argv:return
    timing=read('wall')+read('wall2')
    timing_groups=defaultdict(list)
    for r in timing:
        key=(r['case'],r['arm'])
        assert items[key]['digest']==r['digest'],key
        assert r['gates'] and r['fold']=='time'
        timing_groups[key].append(r)
    assert len(timing)==41 and len(timing_groups)==11
    rows=[]
    for (k,m),group in sorted(timing_groups.items()):
        assert sorted(int(r['trial']) for r in group)==list(range(3 if k=='test24' else 4))
        def med(metric):return median(r[metric] for r in group)
        def stage(metric):return median(r['stages'][metric] for r in group)
        rows.append([k,m,len(group),med('wall'),min(r['wall'] for r in group),max(r['wall'] for r in group),
                     stage('hmatrix_assembly'),stage('factorization'),stage('condition_estimation'),stage('rhs_compression'),
                     med('rss'),med('retained'),med('requests'),median(max(r['ranks']) for r in group),med('inverse')])
    table('timing','case arm repeats median_s min_s max_s assembly_s factor_s condition_s solve_s peak_MiB op_MiB counter_sum rank inverse',rows)
    print(len(timing),'matched timed fields')
    if '--timed' in sys.argv:return
    ladder=read('skew2')+read('lobes0')
    misses=read('misses')
    signatures(ladder+misses)
    assert len(ladder)==8 and len(misses)==4
    extra={(r['case'],r['arm']): r for r in other}
    for r in misses:
        assert r['digest']==extra[r['case'],r['arm']]['digest']
        if r['arm']=='dense':continue
        for q in r['trace']:
            print('exception',r['case'],q['pol'],q['parts_vs_obs'],q['parts']['solve'][0],q['parts']['far'][0])
    mesh_rows=[]
    for r in ladder:
        key=r['case']
        p=r['degree']
        n=r['n']
        if p==1 and n==items[key,'dense']['n']:assert r['digest']==items[key,'dense']['digest']
        if p==1 and n==2*items[key,'dense']['n']:assert r['digest']==extra[key+'fine','dense']['digest']
        mesh_rows.append([key,n,p,r['condition'],r['gates'],*sum([r.get(k,{}).get('field',['','']) for k in ['from_base','from_fine','from_finest']],[])])
    table('resolution','case panels degree condition gate base_VV base_HH doubled_VV doubled_HH quadrupled_VV quadrupled_HH',mesh_rows)
    print(len(records)+len(swaps)+len(other)+len(timing)+len(ladder)+len(misses),'archived process records')
if __name__=='__main__':
    assert __debug__
    main()
