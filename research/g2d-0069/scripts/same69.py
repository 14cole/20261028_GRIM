import json,glob,csv,sys
M={(m['engine'],m['case']):m for m in(json.load(open(f)) for f in glob.glob('acc/*-compressed.meta'))}
rep={(d['arm'],d['case']):d for d in(json.load(open(f)) for f in glob.glob('rep/*-compressed-1-*.json'))}
C={}
for r in csv.DictReader(open('../clocks68.csv')):
    if r['group']=='compressed' and r['rep']=='0':C[r['arm'],r['case']]=r
w=csv.writer(sys.stdout,lineterminator='\n');w.writerow('engine case n backend condition fields overlay_condition_identical overlay_fields_identical matches_0068_fields'.split())
for (e,c),m in sorted(M.items()):
    if e not in('stock','shared'):continue
    o=rep.get((e+'x',c));r=C.get((e,c))
    w.writerow([e,c,m['n'],m['backend'],repr(m['cond']),m['fields'],o and o['condition']==m['cond'],o and o['fields']==m['fields'],'' if r is None else r['fields']==m['fields']])
