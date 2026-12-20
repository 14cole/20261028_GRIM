"""Agreement with the one-thread dense LU reference, per frequency and polarisation. usage: acc.py OUTDIR
error = max |E - Eref| / peak of that channel at that frequency; dB and degrees over samples at least 1e-4 of the peak (the draft benchmark's own definitions);
null = same error restricted to the 5 % weakest samples of the channel; cond = the product's own condition estimate."""
import json, glob, os, sys, numpy as np
o = sys.argv[1]; J = {os.path.basename(f)[:-5]: json.load(open(f)) for f in sorted(glob.glob(o + '/*.json'))}
for ref in sorted(t for t in J if t.endswith('.ref') and J[t]['outcome'] == 'result'):
    c = ref[:-4]; E = np.load('%s/%s.npy' % (o, ref)); fs = J[ref]['frequencies']; peak = np.abs(E).max(axis=1, keepdims=True)
    print('== %s  reference backends %s' % (c, sorted({u['backend'] for u in J[ref]['units'].values()})))
    print('   dynamic range of the reference (min/peak) VV, HH per frequency:', [['%.0e' % (np.abs(E[i, :, p]).min()/peak[i, 0, p]) for p in (0, 1)] for i in range(len(fs))], ' HH/VV peak ratio', ['%.2g' % (peak[i, 0, 1]/peak[i, 0, 0]) for i in range(len(fs))])
    for t in sorted(J):
        if not t.startswith(c + '.') or t == ref or J[t]['outcome'] != 'result': continue
        j = J[t]; X = np.load('%s/%s.npy' % (o, t)); err = np.abs(X - E)/peak; vis = np.abs(E) >= 1e-4*peak; ratio = np.where(vis, X/E, 1)
        weak = np.abs(E) <= np.quantile(np.abs(E), .05, axis=1, keepdims=True)
        thr = sorted({str(u['threads']) for u in j['units'].values()}); back = sorted({u['backend'] for u in j['units'].values()})
        print('   %-26s %-10s %s threads %s rss %.0f MiB %.1fs' % (t[len(c)+1:], j['mode'], back, thr, j['rss_mib'], j['seconds']))
        for i, f in enumerate(fs):
            u = j['units'][str(f)]
            print('      %6g GHz n=%5d cond %.1e | VV err %.1e dB %.1e deg %.1e null %.1e | HH err %.1e dB %.1e deg %.1e null %.1e' % (f, u['dofs'], u['cond'] or float('nan'),
                  err[i, :, 0].max(), np.abs(20*np.log10(np.abs(ratio[i, :, 0]))).max(), np.abs(np.angle(ratio[i, :, 0], deg=True)).max(), np.where(weak, err, 0)[i, :, 0].max(),
                  err[i, :, 1].max(), np.abs(20*np.log10(np.abs(ratio[i, :, 1]))).max(), np.abs(np.angle(ratio[i, :, 1], deg=True)).max(), np.where(weak, err, 0)[i, :, 1].max()))
