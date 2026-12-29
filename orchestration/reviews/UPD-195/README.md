# UPD-195, GHOST: thin dielectric strips, and the message about round bodies of two dielectrics

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8178051457), `3e3519a1`, two commits. They correct the two faults that the [second review round](../../cross_review/results/second_round/ghost.md) found in GHOST. The Codex session found both by itself too.

**State: approved.**

## Thin strips

Open strips of a thin dielectric (TYPE 1, `thin_dielectric`) against the same strip drawn with its real thickness (TYPE 3). Largest error over 8 angles in percent of the peak, worst frequency / median:

| Strip | Mesh N | VV, `main` | VV, now | HH, now |
| --- | --- | --- | --- | --- |
| 150 × 0.5 mm, ε 4.2 − 0.04j, 3.3 to 3.8 GHz | 0 | 7.82 / 0.63 | 0.22 / 0.22 | 0.11 |
| 100 × 0.25 mm, ε 2.8, 8 to 13 GHz | 0 | 1.40 / 0.21 | 0.13 / 0.10 | 0.22 |
| 60 × 0.5 mm, ε 4.2, 2 to 6.5 GHz | 0 | 7.09 / 0.53 | 0.58 / 0.46 | 0.32 |
| 120 × 0.5005 mm, ε 2, 0.8 to 1.2 GHz | −156 | 51.87 / 0.30 | 0.16 / 0.16 | 0.32 |
| 100 × 0.4 mm, ε 3, μ 2.5 − 0.3j, 2 to 6.2 GHz | −40 | 1.97 / 0.77 | 0.80 / 0.76 | 0.63 |
| 100 × 0.4 mm, ε 9 − 4j, 2 to 5.6 GHz | 0 | 0.39 / 0.35 | 0.39 / 0.35 | 0.33 |
| 100 × 0.4 mm, ε 1.5, μ 4, 2 to 6.8 GHz | 0 | 0.23 / 0.11 | 0.23 / 0.11 | 0.32 (`main` 1.45) |
| 100 × 0.4 mm, ε 0.6, 2 to 8 GHz | −156 | 4.07 / 0.31 | 0.84 / 0.16 | 0.40 |
| 80 × 1 mm, ε 3.4 − 0.02j, 2 to 3.5 GHz | 0 | 2.94 / 0.72 | 0.71 / 0.63 | 0.30 |

- Meshes with N 0 and −156, and the first four strips with −40 too, now give the same within 0.2% of the peak.
- Dense, hierarchical and FMM agree, with and without magnetic loss.
- Closed rings against the exact series, 1 to 8 GHz: as before, at most 0.7% off.
- In the window, with everything as the page has it, a sweep from 3.3 to 3.8 GHz stopped in `main` with "Certified 2-D mesh convergence failed". Now it solves all 11 frequencies, 0.0 to 0.6 dB from the real strip at levels down to −72 dB.
- Layers thicker than the law allows are refused as before.

Script: [ghost_strips.py](../../cross_review/results/second_round/scripts/ghost_strips.py) and [ghost_strip_window.py](../../cross_review/results/second_round/scripts/ghost_strip_window.py).

## Round bodies of two dielectrics without metal

Still refused, but the message now says why: "a body of several dielectrics without a conductor". It used to speak of a TYPE 2 conductor that wasn't in the drawing.

## Tests

- Linux: all 41 GHOST test files pass, and the checks of GHOST's results, of the hand-over between the tabs and of FREDDY.
- Results without a thin dielectric layer are the same to the last digit. The four standard cases with one move by at most 0.06% of the peak.
- Windows: the session's own run passed with this code. The message about round bodies ran on Linux only; the run that starts with `main` covers it.
- Static checks, names and spelling: nothing found.
