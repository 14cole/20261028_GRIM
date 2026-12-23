"""Compare certificate evidence of a run with the true error against the dense reference.  check.py CASE CERT.json RUN.npz"""
import json, sys
import numpy as np
DB = 20/np.log(10)
def cx(v): v = np.asarray(v); return v[:, 0]+1j*v[:, 1]
def check(case, cert, run):
    ref = np.load('/tmp/scratch/ref/%s.361.npz' % case)['fields'].reshape(-1, 2)
    got = np.load(run)['fields'].reshape(-1, 2)
    out = []
    for ev in json.load(open(cert)):
        col = dict(TE=0, TM=1)[ev['polarization']]
        F, f = ref[:, col], got[:, col]
        # the captured G gives the unsigned amplitude of the solver; match the sample convention by one constant
        c = np.vdot(cx(ev['fields']), f)/np.vdot(cx(ev['fields']), cx(ev['fields']))
        a = abs(F); keep = a >= a.max()/100
        true = DB*abs(np.log(abs(f)/a)); e = F-f
        row = dict(case=case, pol=ev['polarization'], n=ev['n'], tol=ev['operator']['tolerance'], constant=[c.real, c.imag],
                   match=float(abs(c*cx(ev['fields'])-f).max()/a.max()), true_db_40=float(true[keep].max()), true_db_all=float(true.max()),
                   true_complex_db_40=float(DB*np.max(abs(e)[keep]/a[keep])), peak=float(abs(e).max()/a.max()))
        if 'report' in ev:
            r = ev['report']['40.0']
            row.update(rows=r['rows'], bound_db_40=r['db_signed_bound'], inc3_db_40=r['db_incoherent'], alg_db_40=r['db_algebraic'], coherence=r['coherence'], coherence_noise=r['coherence_noise'],
                       sample_fraction=ev['sample_fraction'])
            est = c*(cx(ev['algebraic'])+cx(ev['signed']))
            row['angle_cover'] = float(np.mean((abs(e-est) <= 3*np.array(ev['stderr'])*abs(c)+1e-300)[keep]))
        if 'free_report' in ev: row.update(free_rows=ev['free_report']['40.0']['rows'], free_bound_db_40=ev['free_report']['40.0']['db_signed_bound'])
        if 'controlled_report' in ev:
            r = ev['controlled_report']['40.0']; g = f + c*cx(ev['controlled_algebraic'])
            row.update(corrected_db_40=float(DB*np.max(abs(np.log(abs(g)/a))[keep])), corrected_db_all=float(DB*np.max(abs(np.log(abs(g)/a)))),
                       corrected_complex_db_40=float(DB*np.max(abs(F-g)[keep]/a[keep])),
                       corrected_bound_db_40=float(r['db_signed_bound']), estimate_db_40=float(r.get('db_correction', r['db_algebraic'])), skeleton_fraction=ev['skeleton_fraction'])
        if 'stream' in ev:
            g = f + c*cx(ev['stream'])
            row.update(stream_db_40=float(DB*np.max(abs(np.log(abs(g)/a))[keep])), stream_db_all=float(DB*np.max(abs(np.log(abs(g)/a)))),
                       stream_estimate_db_40=float(DB*np.max(abs(cx(ev['stream'])*c)[keep]/a[keep])))
        row.update(seconds={k: round(v, 3) for k, v in ev['seconds'].items()}, cpu={k: round(v, 3) for k, v in ev['cpu_seconds'].items()}, adjoint_rank=ev['adjoint_rank'],
                   operator_coefficients=ev['operator']['coefficient_fraction'])
        out.append(row)
    return out
if __name__ == '__main__':
    for row in check(*sys.argv[1:4]): print(json.dumps(row))
