"""touchstone_cases.py CHECKOUT: 18 Touchstone files written by hand (keywords in other places, comments, noise data, no [End], a half row): what FREDDY reads."""
import sys, pathlib, tempfile
T = sys.argv[1]; sys.path[:0] = [T+'/tools/FREDDY']
from ibc.s_parameters import read_s_parameters
R = ['1 .1 0 .9 0 .9 0 .1 0', '2 .1 10 .9 0 .9 0 .1 0', '3 .1 20 .9 0 .9 0 .1 0', '4 .1 30 .9 0 .9 0 .1 0']; N = ['1 2 .3 40 .5', '2 2 .3 40 .5']
H = '# GHz S MA R 50'; V = ['[Version] 2.0', H, '[Number of Ports] 2', '[Two-Port Data Order] 21_12']
C = {
 'v2 count with a comment': V+['[Number of Frequencies] 4 ! four', '[Network Data]', *R, '[End]'],
 'v2 count in capitals': V+['[NUMBER OF FREQUENCIES] 4', '[Network Data]', *R, '[End]'],
 'v2 count, noise frequencies, noise': V+['[Number of Frequencies] 4', '[Number of Noise Frequencies] 2', '[Reference] 50 50', '[Network Data]', *R, '[Noise Data]', *N, '[End]'],
 'v2 reference over two lines': V+['[Number of Frequencies] 4', '[Reference]', '50 50', '[Network Data]', *R, '[End]'],
 'v2 begin information': V+['[Number of Frequencies] 4', '[Begin Information]', 'made by hand', '[End Information]', '[Network Data]', *R, '[End]'],
 'v2 no count': V+['[Network Data]', *R, '[End]'],
 'v2 no End': V+['[Number of Frequencies] 4', '[Network Data]', *R],
 'v2 text after End': V+['[Number of Frequencies] 4', '[Network Data]', *R, '[End]', 'something else 1 2 3'],
 'v2 row over two lines': V+['[Number of Frequencies] 4', '[Network Data]', *[x for r in R for x in (' '.join(r.split()[:5]), ' '.join(r.split()[5:]))], '[End]'],
 'v1 noise': [H, *R, *N], 'v1 no noise': [H, *R], 'v1 comment before noise': [H, *R, '! noise', *N],
 'v1 row over two lines': [H, *[x for r in R for x in (' '.join(r.split()[:5]), ' '.join(r.split()[5:]))]],
 'v1 empty': [H], 'v1 noise starting above the last frequency': [H, *R[:2], '3 2 .3 40 .5', '4 2 .3 40 .5'],
 'v1 text in the noise data': [H, *R, *N, 'end of file'], 'v1 noise, then a comment of nine words': [H, *R, *N, '! a b c d e f g h i'],
 'v1 half row then rows': [H, R[0], R[1], '2 .1 10 .9 0', R[2], R[3]],
}
for name, lines in C.items():
    p = pathlib.Path(tempfile.mkdtemp())/('x.ts' if name.startswith('v2') else 'x.s2p'); p.write_text('\n'.join(lines)+'\n')
    try: s = read_s_parameters(p); out = f'read {len(s.freq_ghz)} rows'
    except Exception as e: out = f'{type(e).__name__}: {e}'
    print(f'{name:45s} {out}')
