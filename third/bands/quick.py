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
