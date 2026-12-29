"""ghost2.py: narrower bands and rounded frequencies. Largest repeat of ONE target inside the shown area, true even samples, rounded positions in the file."""
import sys; from ghost import *
az = np.round(np.arange(-3, 3.001, .1), 6)
def both(tag, t, dec, fr, places):
    half = C0 / (4 * fr[-1] * 1e9 * np.radians(np.mean(np.diff(t))))
    for q in places:
        go(f'{tag} exact, x={q} of half', t, np.round(t, 7), fr, fr, q * half)
        go(f'{tag} {dec} decimals half up', t, half_up(t, dec), fr, fr, q * half)
def freq(tag, t, dec, places):
    half = C0 / (4 * np.mean(np.diff(t)) * 1e9)
    for q in places:
        go(f'{tag} exact, y={q} of half', az, az, t, np.round(t, 7), 0., q * half)
        go(f'{tag} {dec} decimals half up', az, az, t, half_up(t, dec), 0., q * half)
fr = np.round(np.arange(9.8, 10.2001, .02), 9)
both('0.15 deg, 9.8-10.2 GHz,', .15 * np.arange(-40, 41), 1, fr, (.1, .3, .5))
both('0.25 deg, 9.8-10.2 GHz,', .25 * np.arange(-40, 41), 1, fr, (.1, .3))
both('0.015 deg, 9.8-10.2 GHz,', .015 * np.arange(-100, 101), 2, fr, (.1, .3))
freq('25 MHz, 8-12 GHz,', 8 + .025 * np.arange(161), 2, (.1, .3, .5))
freq('15 MHz, 9-11 GHz,', 9 + .015 * np.arange(134), 2, (.1, .3, .5))
