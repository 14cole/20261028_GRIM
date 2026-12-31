# Full wave for whole vehicles in the PO Solver tab: the trial repeated

PO Solver session's trial of 2026-12-31, outside GRIM ([result](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244360225), [scripts](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8244360513)). Repeated on 2026-12-31 with another solver and another mesher. Nothing of it is in GRIM yet.

**Result: the trial's numbers hold. Its open danger, false resonances, has a cheap remedy that works, also in single precision and in thin bodies. A version for users needs that remedy and a refusal of bodies that are not one closed skin from the start.**

## Who built what

- **Reference here:** a full-wave solver (method of moments, electric field equation, double precision) that the orchestrator session wrote for an [earlier review](../../cross_review/results/fifth_round/scripts/po/mom.py), on even meshes that gmsh makes from the exact shape ([`gm.py`](gm.py)). It is within 0.3 dB of exact spheres and not part of GRIM.
- **The trial:** solver and mesher by the PO Solver session, triangle kernel by Codex. It starts from CAD-like meshes of about 2,000 triangles with sides of up to 81 in. I ran its posted scripts unchanged, apart from the folders. `cad.py` here is the trial's own file with the shapes.

## Single looks

Bare metal, azimuth 0 to 180 degrees from the nose by 1, elevations 0, 10, 20 and 30, VV and HH. Counted are the looks where my two meshes agree within 0.5 dB. Shares within 3 dB, all / within 30 degrees of the nose:

| Body | GHz | Looks counted (nose) | Combined solver | Whole vehicle | PO alone | Check box |
| --- | --- | --- | --- | --- | --- | --- |
| Codex's rocket, four fins, 96 in | 1.5 | 1,360 (215) | 99.9 / 100% | 99.9 / 100% | 43.2 / 16.3% | 51.6 / 20.5% |
| same | 3 | 1,106 (146) | 99.2 / 99.3% | 99.5 / 98.6% | 55.2 / 21.2% | 59.0 / 34.9% |
| Missile with four canards, 84 in | 1.5 | 1,396 (220) | 99.9 / 99.5% | 99.9 / 99.5% | 49.7 / 45.0% | 51.6 / 41.4% |
| Cruise missile, straight wing, 96 in | 1.5 | 1,403 (238) | 99.8 / 100% | 99.9 / 100% | 48.6 / 46.2% | 49.5 / 50.0% |
| Four mid wings, four tail fins, 100 in | 1.5 | 1,318 (225) | 99.4 / 100% | 99.5 / 99.6% | 42.3 / 29.8% | 45.5 / 33.3% |

"Check box" is "Solve the round body with GHOST". PO and check box are `main` (`ababc8cf`) on the same CAD-like meshes. The worst miss is 7.7 dB for the combined solver and 5.3 dB for the whole vehicle.

- My meshes at 1.5 GHz have sides of about 0.11 to 0.15 wavelengths (8,088 to 13,608 unknowns), at 3 GHz 0.2 and 0.22 (13,575 and 11,424). So the row at 3 GHz is the weaker check.
- Without the 0.5 dB rule, against my finer mesh alone, the combined solver is within 3 dB at 97.9 to 99.7% of all looks at 1.5 GHz and 96.4% at 3 GHz, the whole vehicle at 97.9 to 99.7% and 98.5%.
- A coarse mesh costs little: my solver with sides of 0.2 wavelengths (3,621 to 6,372 unknowns) is within 3 dB of my finer mesh at 97.3 to 99.3% of all looks. With sides of 0.3 Codex counts 95.8 to 98.0% on three such bodies, all misses more than 20 dB below the peak ([A2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245737229)).

## False resonances

The electric field equation alone can't tell the wanted currents from those of a field that lives only inside the closed body. Such a field exists at certain frequencies. In the exact equation its currents send nothing outward. In a mesh they do.

[`poles.py`](poles.py) finds these frequencies with their widths, and what each does to every look. [`often.py`](often.py) adds them up over the band:

| Body, unknowns | Band | False resonances | Half width, median (largest) | Frequencies with any look more than 3 dB off | With more than 1% of the looks off | Worst frequency |
| --- | --- | --- | --- | --- | --- | --- |
| Codex's rocket, 3,621 | 80 MHz around 1.5 GHz | 16 | 0.008 (0.059) MHz | 4.3% | 0.5% | 39% of the looks off |
| Missile with canards, 4,461 | same | 7 | 0.015 (0.020) MHz | 2.9% | 0.3% | 78% |
| Codex's rocket, 11,424 | 10 MHz at 3 GHz | 4 | 0.070 (0.098) MHz | 27% | 0.3% | 1% |
| Missile with canards, 8,736 | 20 MHz at 3 GHz | 3 | 0.115 (0.284) MHz | 57% | 2.8% | 4% |

