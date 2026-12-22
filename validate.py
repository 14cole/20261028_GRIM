"""Produce deterministic scorecards. Use only evidence shipped on this branch."""
import hashlib,sys,json,io,csv,math,statistics
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
import score

def summarize(final):
    tables=score.compile_tables(final)
    data=score.read('runs.json')
    indexed={(s['key'],s['tag']):s for s in data}
    actual=score.read('matched.json')
    lookup={}
    for row in data:
        for tag in row.get('comparisons',{}):
            lookup[row['key'],tag]=score.metrics(row,tag)
    keys='cyl384 cyl768 skew750 offset insert insert35 offsetP2 weak core stack loss ecc contrast40 contrast100 extreme'.split()
    panel=[]
    for k in keys:
        if (k,'calibrated') not in indexed:
            if final:raise AssertionError(k)
            continue
        candidate=indexed[k,'calibrated']
        assert candidate['events']['layers']==2 and candidate['events']['guard_checks']>0
        if (k,'calibrated') in lookup:tag='calibrated'
        else:
            tag='g0' if k in ('ecc','extreme','contrast100') else 'rows'
            original=indexed[k,tag]
            for field in ('mesh','scene','n','fields','batches','rhs','parts','quality'):
                assert candidate[field]==original[field],(k,field)
        for arm,ref in [('base','base'),('calibrated',tag)]:
            panel.append(dict(case=k,tag=arm,audited_as=ref,
                              **lookup[k,ref],**score.summary(indexed[k,arm])))
    if panel:tables['fixed.csv']=score.csv_text(panel)
    for j in (0,1):
        subset=panel[j::2]
        if subset:
            print('fixed',j,len(subset),[sum(c[t] for c in subset) for t in ('physical_misses','eq_misses','misses')],
                  'worst',*[max(c[t] for c in subset) for t in ('physical','equil','peak','db','phase')])
    if final:
        assert len(panel)==30
        for k in keys+["skew3750"]:
            baseline=indexed[k,"calibrated"]
            cached=indexed[k,"cached"]
            for f in ("mesh","scene","n","fields","batches","parts","quality","rhs","condition","seeds"):
                assert baseline[f]==cached[f],(k,f)
            assert len(cached["batches"])==4
            assert cached["events"]["built"]==2
            assert cached["events"]["scale_bytes"]==32*cached["n"]
        print("Full cached solutions verified on",len(keys)+1,"cases")
        from compare_cache import table
        tables["cache.csv"]=score.csv_text(table(indexed))
        for k in ("fansmall","smallcards","stack","extreme"):
            assert indexed[k,"wide"]["threads"]==4 and lookup[k,"wide"]["peak"]<1.e-10
            assert max(lookup[k,"wide"][v] for v in ("physical","equil"))<=1.e-12
        assert indexed['fansmall','lean']['fields']==indexed['fansmall','integrated']['fields']
        for k in ('cards','fan'):
            for tag in ('time1light','time1together'):
                r=indexed[k,tag]
                assert r['fields']==actual[k]['fields'] and r['scene']==actual[k]['scene']
        c=indexed['cards','light']
        assert c['mesh']==actual['cards']['mesh'] and [b['x'] for b in c['batches']]==actual['cards']['solution']
        assert [b['b'] for b in c['batches']]==actual['cards']['rhs']
        assert c['fields']==actual['cards']['fields']
        for f in ('scene','mesh','batches','fields','parts','rhs'):
            assert indexed['skew3750','rows'][f]==indexed['skew3750','calibrated'][f],f
        for f,channel in enumerate(('TE','TM')):
            big=score.read('full-skew3750-'+channel+'.json')
            for t,b in enumerate(big['batches']):
                assert b['rhs']==indexed['skew3750','base']['batches'][f*2+t]['b']
                assert big['mesh']==indexed['skew3750','base']['mesh']
                assert b['rows']['total'][2:]==[0,0] and b['rows']['reprojection']<1e-12
                assert b['base']['total'][3]==b['columns']
            assert big['vs']['rows']['peak']<big['vs']['base']['peak']
        a=score.read('series.json')
        for pol in range(2):
            def channel_error(key,tag):
                return next(x['relative'][pol] for x in a if x['key']==key and x['arm']==tag)
            for k in ['cyl384','cyl768','extreme']:
                assert abs(channel_error(k,'dense')-channel_error(k,'guard' if k=='extreme' else 'rows'))<1.e-10
            assert 3.9<channel_error('cyl384','rows')/channel_error('cyl768','rows')<4.1
        for k in ('stack','weak','ecc','fansmall'):
            for label in ('dense','base','integrated'):
                sample=score.read('physics-'+k+'-'+label+'.json')
                assert all(math.isfinite(v) for v in sample['reciprocity'])
        for f,n in [('default',188),('weighted',188),('focused',6),('cache',3),('cached-suite',188)]:
            text=(score.d/('tests-'+f+'.txt')).read_text()
            assert 'Ran %d tests'%n in text and '\nOK\n' in text
        print('Validated',len(data),'fresh solve records. See README for retained failures.')
    return tables
if __name__=='__main__':
    assert __debug__
    if '--write' not in sys.argv:
        paths=set()
        for line in (base/'SHA256SUMS').read_text().splitlines():
            digest,name=line.split('  ',1)
            p=Path(name)
            assert not p.is_absolute() and '..' not in p.parts and p not in paths
            assert not (base/p).is_symlink()
            assert hashlib.sha256((base/p).read_bytes()).hexdigest()==digest,p
            paths.add(p)
        assert Path('validate.py') in paths and Path('results/runs.json') in paths
        print(len(paths),'inventory digests match')
    for name,body in summarize('--partial' not in sys.argv).items():
        if '--write' in sys.argv:(score.d/name).write_text(body)
        else:assert (score.d/name).read_text()==body,name
