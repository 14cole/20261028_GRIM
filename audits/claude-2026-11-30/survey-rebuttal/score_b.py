import json, os, numpy as np
R='results/b'
def err(a,b): return float(np.max(np.abs(a-b))/np.max(np.abs(b)))
def L(t):
    p=f'{R}/{t}.npz'
    if not os.path.exists(p): return None
    z=np.load(p); return z if 'TE' in z.files else (z if z.files else None)
def J(t): return json.load(open(f'{R}/{t}.json'))
def cost(t): j=json.load(open(f'{R}/{t}.tree.json')); return [round(j['wall_s'],1), round(j['tree_peak_mib'])]
E=lambda a,b:{p:err(a[p],b[p]) for p in ('TE','TM')}
out={}
for tag in ('held_3','oblique_3','oblique_star','oblique_near','oblique_off','tri_3'):
    ref=L(f'ref_{tag}_g8'); row={}
    g5=L(f'ref_{tag}_g5'); row['spread_same_family']=E(g5,ref) if g5 is not None and 'TE' in g5.files else J(f'ref_{tag}_g5').get('refusal')
    top=L('top_'+tag) if os.path.exists(f'{R}/top_{tag}.npz') else None
    if top is not None and 'TE' in top.files: row['spread_cross_family']=E(top,ref); row['top_cost']=cost('top_'+tag); row['top_unknowns']=J('top_'+tag)['unknowns']
    row['ref_cost']=cost(f'ref_{tag}_g8')
    for a in ('standard','1e-3','1e-4'):
        z=L(f'auto_{tag}_{a}'); j=J(f'auto_{tag}_{a}'); row['auto_'+a]=dict(err=E(z,ref) if z is not None and 'TE' in z.files else None,refusal=j.get('refusal'),cost=cost(f'auto_{tag}_{a}'),unknowns=j.get('unknowns'),degree=j.get('degree'))
    for a in ('1e-3','1e-4','unguarded'):
        t=f'ladder_{tag}_{a}'
        if not os.path.exists(f'{R}/{t}.json'): continue
        z=np.load(f'{R}/{t}.npz'); j=J(t)
        row['ladder_'+a]=dict(err=E(z,ref) if 'TE' in z.files else None,levels_err={k:err(z[k],ref[k.split('_')[1]]) for k in z.files if k.startswith('L')},refusal=j.get('refusal'),guard=j.get('guard'),published_level=j.get('published_level'),cost=cost(t),
                              levels=[{k:l.get(k) for k in ('order','depth','panels','unknowns','assembly_s','condition_1','projections','facing_bisections','change')} for l in j.get('levels',[])])
    out[tag]=row
ref=L('ref_tri_3_g8'); c={}
m=lambda v:L('ctl_multi_'+v); g=lambda v:L('ctl_ghost_'+v)
c['reversal_multi']=E(m('reversed'),m('real')); c['reversal_ghost']=E(g('reversed'),ref)
c['seam_multi']=E(m('same12'),m('noseam')); c['seam_ghost']=E(g('same12'),g('noseam')); c['seam_cross_family']=E(m('noseam'),g('noseam'))
pk={p:float(np.max(abs(ref[p]))) for p in ('TE','TM')}
c['air_multi']={p:float(np.max(abs(m('air')[p]))/pk[p]) for p in pk}; c['air_ghost']={p:float(np.max(abs(g('air')[p]))/pk[p]) for p in pk} if g('air') is not None and 'TE' in g('air').files else J('ctl_ghost_air').get('refusal')
c['costs']={t:cost(t) for t in ('ctl_multi_real','ctl_ghost_reversed')}
out['controls']=c
json.dump(out,open('results/b_score.json','w'),indent=1,default=str)
f=lambda d:'—' if not isinstance(d,dict) else f"{d['TE']:.1e}/{d['TM']:.1e}"
for tag,row in out.items():
    if tag=='controls': print(json.dumps(row,indent=0,default=lambda x:x)); continue
    print(tag,'same',f(row['spread_same_family']) if isinstance(row['spread_same_family'],dict) else str(row['spread_same_family'])[:60],'cross',f(row.get('spread_cross_family')),row.get('top_cost'),row.get('top_unknowns'),'refcost',row['ref_cost'])
    for k,v in row.items():
        if k.startswith('auto'): print('  ',k,f(v['err']),v['cost'],v['unknowns'],(v['refusal'] or '')[:50])
        if k.startswith('ladder'): print('  ',k,f(v['err']),'pub',v['published_level'],v['cost'],'guard %.3g'%v['guard'],(v['refusal'] or '')[:40],{a:f'{b:.1e}' for a,b in v['levels_err'].items()},[l['unknowns'] for l in v['levels']],[f(l.get('change')) for l in v['levels']])