So a single frequency seldom goes badly wrong, but a long list of them will meet one, by up to 47 dB in a look, and nothing tells the user. In another mesh they lie elsewhere: on a sphere of 0.1 m radius the first ones, exactly at 1309.1 MHz, move from 1322 to 1311 MHz between sides of 30 and 12 mm.

**The remedy** comes from Codex's [eighteenth review](../../cross_review/results/po_codex/README.md): also ask that the electric field be zero at points inside the body, in the least squares sense. With the factors of the matrix Z at hand it takes a few more right-hand sides and one small system, [`remedy` in `cure.py`](cure.py):

```
x0 = Z^-1 V                      the currents as they are
Y  = P Z^-1                      P: field at the inside points of each unknown, three rows per point
A S B^H = Y                      singular values, in double precision
U  = Z^-1 B
x  = x0 + U [S / (S^2 + 1/w^2)] A^H (e - P x0)          e: incoming field at the points, w: weight
```

`w` is 0.003 to 0.01 times the median row of Z over the median row of P (their norms). On every false resonance that I found, at its exact frequency, 20 points, against the same looks without the resonance's part:

| False resonances | Weight | Looks more than 3 dB off as it is | Most | With the remedy | Most |
| --- | --- | --- | --- | --- | --- |
| Codex's rocket, 16 between 1.456 and 1.532 GHz | 0.01 | up to 39.1% | 45.1 dB | 0.0% | 2.5 dB |
| Missile with canards, 7 between 1.478 and 1.534 GHz | 0.01 | up to 77.8% | 47.0 dB | up to 0.1% | 3.9 dB |
| Codex's rocket, the 2 worst at 3 GHz | 0.3 | 1.0% | 23.0 dB | 0.2% | 5.0 dB |
| Missile with canards, the worst at 3 GHz | 0.3 | 3.5% | 27.1 dB | 0.1% | 4.9 dB |

On the missiles every weight from 0.001 to 0.3 does this.

- **Single precision:** the trial's solver works in it. In the form above the remedy holds there with every weight from 0.001 to 0.3: no look more than 2.6 dB off. The short form with `(I / w^2 + Y Y^H)^-1` squares the resonance and does not: 2% with a weight of 0.01, 53% with 0.1 ([`single.py`](single.py), the worst resonance of Codex's rocket).
- **Thin bodies** need the small weight, as every point is close to the skin there, where the field of a mesh is never quite zero. Plates of 30 x 20 in at 1.5 GHz, sides of 0.2 wavelengths ([`flat.py`](flat.py)):

| Thickness | As it is | Weight 0.003 | 0.01 | 0.1 |
| --- | --- | --- | --- | --- |
| 2 in (0.25 wavelengths) | 12.1%, most 24.8 dB | 0.0%, 0.1 dB | 0.0%, 0.2 dB | 0.0%, 2.0 dB |
| 0.5 in (0.06 wavelengths) | 9.5%, most 20.0 dB | 0.0%, 2.9 dB | up to 0.3%, 4.3 dB | up to 2.2%, 14.4 dB |

- **The points** can be found for any closed body as `flat.py` does: random ones inside (by the solid angle of the skin), of these the deepest half. 10 to 100 points do equally well. A single one failed in one of three draws ([`count.py`](count.py)).
- **It harms nothing elsewhere.** At 1.5 GHz, beside the resonances, it moves no look by more than 0.3 dB. Against my finer mesh 97.2 and 99.3% of all looks are within 3 dB with it, 97.3 and 99.3% without ([`cured.py`](cured.py), Codex's rocket and the canards).
- **A check that it worked** is the field at 20 other points. Take the middle one of them, as a single point near the skin can read high. With the remedy it is at most 0.3 times the incoming field on all 23 false resonances of the two missiles, and 1.3 times in the thin plates. Without it, 9 times or more wherever 1% of the looks or more are off. So a limit of about 3 tells them apart. It doesn't notice a weight that is too large: the 0.5 in plate reads at most 0.5 with a weight of 0.1, where up to 2.2% of the looks are off.
- **It says nothing on a mesh that is too coarse.** For that the trial's own way remains: two meshes, and looks that agree within 2 dB. Codex's [C3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245597802) shows weak looks where two meshes agree and are both wrong.
- The combined equation isn't needed for this. It takes a second matrix with the magnetic field, which is less exact at the sharp edges of fins (Codex's [B1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245474843): a share of 5% does no harm there, one of 50% does).

## One closed skin

