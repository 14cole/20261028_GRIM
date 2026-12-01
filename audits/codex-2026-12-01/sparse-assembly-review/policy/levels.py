"""Read release gates, per-list and aggregate raw metrics without running a solver."""
import argparse,json
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('study',type=Path)
args=parser.parse_args();study=args.study
records={}
for filename in sorted((study/'results').glob('*.json')):
    doc=json.loads(filename.read_text())
    exhaustives=[a for a in doc.get('assemblies',[]) if 'exhaustive' in a]
    for ai,a in enumerate(exhaustives):
        name=filename.stem
        entries=a['exhaustive']['lists']
        summary=a['exhaustive']['summary']
        perpol={}
        bad_geometry=[]
        for r in entries:
            if any(r[f"t{j}"]["worst_row_over_limit"]>1 for j in range(len(a["sampled_row_error"]))):
                bad_geometry.append(dict(cluster=r["cluster"],rows=r["m"],level=r["level"],is_leaf=r["m"]<=a["leaf"]))
        for j in range(len(a['sampled_row_error'])):
            measure=[(r[f't{j}']['worst_row_over_limit'],r['cluster']) for r in entries]
            offenders=[dict(cluster=int(k),worst=float(x)) for x,k in measure if x>1]
            worst=float(max(measure)[0])
            total=summary['worst_total_row_error_over_limit'][j]
            assert total+1e-8>=worst
            perpol[str(j)]=dict(sampled_physical=a['sampled_row_error'][j],sampled_dimensionless=a['scaled_sampled_row_error'][j],worst_list=worst,whole_row_over_limit=total,excess=offenders)
        records[name]=dict(n=a['unknowns'],lists=len(entries),bad_geometry=bad_geometry,traversed=sum(r['m']*r['w'] for r in entries),pol=perpol)
fout=Path(__file__).resolve().parent/'results/levels.json';fout.write_text(json.dumps(records,indent=2)+'\n')
for name,rec in records.items():
 print(name,rec['lists'],*[round(v['whole_row_over_limit'],5) for v in rec['pol'].values()])
