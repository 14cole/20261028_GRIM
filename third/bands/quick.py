"""Recompute exact references against stored fields. --live 4 reruns case 4 only."""
import sys
from audit import read, truth, score, check


if __name__=='__main__':
    records=read()
    if '--live' in sys.argv:
        from jobs import run
        for number in sys.argv[2:]:
            i=int(number)-1
            record=records[i]
            fresh=run(record['job'])
            if 'error' in fresh:
                print('Error',number,fresh['error'])
                continue
            print('Reran case',number,fresh)
            ref,_,_=truth(fresh['job'])
            for pol in ('HH','VV'):
                for angle,re,im in fresh[pol]:
                    print(pol,angle,score(complex(re,im),ref))
            records[i]=fresh
    levels,jumps=check(records)
    print('Case  family    x         delta    status       amp dB    complex %    rows      phases')
    for row in levels:
        if row['pol']!='VV' or row['angle']!=0. or 'error_dB' not in row:
            continue
        i=row['index']
        print(f"{i:3}   {row['family']:7} {row['x']:.6f}   {str(row['delta']):8} {row['status']:12} "
              f"{row['error_dB']:+9.5f} {row['complex_pct']:9.5f}     {records[i-1]['rows']}  {records[i-1]['weights']}")
    print('Changes above 0.10 dB or 1% of the reference peak')
    for row in jumps:
        if row['pol']=='VV' and (abs(row['jump_dB'])>.10 or row.get('jump_pct',0.)>1.):
            print(row)
    from pathlib import Path
    import json
    for file in (Path('frozen.jsonl'),Path('offset-frozen.jsonl')):
        if not file.exists():
            continue
        for line in file.read_text().splitlines():
            rec=json.loads(line)
            for pol in ('HH','VV'):
                level_error=rec[pol+'_level_residual_dB']
                complex_error=rec[pol+'_complex_residual_pct']
                print('Exact tie',rec['job']['x'],'with weights',rec['weights'],pol,'vs live side, residual',
                      level_error,'dB,',complex_error,'%')
                assert abs(level_error)<.01 and complex_error<.1
    from compare import summarize
    facets, splits=summarize(records)
    print('Equal-material partitions and comparisons to the supplied facets')
    for row in splits+facets:
        if row['pol']=='VV':
            print(row)
