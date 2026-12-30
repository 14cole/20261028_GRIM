"""Deltas against fixed primary results, and against external fields on saved timings."""
from analyze import *
def ordered(path):
    if not path.exists():path=path.with_name(path.name.replace('_screen','_fixed'))
    return list(record(path))
def compare(cases):
    trial=[]
    for path in cases:
        data=ordered(path)
        for rows in grouped(data,['method','pol']):
            row=rows[0];t=row['case'];f=row['GHz']
            def amplitudes(archive):
                return np.array([s['observed'] for s in archive if s['pol']==row['pol'] and s['method']==row['method']])
            diff=score.db(amplitudes(rows)/amplitudes(ordered(datafile(t,f))))
            worst=np.argmax(abs(diff))
            trial.append(dict(case=t,GHz=f,unit=row['unit'],factor=row['density'],method=row['method'],pol=row['pol'],
                              max_change_db=abs(diff[worst]),change_angle=rows[worst]['angle'],
                              max_error_db=max(abs(s['db']) for s in rows),misses=sum(s['miss'] for s in rows)))
    return trial
if __name__=='__main__':
    save('perturbations.csv',compare(sorted((root/'checks').glob('*.json'))))
    saved=sorted((root/'cost').glob('*_time.json'))
    variants=[json.loads(p.read_text()) for p in saved]
    if variants:
        save('timings.csv',variants)
        save('repeat.csv',compare(sorted(p for p in (root/'cost').glob('*.json') if p not in saved)))
