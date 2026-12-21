"""Offline verifier, standard library only. No solver calls."""
from pathlib import Path
import json,csv,math,hashlib,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import score
from shapes import CASES
if not __debug__:raise SystemExit('Run without -O')

def read(key):
    return json.loads((ROOT/'results'/(key+'.json')).read_bytes())
def records(key):
    with (ROOT/'results'/(key+'.csv')).open() as f:
        return list(csv.DictReader(f))
def numbers(row):
    for s in row.values():
        try:x=float(s)
        except (ValueError,TypeError):continue
        assert math.isfinite(x)
def main():
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        expected,name=line.split('  ',1)
        f=ROOT/name
        assert not f.is_symlink() and ROOT in f.resolve().parents
        assert hashlib.sha256(f.read_bytes()).hexdigest()==expected,name
    names=(ROOT/'plan').read_text().split()+(ROOT/'extras').read_text().split()
    batches=read('batches')
    assert set(batches)==set(names) and len(names)==31
    checks=records('audit')
    audit={(r['key'],r['method']):r for r in checks}
    assert len(checks)==len(audit)==132
    for r in checks:
        numbers(r)
        key,method=r['key'],r['method']
        q=batches[key]
        assert q['quality'] and q['fields']==r['reference_sha'] and q['mesh']==r['mesh']
        assert q['n']==int(r['size'])
        assert [b['shape'][1] for b in q['batches']]==[256,105,256,105]
        e=[b['audit'][method] for b in q['batches']]
        for i,k in enumerate(['physical','equilibrated','p_miss','eq_miss']):
            assert float(r[k])==(max if i<2 else sum)(a[i] for a in e)
        for k,x in q['comparisons'][method].items():assert float(r[k])==x
        if key in CASES or method.startswith('auto'):
            assert max(float(r['physical']),float(r['equilibrated']))<=1e-12 and float(r['peak'])<=1e-10
        if key.endswith(('P2','P3')):assert float(r['vs_original'])==0.
    for key in names:
        for orig,new in [('autobase','autoradial'),('stock0','compressedradial')]:
            a,b=audit[key,orig],audit[key,new]
            assert all(a[k]==b[k] for k in ('p_miss','eq_miss','misses','backend','store','coeff','rank','rhs'))
            assert int(b['added_field'])==int(b['cleared_field'])==0
    assert sum(int(v['eq_miss']) for v in checks if v['method']=='stock0')==2701
    assert sum(int(v['misses']) for v in checks if v['method']=='stock0')==1002
    samples=records('timing')
    assert len(samples)==100 and sum(int(t['include']) for t in samples)==96
    extra=records('additional')
    assert len(extra)==8 and len(set((r['key'],r['rep']) for r in extra))==8
    for r in samples+extra:
        numbers(r)
        for arm in ['base','radial']:
            tag='stock0' if r['mode']=='compressed' and arm=='base' else r['mode']+arm
            assert audit[r['key'],tag]['field_sha']==r[arm+'_field_sha']
        for m in score.metrics:
            assert float(r[m])==100*(float(r['radial_'+m])/float(r['base_'+m])-1.)
    for mode in ('auto','compressed'):
        cases,fams,s=score.stats(samples,mode)
        for label,rows in [('cases',cases),('families',fams)]:
            assert [d for d in records(label) if d['mode']==mode]==[{k:str(v) for k,v in d.items()}for d in rows]
        assert json.loads(json.dumps(s))==read('scores')[mode]
    for k in CASES[:4]:
        times=([float(r['wall']) for r in extra+samples if r['key']==k and int(r['include']) and r['mode']=='auto'])
        assert len(times)==5
    for r in records('scale'):
        numbers(r)
        assert r['backend']=='cpu_hmatrix' and int(r['size'])>4000
    assert len(records('scale'))==6
    for arm in ('autobase','autoradial','stock0','compressedradial'):
        a,b=[x for x in records('series') if x['method']==arm]
        for pol in ['vv','hh']:assert 3.8<float(a[pol])/float(b[pol])<4.2
    smooth=read('smooth')
    assert smooth['change']['peak']<1e-11 and abs(smooth['autoradial']['peak']-smooth['autobase']['peak'])<1e-11
    bi=read('bistatic')
    assert len(bi)==8
    for k,x in bi.items():
        assert x['difference']['peak']<1e-10
        for name in ('scatter_extinction_max','scatter_extinction_min','reciprocity'):
            assert max(abs(a-b) for a,b in zip(x['original'][name],x['radial'][name]))<1e-10
        assert min(x['radial']['scatter_extinction_min'])>0 and max(x['radial']['scatter_extinction_max'])<1.00001
    assert read('replay')['stock']['draws']==178**2
    assert max(read('kernel')['independent_max_rel'])<1e-12
    assert all('OK' in t for t in read('suites').values())
    print('Verified checksums, 132 numerical arms plus 6 scale arms, 108 paired runs, physical controls and timing aggregates.')
if __name__=='__main__':main()
