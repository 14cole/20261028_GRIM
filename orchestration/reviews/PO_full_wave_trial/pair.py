import sys, numpy as np; from looks import dB
def pair(a, b, label):
    x, y = (dB(np.load(f)['F'][:, :2]) for f in (a, b)); az = np.load(a)['az']; n = np.repeat(az[:, None] <= 30, 2, 1); e = x - y; q = lambda w, l: f'{100 * (np.abs(e)[w] <= l).mean():5.1f}'; al = np.ones_like(n)
    print(f'{label:44s} all looks within 0.5/1/3 dB {q(al, .5)} {q(al, 1)} {q(al, 3)}; nose {q(n, .5)} {q(n, 1)} {q(n, 3)}; most {np.abs(e).max():.1f}, average {e.mean():+.2f} dB')
if __name__ == '__main__':
    for s in sys.argv[1:]: a, b = s.split(','); pair(a, b, s.replace('.npz', ''))
