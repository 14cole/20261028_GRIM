"""Print the report tables from the score files."""
import json
f=lambda v:'—' if v is None else f'{v:.1e}'
t2=json.load(open('results/t2_score.json')); cx=json.load(open('results/t2cx_score.json'))
print('| Case | Reference spread TE / TM | Reference cost | Target | Shipping Automatic | My maps | Codex direct moments (my ladder) | Explicit grouping |\n|---|---|---|---|---|---|---|---|')
for c,row in t2.items():
    for tg,tk in (('1e-3','0.001'),('1e-4','0.0001')):
        def cell(tag,pubkeys=('TE','TM')):
            v=row.get(tag)
            if v is None: return '—'
            if v['refusal']: return f"refused, {v['wall']:.1f} s / {v['mib']:.0f} MiB"
            return f"{f(v['err']['TE'])} / {f(v['err']['TM'])}, {v['wall']:.1f} s / {v['mib']:.0f} MiB" + (f", level {v['published_level']}" if v.get('published_level') is not None else '')
        x=cx[c]; p=x[tk]
        cxc=(f"{f(p['err']['TE'])} / {f(p['err']['TM'])}, {p['wall']:.1f} s / {x['peak_mib']:.0f} MiB, level {p['published_level']}" if p['published_level'] is not None else f"refused, {sum(json.load(open(f'results/t2cx/{c}_l{L}_s{s}.tree.json'))['wall_s'] for L,s in ((8,12),(12,24),(16,48))):.1f} s / {x['peak_mib']:.0f} MiB")
        print(f"| {c} | {f(row['spread']['TE'])} / {f(row['spread']['TM'])} | {row['ref_tree']['wall_s']:.0f} s / {row['ref_tree']['tree_peak_mib']:.0f} MiB ({row['ref_level']}) | {tg} | {cell(f'ghost_{c}_{tg}')} | {cell(f'tmap_{c}_{tg}')} | {cxc} | {cell(f'group_{c}_{tg}')} |")
print()
print('| Case | Level (L, order, depth) | Distinct maps | Local unknowns | Local assembly s | Translations | Coupled size | Condition TE / TM | Error TE / TM |\n|---|---|---|---|---|---|---|---|---|')
for c,row in t2.items():
    v=row.get(f'tmap_{c}_1e-4')
    for i,l in enumerate(v['levels'] or []):
        e=v['err']; print(f"| {c} | {tuple(l['level'])} | {l['distinct_maps']} | {sum(l['local_unknowns'])} | {l['local_s']:.2f} | {l['translations']} | {l['coupled_size']} | {l['condition']['TE']:.1f} / {l['condition']['TM']:.1f} | {f(e.get(f'L{i}_TE'))} / {f(e.get(f'L{i}_TM'))} |")
print()
print('| Case | (L, sub) | Local s | Wall s | Condition TE / TM | Error TE / TM | Change TE / TM |\n|---|---|---|---|---|---|---|')
for c,x in cx.items():
    for l in x['levels']:
        if 'refused' in l: print(f"| {c} | — | — | — | — | refused: circumscribing disks intersect | — |"); continue
        ch=l.get('change'); print(f"| {c} | ({l['L']}, {l['sub']}) | {l['local_s']:.2f} | {l['wall']:.1f} | {l['cond']['TE']:.1f} / {l['cond']['TM']:.1f} | {f(l['err']['TE'])} / {f(l['err']['TM'])} | {'—' if not ch else f(ch['TE'])+' / '+f(ch['TM'])} |")
