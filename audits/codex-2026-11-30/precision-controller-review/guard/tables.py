"""Render the recorded run totals and gate costs from the full numerical summary."""
import json
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parent
z=json.loads((root/'summary.json').read_text());t=z['tallies'];rows=z['rows']
print('# Graded-input controller run totals\n')
print('| Actual controller route | All attempts | Published | Inside / uncertain / outside | Order comparison refused | Condition refused | Ineligible | Other or timeout |')
print('|---|---:|---:|---|---:|---:|---:|---:|')
for k,s in t.items():
 st=s['status'];pu=s['publications'];print(f"| {k} | {s['attempts']} | {st.get('published',0)} | {pu.get('inside',0)} / {pu.get('uncertain',0)} / {pu.get('outside',0)} | {st.get('mesh-check',0)} | {st.get('condition',0)} | {st.get('ineligible',0)} | {st.get('other-refusal',0)+st.get('timeout',0)} |")
print('\nEach number below counts a graded input and target once if *both* the graded and ungraded field published at that exact policy and the physical corner keys match. An uncertainty-robust change uses per-channel independent reference drift in opposing directions.\n')
print('| Route | Guard | Comparisons | Harmful passed / harmful | Beneficial discarded / beneficial | Uncertainty-robust harmful passed / harmful | Uncertainty-robust beneficial discarded / beneficial | Outside-target passed |')
print('|---|---|---:|---:|---:|---:|---:|---:|')
for k in ['all','submitted_p2_p3','hp']:
 s=t[k]
 for gname,v in s['guard'].items():
    print('| {} | {} | {} | {} / {} | {} / {} | {} / {} | {} / {} | {} |'.format(k,gname,s['graded_vs_published_base'],v['harmful_pass'],v['harmful'],v['beneficial_discard'],v['beneficial'],v['uncertainty_resolved_harmful_pass'],v['uncertainty_resolved_harmful'],v['uncertainty_resolved_beneficial_discard'],v['uncertainty_resolved_beneficial'],v['wrong_pass']))
print('\n## Passing the majority filter, then failing conditioning\n')
print('| Input | Route | Guard preflight s | Actual solve attempt s | Fresh-process total s | Peak MiB | Native refusal |')
print('|---|---|---:|---:|---:|---:|---|')
for r in rows:
 if r['layers'] and r['status']=='condition' and r.get('guard',{}).get('majority'):
    error=r['reason']; start=error.find('condition_est_max'); end=error.find('exceeds limit',start);note=error[start:end+len('exceeds limit 1e+06')]
    print('| {} | {} | {:.3f} | {:.2f} | {:.2f} | {:.1f} | {} |'.format(r['key'],r['route'],r['preflight_s'],r['solve_s'],r['wall'],r['rss'],note))
print('\n## Published harmful cases that pass the majority filter\n')
for r in rows:
 if r['layers'] and r.get('comparison') and r['comparison']['harmful'] and r.get('guard',{}).get('majority'):
    c=r['comparison']; print('- `{}` used {}. Worst-channel error relative to that target’s ungraded result was {:.3f}×. The 1.25× increase {} the reference-uncertainty check. The publication was {} the field budget.'.format(r['key'],r['route'],c['error_ratio'],'survived' if c['resolved_harmful'] else 'did not survive',r['outcome']))
