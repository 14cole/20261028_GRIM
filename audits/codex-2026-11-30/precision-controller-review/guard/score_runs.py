"""Recompute all geometry-vs-baseline figures directly from stored complex samples."""
import json,re
from pathlib import Path
from collections import Counter
import numpy as np
root=Path(__file__).resolve().parent

def peak_error(field,reference):
    return float(max(abs(field-reference))/max(abs(reference)))

def guarded(row,base):
    m=row['mesh'];g=base['mesh'];rays=m.get('rays',{});br=g.get('rays',{})
    if not rays or set(rays)!=set(br):return dict(matched=False,rays=len(rays),base_rays=len(br))
    ratio=np.array([h/br[key] for key,h in rays.items()]);longer=int(sum(ratio>1.00001))
    return dict(matched=True,all_sides=longer==0,majority=longer<=len(br)/2,longer=longer,rays=len(br),largest=float(max(ratio)))

def comparison(row,base):
    if 'e' not in row or 'e' not in base:return None
    ep=row['e']; eb=base['e']; u=row['u']; a=max(ep.values());b=max(eb.values())
    low=max(ep[p]-u[p] for p in ep);hi=max(ep[p]+u[p] for p in ep);bl=max(eb[p]-u[p] for p in eb);bh=max(eb[p]+u[p] for p in eb)
    return dict(error_ratio=a/b,harmful=a>1.25*b,beneficial=a<.8*b,resolved_harmful=low>1.25*bh,resolved_beneficial=hi<.8*bl,even_if_displaced=low>bh or hi<bl)

def load():
    rows=[]
    for case in json.loads((root/'cases.json').read_text()):
        key=case['key'];host=root/'results'/(key+'.host.json');rec=root/'results'/(key+'.json');ff=root/'results'/(key+'.npz')
        if not host.is_file():continue
        h=json.loads(host.read_text());d=json.loads(rec.read_text()) if rec.is_file() else {}; reasons=d.get('reason',''); msgs=' '.join(d.get('messages',[])).lower();s=d.get('strategy');route=('submitted_p2_p3' if s=='submitted_p2_p3' or 'submitted mesh p' in msgs else 'hp' if s=='hp' or 'adaptive mesh:' in msgs else 'ineligible' if 'route unavailable' in reasons else 'unavailable'); c='published' if d.get('status')=='published' else 'condition' if 'condition_est_max' in reasons else 'mesh-check' if 'mesh convergence failed:' in reasons else 'ineligible' if 'route unavailable' in reasons else 'timeout' if h['timeout'] else 'other-refusal';u=case['reference_uncertainty'];row=dict(key=key,fixture=case['fixture'],layers=case['layers'],ratio=case['ratio'],target=case['target'],u=u,admissible=max(u.values())<=.2*case['target'],route=route,status=c,mesh=d.get('preflight',{}),wall=h['wall'],rss=max(h['sampled_peak_mib'],d.get('peak_mib',0)),preflight_s=d.get('preflight_wall'),solve_s=d.get('solve_wall'),reason=reasons)
        if ff.is_file():
            assert d['status']=='published' and d['certified'] and d['quality']['passed'];refpath=root/'refs'/(case['fixture']+'.npz')
            with np.load(ff) as z,np.load(refpath) as rf:
                angles=z['angles'];indices=np.array([np.flatnonzero(np.isclose(rf['angles_deg'],x,rtol=0,atol=1e-10)).item() for x in angles]);assert len(set(angles))==180
                e={p:peak_error(z[p],rf['ref_'+p][indices]) for p in ['TE','TM']};row['e']=e;row['outcome']='outside' if any(e[p]-u[p]>row['target'] for p in e) else 'inside' if all(e[p]+u[p]<=row['target'] for p in e) else 'uncertain'
        rows.append(row)
    by_base={(r['fixture'],r['target']):r for r in rows if r['layers']==0}
    for r in rows:
        b=by_base.get((r['fixture'],r['target']))
        if b is not None:r['guard']=guarded(r,b);r['comparison']=comparison(r,b)
    for r in rows:r.pop('mesh')
    return rows

def tally(rows):
    graded=[r for r in rows if r['layers']>0]; out={}
    for route in ['all','submitted_p2_p3','hp','ineligible','unavailable']:
        chosen=[r for r in rows if route=='all' or r['route']==route]; g=[r for r in chosen if r['layers']>0]; compar=[r for r in g if r.get('comparison') and r.get('guard',{}).get('matched')];available=[r for r in g if r.get('guard',{}).get('matched')];
        s=dict(attempts=len(chosen),status=dict(Counter(r['status'] for r in chosen)),publications=dict(Counter(r['outcome'] for r in chosen if r.get('outcome'))),graded=len(g),guard_matched=len(available),graded_vs_published_base=len(compar),guard={});
        for typ in ['all_sides','majority']:
            s['guard'][typ]=dict(passed=sum(r['guard'][typ] for r in available),harmful=sum(r['comparison']['harmful'] for r in compar),harmful_pass=sum(r['comparison']['harmful'] and r['guard'][typ] for r in compar),beneficial=sum(r['comparison']['beneficial'] for r in compar),beneficial_discard=sum(r['comparison']['beneficial'] and not r['guard'][typ] for r in compar),uncertainty_resolved_harmful=sum(r['comparison']['resolved_harmful'] for r in compar),uncertainty_resolved_harmful_pass=sum(r['comparison']['resolved_harmful'] and r['guard'][typ] for r in compar),uncertainty_resolved_beneficial=sum(r['comparison']['resolved_beneficial'] for r in compar),uncertainty_resolved_beneficial_discard=sum(r['comparison']['resolved_beneficial'] and not r['guard'][typ] for r in compar),wrong_pass=sum(r.get('outcome')=='outside' and r['guard'][typ] for r in available),passed_then_condition=[(r['key'],r['wall'],r['rss']) for r in available if r['guard'][typ] and r['status']=='condition'])
        out[route]=s
    return out
if __name__=='__main__':
    rows=load();print(json.dumps(dict(rows=rows,tallies=tally(rows)),indent=1))
