import json, glob, os, sys
for f in sorted(glob.glob(sys.argv[1]+'/*.json')):
    d = json.load(open(f)); n = os.path.basename(f)[:-5]
    if 'mesh' in d:
        m = d['mesh']; print('%-16s MESH ppw %s dofs %s: peak-norm %.1e  dB>-40 %.1e  dB>-80 %.1e  phase>-80 %.1e deg  null %.0f dB' % (n, m['ppw'], m['dofs'], m['peak_normalised_complex'], m['max_db_above_-40'], m['max_db_above_-80'], m['max_phase_deg_above_-80'], m['deepest_null_db'])); continue
    for r in d['runs']:
        print('%-12s cond %.1e eta %.0e equil %.1e dx %.1e | peak-norm %.1e amp %.0f | dB>-80 %.1e ph>-80 %.1e | null %.0f dB below-80: %s abs %s | eng %s strict-field %s' % (n, d['condition'] or 0, r['eta'], r['realised_equilibrated'], r['solution_relative_change'],
            r['peak_normalised_complex'], r['peak_normalised_complex']/r['realised_equilibrated'], r['max_db_above_-80'], r['max_phase_deg_above_-80'], r['deepest_null_db'], r['samples_below_-80'], r['abs_error_below_-80_over_peak'], r['pass_engineering'], r['pass_field_1e-10']))
