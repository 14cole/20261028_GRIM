"""Audit Claude's original grading decisions and compare the same geometries with the new controller."""
import json
from pathlib import Path
from collections import Counter
from score_runs import load,comparison
root=Path(__file__).resolve().parent
source=[json.loads(line) for name in ['sweep_grading.jsonl','sweep_grading_patched.jsonl'] for line in (root/'upstream'/name).read_text().splitlines()]
controls={(r['fixture'],r['target']):r for r in source if r['layers']==0 and 'target' in r};checked=[];unpublished=[];skipped=[]
for r in source:
    if not r['layers']:continue
    if 'target' not in r:skipped.append(r);continue
    if not r['published']:unpublished.append(r);continue
    x=dict(row=r);b=controls[r['fixture'],r['target']];u=r['reference_uncertainty']; e=r['error'];t=r['target']
    x['outcome']='outside' if max(e[p]-u[p] for p in e)>t else 'inside' if max(e[p]+u[p] for p in e)<=t else 'uncertain'
    x['comparison']=comparison(dict(e=e,u=u),dict(e=b['error'])) if b.get('published') else None
    checked.append(x)
claude_counts={}
for typ in ['all_sides_pass','majority_pass']:
    co=[x for x in checked if x['comparison']];claude_counts[typ]=dict(comparable=len(co),beneficial=sum(x['comparison']['beneficial'] for x in co),beneficial_discard=sum(x['comparison']['beneficial'] and not x['row'][typ] for x in co),harmful=sum(x['comparison']['harmful'] for x in co),harmful_pass=sum(x['comparison']['harmful'] and x['row'][typ] for x in co),uncertainty_harm=sum(x['comparison']['resolved_harmful'] for x in co),uncertainty_harm_pass=sum(x['comparison']['resolved_harmful'] and x['row'][typ] for x in co),uncertainty_beneficial=sum(x['comparison']['resolved_beneficial'] for x in co),uncertainty_beneficial_discard=sum(x['comparison']['resolved_beneficial'] and not x['row'][typ] for x in co),outside_total=sum(x['outcome']=='outside' for x in checked),outside_pass=sum(x['outcome']=='outside' and x['row'][typ] for x in checked),passed_then_condition=[(x['fixture'],x['ratio'],x['layers'],x['target'],x['seconds']) for x in unpublished if x[typ] and 'condition_est_max' in x.get('refusal','')])
flagged={(x['fixture'],x['ratio'],x['layers'],x['target']):x for x in load()};archive_b=json.loads((root/'upstream/graded_wrong_routeB.json').read_text());matched=[]
for b in archive_b:
    key=(b['fixture'],b['ratio'],b['layers'],b['target']);x=flagged.get(key)
    if x is None:continue
    matched.append(dict(key=x['key'],actual_route=x['route'],outcome=x.get('outcome',x['status']),guard=x.get('guard'),actual_error=x.get('e'),claude_explicit_B_outcome=b['outcome'],claude_explicit_B_error=b.get('error')))
print(json.dumps(dict(graded=len(checked)+len(unpublished),published=len(checked),refused=len(unpublished),additional_unadmitted_input_records=len(skipped),claude_counts=claude_counts,false_shipping_examples_on_flag=matched),indent=1))
