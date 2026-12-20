"""Offline reduction of the paired measurements and solution digests."""
import hashlib
from pathlib import Path
import numpy as np
from report import scores, save, read, fits

def monostatic():
    for lu in sorted(Path('mono').glob('*-dense-fast.json')):
        name=lu.stem.split('-')[0]
        other,=[p for p in lu.parent.glob(name+'-*-fast.json') if 'dense' not in p.name]
        vals=[]
        for p in [other,lu]:
            row=read(p)
            old=read(p.with_name(p.name.replace('-fast','-base')))
            x=np.load(p.with_suffix('.npy'),allow_pickle=False)
            assert row['digest']==old['digest']==hashlib.sha256(x.tobytes()).hexdigest()
            assert row['gate'] and old['gate'] and len(row['batches'])==4
            assert row.get('requests')==old.get('requests')
            for a,b in zip(row['batches'],old['batches']):
                assert all(a[k]==b[k] for k in ['b','x','cols'])
            vals.append(x)
        assert other.is_file()
        stats=scores(vals[0][None],vals[1][None])
        assert stats==row['agreement']
        meta=read(other)
        yield dict(case=name,degree=meta['degree'],GHz=meta['ghz'],dim=meta['unknowns'],fit=meta['method'],
                   threads=meta['threads'],cond=meta['cond'],requests=meta['requests'],inverse=meta['irank'],
                   physical=max(b['physical'] for b in row['batches']),eq=max(b['eq'] for b in row['batches']),
                   residual_misses=sum(b['misses'] for b in row['batches']),series=row.get('series',''),**stats)

def timing():
    groups={}
    for p in sorted(Path('bench').glob('*.json')):
        if p.stem.startswith('corner'):continue
        r=read(p)
        tag=r['profile']
        groups.setdefault(tag,{}).setdefault(r['arm'],[]).append(r)
    def measure(r):
        c=r['stages']
        return dict(wall=r['seconds'],cpu=r['cpu'],rss=r['rss'],
                    assembly=c.get('hmatrix_assembly',c['operators']),operators=c['operators'],
                    factor=c['factorization'],rank=max((op['max_rank'] for op in r.get('ops',[])),default=0),
                    inverse=r.get('irank',0),requests=r.get('requests',0),
                    retained=sum(op['retained_bytes'] for op in r.get('ops',[]))/2**20)
    for tag,arms in groups.items():
        for arm,runs in sorted(arms.items()):
            ref=arms['half' if tag.startswith('target') else 'base']
            assert [x['trial'] for x in ref]==[x['trial'] for x in runs]
            if tag.startswith(('fit','target')):
                case='grain'+tag.removeprefix('fit').removeprefix('target')
                path=Path('raw')/(case+'-'+arm+'.json')
                if tag.startswith('target') and arm=='interface':path=Path('targeted')/(case+'t0-interface.json')
                if not path.exists():path=Path('refine')/(case+'s0-'+arm+'.json')
            else:
                path=Path('mono')/(runs[0]['case']+'-'+runs[0]['method']+'-base.json')
            target=read(path)
            assert all(x['gate'] and x['digest']==target['digest'] for x in runs)
            ms=list(map(measure,runs))
            vs=list(map(measure,ref))
            def series(k,source=ms):return np.array([x[k] for x in source])
            def change(k):return (np.median(series(k))/np.median(series(k,vs))-1)*100
            yield dict(profile=tag,arm=arm,reps=len(runs),threads=runs[0]['threads'],dim=runs[0]['unknowns'],
                       **{k:np.median(series(k)) for k in ms[0]},wall_delta=change('wall'),
                       assembly_delta=change('assembly'),rss_delta=change('rss'),
                       faster=int((series('wall')<series('wall',vs)).sum()),
                       faster_assembly=int((series('assembly')<series('assembly',vs)).sum()),
                       shortest=min(series('wall')),longest=max(series('wall')))
if __name__=='__main__':
    save('monostatic.csv',list(monostatic()))
    save('fits.csv',list(fits())+list(fits('refine'))+list(fits('targeted')))
    if list(Path('bench').glob('pec-*.json')):save('timings.csv',list(timing()))
