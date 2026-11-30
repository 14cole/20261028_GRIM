After the scan, before any holdout fields. One fixed policy on each exact smooth ellipse. Four geometries, labels / semi-major and semi-minor axes (m) / GHz / complex eps / complex mu:

- w1 0.034,0.023; 3.8; 4.07-0.015i; 1.0
- w2 0.038,0.0089; 11; 6.8-0.22i; 1.05-0.01i
- w3 0.032,0.025; 14.2; 5.2-0.00001i; 1.0. A low-loss challenge; exact resonance has not been assumed.
- w4 0.04,0.005; 8; 2.8-0.18i; 1.21-0.025i.

Confocal source curves at elliptic coordinate (1 +/- 0.75) u0, where u0 = atanh(b/a).
N = next multiple of 16 at or above max(32, 16 + 2.5*abs(k0*sqrt(eps*mu))*a, 12/(0.75*u0)).
Each side has N sources, 2N fitting points, 3N disjoint residual points. All 180 incident angles in steps of 2 degrees with both TE and TM. Publish only when all normalized held-out interface equations are <= 1e-3. Count withheld/refused fields and elapsed time. No shape-specific tuning or retry.
Independent H/2, H/4 Galerkin P2 polygon ladders at 128, 256 and 512 vertices; compare final two second-order extrapolants. The maximum difference between published complex fields and the finer extrapolant must be <=1e-3 of each channel's reference peak. Accept reference quality for that decision only when two extrapolants agree within 0.2e-3. One wrong publication stops the candidate. These are smooth exact contours supplied by construction.
