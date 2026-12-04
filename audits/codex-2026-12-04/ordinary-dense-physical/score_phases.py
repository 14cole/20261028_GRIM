import csv,gzip,json,sys
from pathlib import Path
root=Path(sys.argv[1])
for d in sorted(root.iterdir()):
    if not d.is_dir() or not (d/'summary.json').is_file():continue
    summary=json.loads((d/'summary.json').read_text())
    ev=[json.loads(r) for r in (d/'case.events.jsonl').read_text().splitlines()]
    grant=json.loads((d/'host.json').read_text())['grant_GiB']
    stats=[]; phase=None
    for e in ev:
        c=e['channel']; name=e['name']; rss=e['working_set']/2**30
        if name=='phase_enter':
            phase=dict(**c,enter_s=e['t']/1e9,at=round(rss,3),events=[],spool=[],checks=[]);stats.append(phase)
        if phase and (name.startswith('require_additional') or name.startswith('admit_regional')):
            phase['events'].append([name,round(rss,3),e.get('context'),e.get('residual'),e.get('n'),round(e.get('bytes',0)/2**30,3)])
        if phase and name.startswith('admit_spool_'):
            phase['spool'].append([name,round(rss,3),e.get('why')])
        if phase and (name.startswith('release_free_heap') or name=='phase_refusal'):
            phase['checks'].append([name,round(rss,3),e.get('why')])
        if phase and name=='phase_exit': phase['end_s']=e['t']/1e9;phase=None
    overs=[]; maxv=0
    with gzip.open(d/'case.rss.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            t=int(r['t'])/1e9; x=int(r['tree'])/2**30
            for s in stats:
                if s['enter_s']<=t<=s.get('end_s',float('inf')):
                    s['peak']=max(s.get('peak',0),x);break
            if x>grant:overs.append(t)
            maxv=max(maxv,x)
    pjson={'case':d.name,'overshoot_sample_count':len(overs),'summary':summary,'phases':stats}
    (d/'phase-score.json').write_text(json.dumps(pjson,indent=2))
    print(d.name, summary['outcome'],summary.get('quality_gate'),summary.get('mesh_convergence_certified'),round(maxv,4),round(summary['seconds']),summary.get('max_errors'),len(overs))
    for s in stats:
        if s['mode']=='dense': print(' ',s['p'],s['hp'],s['pol'],'start/peak',s['at'],round(s.get('peak',0),3),'events',s['events'],'spools',s['spool'],'extras',s['checks'])
