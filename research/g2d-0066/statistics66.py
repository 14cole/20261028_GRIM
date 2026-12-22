"""Readable aggregates from the checked CSV files, grouped by geometry first."""
from pathlib import Path
import csv
from statistics import median
def table(name):
    return list(csv.DictReader((Path(__file__).resolve().parent/'results'/(name+'.csv')).open()))
def compare(data,cases,arms,metric):
    def mean(k,a):return median(float(t[metric]) for t in data if t['case']==k and t['arm']==a)
    return [[100*(mean(k,a)/mean(k,'parent')-1) for k in cases] for a in arms]
if __name__=='__main__':
    arms=['solo','half','combo','lean']
    for name in ['timing','cpu']:
        t=table(name)
        cases=sorted(set(x['case'] for x in t))
        for metric in ['rss_MiB','wall_s','solver_s','assembly_s','geometry_coefficients','rhs']+(['cpu_s'] if name=='cpu' else []):
            grouped=compare(t,cases,arms,metric)
            print(name,metric,'  '.join(f'{median(row):+.2f}% [{min(row):+.2f}, {max(row):+.2f}]' for row in grouped))
    overlap=[r for r in table('overlap') if r['shared']=='2']
    print('Paired',len(overlap),median(float(r['avoided_MiB'])/float(r['partner_MiB']) for r in overlap))
    for a in arms:
        v=[r for r in table('percent') if r['arm']==a]
        print('Fewer MiB, fewer seconds',a,sum(float(r['rss_MiB'])<0 for r in v),sum(float(r['wall_s'])<0 for r in v))
