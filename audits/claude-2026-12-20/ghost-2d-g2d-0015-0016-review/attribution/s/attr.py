"""Reviewer's attribution table from blk.py source solves, compared with the study's published transpose projections where available.
usage: attr.py AUDIT_DIR RUN_RAW_DIR [PUBLISHED_DUAL_DIR prefix_map]"""
import sys, json, glob, os, numpy as np
ad, raw = sys.argv[1:3]; pub = sys.argv[3] if len(sys.argv) > 3 else None
dense = np.load(os.path.join(ad, 'dense.npy')); pk = np.abs(dense).max(axis=0); meta = json.load(open(os.path.join(ad, 'dense.json')))
print('dense cond', meta['cond'], 'gate', meta['gate'], 'layouts', [(l['polarization'], [l[k] for k in ('0,minus', '0,plus', '1,minus', '1,plus')]) for l in meta['layouts']])
names = ['total', 'retained', 'op outer flux', 'op outer trace', 'op inner flux', 'op inner trace']
for p in sorted(glob.glob(os.path.join(ad, '*-sources.npy'))):
    name = os.path.basename(p)[:-12]; src = np.load(p); comp = np.load(os.path.join(raw, name + '.npy')); diff = dense - comp       # = F(total) if the identity holds
    e = np.abs(diff)/pk; print('\n%s  field error VV %.4e HH %.4e  misses %d/%d  audit (phys, eq, columns over) %s' % (name, *e.max(axis=0), *(e > 1e-10).sum(axis=0), meta['audit'][name]))
    print('  closure: |F(total) - (dense - compressed)|/peak  VV %.2e HH %.2e ;  |F(total) - F(retained) - sum F(op blocks)|/peak VV %.2e HH %.2e' % (*(np.abs(src[:, :, 0] - diff)/pk).max(axis=0), *(np.abs(src[:, :, 0] - src[:, :, 1:].sum(axis=2))/pk).max(axis=0)))
    for c, ch in enumerate(('VV', 'HH')):
        j = int(e[:, c].argmax()); share = [float((src[j, c, k]/diff[j, c]).real) for k in range(1, 6)]
        print('  %s worst angle %d: shares of the error along its own direction: %s' % (ch, j, ', '.join('%s %.4f' % (n, s) for n, s in zip(names[1:], share))), ' max |term|/peak:', ', '.join('%.2e' % (np.abs(src[:, c, k]).max()/pk[c]) for k in range(1, 6)))
    if pub:
        q = os.path.join(pub, sys.argv[4] + name.split('-')[1] + '.npy')
        if os.path.exists(q):
            a = np.load(q)   # angle, channel, 13: col0 L(y-x); 1-4 operator terms by block (contribution to y-x); 5-8 retained; 9-12 dense
            mine_op = -src[:, :, 2:6]; mine_ret = -src[:, :, 1]
            print('  vs published: field diff %.2e ; operator blocks %s ; retained total %.2e   (all /peak, max over angles)' % ((np.abs(a[:, :, 0] - (comp - dense))/pk).max(), ' '.join('%.2e' % (np.abs(a[:, :, 1 + k] - mine_op[:, :, k])/pk[None, :]).max() for k in range(4)), (np.abs(a[:, :, 5:9].sum(axis=2) - mine_ret)/pk).max()))
