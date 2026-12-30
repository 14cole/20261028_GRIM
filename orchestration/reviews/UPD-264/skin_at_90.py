"""skin_at_90.py CHECKOUT: what skin_admittances of GHOST's fastener run gives for layers whose wave runs exactly along them (eps mu = 1 at 90 degrees), and the same sum written without a division by that wave's height number.
Per layer of thickness h with q = sqrt(eps mu - sin^2): the old sum divides by q, so at q = 0 it gives 0/0. With t = j tan(k q h)/q it needs no such division:
VV: S <- (S + q^2 t / eps) / (1 + eps S t); HH: S <- (S + mu t) / (1 + S q^2 t / mu)."""
import sys, types; sys.path[:0] = [sys.argv[1] + '/tools/GHOST']
import numpy as np
from ghost_backend.bor import fastener
from ghost_backend.bor.fastener import C0


def new(skin, materials, ghz, scale, aspects):
    k0 = 2 * np.pi * ghz * 1e9 / C0; along = np.sin(np.radians(np.asarray(aspects, float))) ** 2; heights = [h for _, h, _ in skin.lines]; out = []
    for channel in ('VV', 'HH'):
        s = np.zeros(len(along), complex)
        for medium, upper, lower in list(zip(skin.media, heights[:-1], heights[1:]))[::-1]:
            eps, mu = materials.get_medium(medium, ghz); square = complex(eps * mu) - along; turn = k0 * (upper - lower) * scale * np.sqrt(square)
            t = 1j * k0 * (upper - lower) * scale * np.where(turn == 0, 1., np.tan(turn) / np.where(turn == 0, 1., turn))
            s = (s + square / eps * t) / (1 + eps * s * t) if channel == 'VV' else (s + mu * t) / (1 + s * square * t / mu)
        with np.errstate(divide='ignore', invalid='ignore'): out.append(s if channel == 'VV' else np.where(s == 0, np.inf, 1 / s))
    return out


class Materials:
    def __init__(self, media): self.media = media
    def get_medium(self, number, ghz): return self.media[number]


def skin(thick):
    heights = [0.]
    for t in thick: heights.append(heights[-1] - t)
    return types.SimpleNamespace(media=list(range(len(thick))), lines=[(None, h, True) for h in heights])


rng = np.random.default_rng(1); looks = np.arange(0., 90.1, 1.); worst = 0.
for _ in range(2000):
    n = int(rng.integers(1, 5)); media = [(rng.uniform(1.05, 12) - 1j * 10 ** rng.uniform(-3, .7), rng.uniform(1, 4) - 1j * rng.choice([0, 10 ** rng.uniform(-3, .5)])) for _ in range(n)]
    s, m, ghz = skin(10 ** rng.uniform(-4, -2, n)), Materials(media), rng.uniform(1, 18)
    for a, b in zip(fastener.skin_admittances(s, m, ghz, 1., looks), new(s, m, ghz, 1., looks)): worst = max(worst, np.abs(a / b - 1).max())
print(f'2,000 random skins of 1 to 4 layers, 0 to 90 degrees: the two sums differ by at most {worst:.1e} of the value')
for name, media, thick in (('air', [(1 + 0j, 1 + 0j)], [.9e-3]), ('two layers of air', [(1 + 0j, 1 + 0j)] * 2, [.5e-3, .4e-3]), ('a coating on air', [(4 - .4j, 1 + 0j), (1 + 0j, 1 + 0j)], [.5e-3, .4e-3])):
    s, m = skin(thick), Materials(media)
    with np.errstate(all='ignore'): a, b = fastener.skin_admittances(s, m, 10., 1., [89., 90.]), new(s, m, 10., 1., [89., 90.])
    print(f'{name:18s} 89 and 90 degrees  VV impedance, GHOST:', ' '.join(f'{v:.4g}' for v in a[0]), ' new:', ' '.join(f'{v:.4g}' for v in b[0]), '| HH admittance, GHOST:', ' '.join(f'{v:.4g}' for v in a[1]), ' new:', ' '.join(f'{v:.4g}' for v in b[1]))
