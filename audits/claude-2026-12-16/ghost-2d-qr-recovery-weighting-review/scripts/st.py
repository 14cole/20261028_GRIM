import json, glob, os, sys
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    j = json.load(open(f)); n = os.path.basename(f)[:-5]
    if len(sys.argv) > 2 and sys.argv[2] not in n: continue
    if j.get('error'): print('%-22s ERROR %s %s' % (n, j['error'][:110], j.get('tiledefect') or '')); continue
    cm = j.get('compressed') or [{}]; fa = j.get('factors') or [{}]
    if 'equilibrated' not in j: print('%-22s n %5s t %.1f cpu %.1f peak %.0f bytes %s coeff %s val %s' % (n, j['dofs'], j['seconds'], sum(j['cpu_seconds'].values()), j['peak_mib'], j.get('retained_bytes'), [c.get('geometry_coefficients') for c in cm], [c.get('validation_rows') for c in cm])); continue
    print('%-22s n %5s %-10s cond %.1e eq %.2e ph %.2e over %3s/%s field %.1e | product sampled %s native %.1e | corr %s val %s | t %4.0f peak %5.0f %s' % (n, j['dofs'], j['backend'][4:], max(j['condition']) if isinstance(j['condition'], list) else (j['condition'] or 0), j['equilibrated'], j['physical'], j['columns_over_1e12'], j['columns'], max(j['field']),
        ['%.1e' % (f_.get('max_sampled_backward_error') or 0) for f_ in fa], max((c.get('sampled') or 0) for c in j['checks']), [x.get('retained_corrected_columns') for x in fa], [c.get('validation_rows') for c in cm], j['seconds'], j['peak_mib'], j.get('tiledefect') and [(d['mode'], d['relative'], d['rows_in_validation']) for d in j['tiledefect'] if 'relative' in d] or ''))
