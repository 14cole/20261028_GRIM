"""Verify the raw Actions artifact. Requires Python 3.11 or later and NumPy."""
import hashlib,io,json,pathlib,sys,zipfile
import numpy as np

def audit(path,digest):
    blob=pathlib.Path(path).read_bytes()
    assert hashlib.sha256(blob).hexdigest()==digest.removeprefix('sha256:')
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        def field(tag):
            a=np.load(io.BytesIO(z.read(tag+'.npy')),allow_pickle=False)
            assert np.isfinite(a).all() and a.dtype==np.complex128
            return a
        def meta(tag):return json.loads(z.read(tag+'.json'))
        s=meta('summary')
        r0=meta('reference')
        v=field('reference')
        assert v.shape==(len(r0['frequencies']),361,2) and v.size==s['columns']
        assert all(s[2]=='cpu' for s in r0['units'])
        peak=abs(v).max(axis=1,keepdims=True)
        assert (peak>0).all()
        visible=abs(v)>=peak*1e-4
        result={'case':s['case'],'columns':s['columns'],'cpus':r0['cpus'],'sha256':digest,
                'frequencies':r0['frequencies'],'mesh':s['mesh'],'deep':int(np.count_nonzero(~visible))}
        for method in ['baseline','candidate']:
            trials=[]
            for rep in range(3):
                tag=method+'-'+str(rep)
                item=meta(tag)
                assert item['method']==method and item['pair']==rep
                assert item['frequencies']==r0['frequencies'] and item['cpus']==r0['cpus']
                assert [j[:2] for j in r0['units']]==[j[:2] for j in item['units']]
                v1=field(tag)
                assert v1.shape==v.shape
                delta=abs(v1-v)/peak
                ratio=v1[visible]/v[visible]
                err=float(np.max(delta))
                db=float(np.max(abs(20*np.log10(abs(ratio)))))
                phase=float(np.max(abs(np.angle(ratio,deg=True))))
                assert abs(item['error']-err)<1e-20 and abs(db-item['db'])<1e-12 and abs(phase-item['phase'])<1e-12
                assert item['private_mib']>0 and item['samples']>0
                if method=='candidate':
                    assert err<=1e-10 and max(db,phase)<=1e-5 and np.max(delta[~visible],initial=0)<=1.75e-11
                    assert item['private_mib']<=item['cap_gib']*1024
                if s['case'].endswith('-tail'):
                    assert item['mode']==('parallel' if method=='baseline' else 'sequential')
                trials.append(item)
            compact=dict(wall=float(np.median([j['seconds'] for j in trials])),
                    peak=max(j['rss_mib'] for j in trials),private=max(j['private_mib'] for j in trials),
                    error=max(j['error'] for j in trials),phase=max(j['phase'] for j in trials),
                    db=max(j['db'] for j in trials),mode=[j['mode'] for j in trials],cap=trials[0]['cap_gib'])
            assert s[method]['median_s']==compact['wall'] and s[method]['max_private_mib']==compact['private']
            result[method]=compact
        result['wall_pct']=100*(result['candidate']['wall']/result['baseline']['wall']-1)
        result['private_pct']=100*(result['candidate']['private']/result['baseline']['private']-1)
        return result
if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:])))
