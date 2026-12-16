"""Summary of the egg audits (aud74.py).  usage: ana74a.py AUD_DIR OUT.json"""
import glob, json, os, sys
d, out = sys.argv[1:3]; rows = []
print('%-24s %9s %5s | equil. %8s phys %8s >1e-12 | dense LU: phys %8s | field vs refined dense: compressed VV/HH %17s | dense LU %17s | dense with matrix noise 2e-13 %17s | fwd err comp %8s LU %8s | s %5s MiB %5s store MiB %6s rank %s' % ('case', 'cond', 'used', '', '', '', '', '', '', '', '', '', '', '', ''))
for p in sorted(glob.glob(d+'/*.json')):
    j = json.load(open(p)); t = os.path.basename(p)[:-5]
    if j.get('error'): print(t, 'ERROR', j['error']); continue
    f = lambda k: '%.2e/%.2e' % (j[k]['VV'], j[k]['HH'])
    row = dict(case=t, **{k: j.get(k) for k in ('condition', 'used', 'gate', 'equilibrated', 'physical', 'columns_over_1e12', 'columns', 'dense_physical', 'dense_equilibrated', 'field_compressed_vs_dense', 'field_compressed_vs_refined',
               'field_dense_vs_refined', 'field_perturbed_matrix_vs_refined', 'compressed_forward_error', 'dense_lu_forward_error', 'compressed_seconds', 'compressed_peak_mib', 'retained_bytes', 'max_rank', 'preconditioners', 'dofs', 'stages')})
    rows.append(row)
    print('%-24s %9.3e %5s | %8.2e %8.2e %3d/%d | %8.2e | %17s | %17s | %17s | %8.2e %8.2e | %5.1f %5.0f %6.1f %s' % (t, j['condition'], j['used'], j['equilibrated'], j['physical'], j['columns_over_1e12'], j['columns'], j['dense_physical'],
          f('field_compressed_vs_refined'), f('field_dense_vs_refined'), f('field_perturbed_matrix_vs_refined'), j['compressed_forward_error'], j['dense_lu_forward_error'], j['compressed_seconds'], j['compressed_peak_mib'], sum(j['retained_bytes'])/2**20, j['max_rank']))
json.dump(rows, open(out, 'w'), indent=1)
