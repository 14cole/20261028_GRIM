"""Independent recomputation of the accuracy-policy tables from the archived field arrays (no solver involved).
usage: python3 -I arch.py EXTRACTED_ARCHIVE_DIR CSV_NAME LABEL OUT.json
Each record: test field and same-mesh dense reference, columns VV, HH.  All levels are relative to the reference channel peak."""
import csv, json, sys, os
import numpy as np
root, table, label, out = sys.argv[1:5]
LIMIT = float(np.sin(np.deg2rad(1e-5))); DB = 1e-5; PH = 1e-5
rows = list(csv.DictReader(open(os.path.join(root, table)))); res = []
for row in rows:
    tag = row['tag']; x = np.load(os.path.join(root, 'raw', tag+'.npy'), allow_pickle=False); ref = np.load(os.path.join(root, 'raw', tag.split('.')[0]+'.ref.npy'), allow_pickle=False)
    peak = abs(ref).max(axis=0); amp = abs(ref)/peak; err = abs(x-ref)/peak; above = amp >= 1e-4
    with np.errstate(divide='ignore', invalid='ignore'):
        db = abs(20*np.log10(abs(x)/abs(ref))); ph = abs(np.degrees(np.angle(x*np.conj(ref))))
    crit = err/np.maximum(amp, 1e-4)
    r = dict(tag=tag, case=row['case'], mode=row['mode'], points=int(x.size), min_db=float(20*np.log10(amp.min())), below80=int((~above).sum()), below60=int((amp < 1e-3).sum()),
             field=float(err.max()), strict_field=bool(err.max() <= 1e-10), db_above=float(db[above].max()), ph_above=float(ph[above].max()),
             floor_abs=float(err[~above].max()) if (~above).any() else 0., complex=float(crit.max()),
             pass_db=bool(db[above].max() <= DB), pass_ph=bool(ph[above].max() <= PH), pass_complex=bool(crit.max() <= LIMIT),
             # separate dB + phase above the floor and absolute error below it (the archived 'output_ok' definition is recomputed, not read)
             pass_sep=bool(db[above].max() <= DB and ph[above].max() <= PH and (err[~above].max() if (~above).any() else 0.) <= 1e-4*LIMIT),
             csv_output_ok=row['output_ok'] == 'True', csv_numerical_ok=row['numerical_ok'] == 'True', csv_strict_ok=row['strict_ok'] == 'True', csv_old_field_ok=row['old_field_ok'] == 'True',
             csv_num_miss=int(row['num_miss']) if row.get('num_miss') not in (None, '') else None, condition=float(row['condition']) if row.get('condition') not in (None, '') else None)
    # unrestricted dB/phase (no floor) to show what the floor hides
    r['db_all'] = float(np.nanmax(db)); r['ph_all'] = float(np.nanmax(ph)); res.append(r)
n = len(res); S = lambda k: sum(bool(r[k]) for r in res)
summary = dict(label=label, comparisons=n, distinct_cases=len({r['case'] for r in res}), columns_points=sum(r['points'] for r in res),
    strict_field_pass=S('strict_field'), csv_strict_all=S('csv_strict_ok'), csv_numerical_ok=S('csv_numerical_ok'),
    pass_db=S('pass_db'), pass_phase=S('pass_ph'), pass_separate=S('pass_sep'), pass_complex=S('pass_complex'), csv_output_ok=S('csv_output_ok'),
    separate_and_numerical=sum(r['pass_sep'] and r['csv_numerical_ok'] for r in res), complex_and_numerical=sum(r['pass_complex'] and r['csv_numerical_ok'] for r in res),
    disagree_field_flag=sum(r['strict_field'] != r['csv_old_field_ok'] for r in res), disagree_output_flag=sum(r['pass_sep'] != r['csv_output_ok'] for r in res),
    complex_vs_separate_differ=[r['tag'] for r in res if r['pass_complex'] != r['pass_sep']],
    records_with_samples_below_80=[(r['tag'], r['below80'], round(r['min_db'], 2)) for r in res if r['below80']], records_below_60=sum(r['below60'] > 0 for r in res),
    worst_complex=max(res, key=lambda r: r['complex'])['tag'], worst_complex_value=max(r['complex'] for r in res), limit=LIMIT,
    numerical_fail_but_field_pass=sum((not r['csv_numerical_ok']) and r['strict_field'] for r in res), numerical_pass_but_field_fail=sum(r['csv_numerical_ok'] and not r['strict_field'] for r in res),
    max_ratio_complex_over_phase_rad=max(r['complex']/max(np.deg2rad(r['ph_above']), 1e-300) for r in res))
json.dump(dict(summary=summary, records=res), open(out, 'w'), indent=1); print(json.dumps(summary, indent=1))
