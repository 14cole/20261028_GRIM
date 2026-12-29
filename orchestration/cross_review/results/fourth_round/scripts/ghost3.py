"""ghost3.py: the azimuth case with a narrow band; repeats are looked for at the range of the target only (|y| < .1 m). Also what a real second target reads."""
import sys; from ghost import *
def cross(title, t, a, fr, x, others=()):
    F = field_canon([(x, 0., 0., 0.), *others], t, fr); d = grid(a, 0., fr, F); img, band = mask_image(d, aperture_mode='coherent')
    X, Y = np.asarray(band['x_range']), np.asarray(band['y_range']); m = np.asarray(band['magnitude'], float); j = np.abs(Y) < .1; sx = band['supported_half_extent'][0]
    row = m[:, j].max(axis=1); row = np.where((np.abs(X) <= sx) & (np.abs(X - x) > .2), row, 0.); i = int(np.argmax(row))
    s = ' '.join(f'{k}={v}' for k, v in band.items() if k in ('az_nonuniformity', 'az_gap_count'))
    print(f'{title:44s} shown ±{sx:.2f} m, target at {x:+.2f} m {peak(band, x, 0., .08)[0]:+.2f} dB; next highest {20*np.log10(max(row[i], 1e-9)):6.1f} dB at x={X[i]:+.2f} | {s}', flush=True)
if __name__ == "__main__":
  for step, dec, n, fr in ((.15, 1, 81, np.round(np.arange(9.8, 10.2001, .02), 9)), (.15, 1, 81, np.round(np.arange(9.5, 10.5001, .02), 9)), (.25, 1, 61, np.round(np.arange(9.8, 10.2001, .02), 9)), (.075, 2, 121, np.round(np.arange(9.8, 10.2001, .02), 9)), (.015, 2, 201, np.round(np.arange(9.8, 10.2001, .02), 9)), (1/3, 1, 61, np.round(np.arange(9.8, 10.2001, .02), 9))):
      t = step * (np.arange(n) - n // 2); half = C0 / (4 * fr[-1] * 1e9 * np.radians(step))
      for q in (.2, .4):
        cross(f'{step:.3g} deg {fr[0]}-{fr[-1]} exact', t, np.round(t, 9), fr, q * half); cross(f'{step:.3g} deg {fr[0]}-{fr[-1]}, {dec} dec half up', t, half_up(t, dec), fr, q * half)
