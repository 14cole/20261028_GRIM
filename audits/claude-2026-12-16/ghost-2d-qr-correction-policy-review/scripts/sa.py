"""Summary of audit runs. usage: sa.py DIR [filter]"""
import json, glob, os, sys
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    n = os.path.basename(f)[:-5]
    if len(sys.argv) > 2 and sys.argv[2] not in n: continue
    d = json.load(open(f))
    if d.get('error'): print('%-22s ERROR %s' % (n, d['error'][:230])); continue
    c = d['checks']; M = lambda k: max((x.get(k) or 0) for x in c); fa = d.get('factors') or [{}]
    G = lambda k: [x.get(k) for x in fa]; sw = [s or {} for s in d['sweep']]
    print('%-22s n %5s %s cond %.1e | eq %.2e ph %.2e over %3d/%d | ret %.1e op %.1e | field %.1e | corr_cols %s before %s | fb %s restarts %s supQR %s | rank %s | t %.0f cpu %.0f peak %.0f %s' % (n, d['dofs'], d['backend'][4:], max(d['condition']) if isinstance(d['condition'], list) else (d['condition'] or 0),
        d['equilibrated'], d['physical'], d['columns_over_1e12'], d['columns'], M('equilibrated_of_retained_system_residual'), M('equilibrated_of_operator_term'), max(d['field']),
        G('retained_corrected_columns'), ['%.1e' % v if v else v for v in G('retained_before')], [s.get('fallback_columns') for s in sw], [s.get('support_restarts', 0) for s in sw], [s.get('support_qr_attempts', 0) for s in sw],
        d.get('max_rank'), d['seconds'], d['cpu_seconds'].get('compressed', 0), d['peak_mib'], ('W:'+d['warnings'][0][:60]) if d['warnings'] else ''))