The PO Solver tab takes bodies drawn as several solids that touch or go into each other. Full wave does not: no current can flow from the body onto a fin that merely goes through its skin. The missile with four canards at 1.5 GHz, body and eight fins each a closed solid of its own, against the same missile as one skin ([`apart.py`](apart.py)):

| | Within 1 dB | Within 3 dB | Within 3 dB near the nose | Most |
| --- | --- | --- | --- | --- |
| Separate solids | 29.6% | 64.8% | 72.6% | 25.2 dB |

GRIM knows it before the run: `MeshShape.part_count` is 1 and `open_part_count` is 0 for one closed skin. The example rocket is one. Other meshes must be refused in plain words or joined first.

## For the version in GRIM

1. One closed skin, else a refusal in plain words. Counting the triangles at each side is not enough: solids that go through each other pass it (Codex's [C2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245651854)). `part_count` finds these.
2. The remedy at every frequency, with a small weight, and the check at 20 other points, told only if it fails.
3. Time and memory before the run, a refusal if it doesn't fit, and a Cancel that also works during the factorization.
4. Tests with exact answers: a sphere, a round body with a sharp rim against GHOST, and a body on a false resonance, such as the thin plate, against the same body beside it.
5. PO stays the way above about 5 GHz and for long sweeps.

Coatings, open sheets, ducts and gaps were not tried here. False resonances stay with coatings that absorb little. The remedy also works there if the magnetic currents are counted in P: Codex tried it on coated spheres ([B2, follow-up](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8246066081)).

## Codex's review of the plan

A new Codex session wrote its own solver and its own meshes, and used GHOST and exact series beside them ([its scripts](https://github.com/14cole/20261028_GRIM/tree/82ec7497fb2f46c2a14007422123ed19e65bc512/review-full-wave)). **It keeps the plan, and the trial's numbers hold a second time.** Two of its points wait for the tab itself.

| | Finding | What it means for the version in GRIM |
| --- | --- | --- |
| [A2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245737229) | Three of the trial's bodies with sides of 0.30 wavelengths: 95.8 to 98.0% of all looks within 3 dB of sides of 0.20, 98.1 to 99.6% of the settled ones. Every miss is more than 20 dB below the peak | As above |
| [A1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245512243) | At 5 GHz one frequency needs about 28 to 30 GiB and 8 to 27 minutes with a straight wing or with mid wings (estimated). 24 GiB are full at 4.8 GHz, 52 GiB at 5.9 GHz | Tell memory and time before the run |
| [B1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245474843) | If the magnetic equation helps out, 1 to 5% of it are enough; half of it makes thin sharp edges worse | A small share only, or the zero field inside |
| [B2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245511262), [follow-up](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8246066081) | The equations for coatings are right. A skin with almost no loss has false resonances too: 226 of 362 looks off on a sphere, none with zero field at 40 points inside. A single point in the middle cured nothing | **The remedy holds for coated bodies too.** It needs several points, spread out |
| [Disk and sphere](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8246565018), [four fins](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8247010118) | Not cured by it: a real, narrow resonance outside such a skin that the mesh shifts, and a sharp disk with that skin (212 of 358 settled looks off). Another method of Codex's, sources inside the body, solves both. On a rocket with four thin fins it fails, too: its two finest solutions are more than 3 dB apart at 98 of 362 looks, those with triangles at 206 | **No condition for step 2.** Real coatings are much easier, see [below](#which-coatings-are-hard). The limit belongs in the guide |
| [B3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245596947), [B4](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245617445) | A thin disk coated on one side only: 5 of 362 looks off with sides of 0.22 wavelengths, none with 0.165. Where a coating ends, the electric current goes on across the border and the magnetic one stops | To be checked in step 2 |
| [B5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245598678) | One impedance for all angles is up to 10.7 dB off for a dielectric layer 0.05 wavelengths thick on a small metal sphere, and right at 0.01 | A limit of the impedance, not of full wave. It belongs in the guide |
| [B6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245618158) | Single precision fails at one look 101 dB below the peak | Far below anything of interest |
| [C1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245595970), [fins' feet](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245696809) | Longest sides that keep 95 and 99% of the looks: 0.22 and 0.17 wavelengths on flat disks, 0.29 and 0.25 on a closed duct. Finer triangles at the fins' feet helped on one body and not on the other | 0.3 is for long smooth bodies. Flat ends, thin fins and inlets need less |
| [C2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245651854) | Counting the triangles at each side lets solids that overlap, or lie inside each other, pass | Take one closed skin only, and refuse faces that cross |
| [A3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245650808), [C3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245597802) | Two meshes can agree within 0.3 dB and both be 4 dB off (31 to 35 dB below the peak) | Two runs that agree prove nothing. Round bodies can be checked against GHOST |
| [D2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245697596) | With two exact mirror planes a quarter of the matrix is enough, and 20 frequencies take half the time | An idea for later |

### Which coatings are hard

Codex's hard skin has 0.01 ohm and −188 ohm of reactance in the sign of GRIM's files (Codex writes it with the opposite sign). That is a layer with almost no loss, between a quarter and half a wave thick in its material. I ran Codex's triangle solver on the same sharp disk at 1.5 GHz (radius 0.58 wavelengths, 0.18 thick) with other skins, against GHOST. Looks of 362 more than 3 dB off with sides of at most 0.165 wavelengths, and those of them within 20 dB of the peak:

| Skin | Off | Within 20 dB of the peak |
| --- | --- | --- |
| Bare metal | 0 | 0 |
| `magnetic_100mil.csv`, 15 ohm + 89 ohm of reactance | 0 | 0 |
| `dielectric_100mil.csv`, 0.09 ohm + 31 ohm | 6 | 0 |
| 0.1 ohm with +50, +100, +188 | 0, 0, 0 | 0, 0, 0 |
| 0.1 ohm with +250, +300, +400 | 41, 77, 158 | 41, 57, 124 |
| +400 with 5, 20, 50, 100 ohm | 95, 79, 45, 7 | 69, 45, 1, 0 |
| −100 with 1, 5, 10 ohm | 18, 0, 0 | 4, 0, 0 |
| −188 with 0.01, 1, 5, 10, 20, 30 ohm | 206, 178, 50, 20, 4, 0 | 135, 125, 36, 8, 0, 0 |
| −400 with 1, 5, 20, 50, 100 ohm | 8, 8, 2, 12, 21 | 0, 0, 0, 0, 0 |

**Hard are reactances beyond about +200 ohm with less than about 100 ohm of resistance, and beyond about −100 ohm with less than about 20 ohm.** A wave then runs along the skin, is hardly damped, and comes back from the rims. Of the example's two files (1 to 18 GHz) only the dielectric one touches that range, at 7.5 and 8 GHz, where a whole missile of 84 to 96 in no longer fits a desktop.

The two files at 1.5, 2, 3 and 5 GHz on that disk and on one only 0.02 wavelengths thick, as a fin is:

| Longest side in wavelengths | Looks off of 362, disk 0.18 thick | Disk 0.02 thick |
| --- | --- | --- |
| 0.221 | dielectric 12, 6, 0, 0; magnetic 0, 0, 35, 0; metal 10 | 29, 11, 7, 0; 0, 0, 0, 0; metal 12 |
| 0.165 | 6, 2, 0, 0; 0, 0, 15, 0; metal 0 | 17, 5, 0, 0; 0, 0, 0, 0; metal 0 |
| 0.119 | 2, 0, 0, 0; 0, 0, 0, 0; metal 0 | 7, 0, 0, 0; 0, 0, 0, 0; metal 0 |

Every one of these looks is more than 20 dB below the peak.

## Start

`places.py` tells what the scripts need. All from this folder, meshes and results in the current one:

```
export PRODUCT=CHECKOUT CSG=FOLDER GMSH=FOLDER RWG=FOLDER
python gm.py codex|canards|cruise|cruciform GHZ SIZE gm_NAME.npy          SIZE: side in wavelengths
python mom_run.py gm_NAME.npy GHZ OUT.npz [THREADS]
python pair.py A.npz,B.npz ...                                            how well two results agree
python shares.py FINE.npz COARSE.npz NAME=FILE.npz ...
python poles.py gm_NAME.npy GHZ [K=16] [SPAN=5]                           writes poles_NAME_GHZ.npz
python often.py poles_NAME_*.npz
python cure.py gm_NAME.npy GHZ [PLACES=20] [MOST=3]                       needs poles.py's file
python count.py gm_NAME.npy GHZ [WHICH=0] [WEIGHT=.01]                   how many points
python single.py gm_NAME.npy GHZ [WHICH=0]                                in single precision
python flat.py [GHZ=1.5] [SIZE=.17] [THICK=2] [WEIGHTS=.1,.3,1]           a flat body
python cured.py gm_NAME.npy GHZ OUT.npz [PLACES=20]                       a whole run with the remedy
python apart.py canards 1.5 .2
```

`coatings.py CHECKOUT CODEX_FOLDER disk:.58:.18|disk:.58:.02|ball:.44 SKIN[,SKIN...] [GHZ=1.5] [H=.19,.12,.085]` takes `check.py`, `disk.py` and `kernel.cpp` (compiled to `kernel.so`) from the folder `review-full-wave` of Codex's branch. SKIN is metal, dielectric, magnetic or a number such as `0.01-188.365j`.
