# Item 1, round bodies

## What the certificate covers

A converged mesh on a faceted drawing can miss the smooth target by **16.51 dB** near a scattering minimum. Here GHOST gets the supplied drawing right. This example does not establish a problem with the dielectric equations or the tip correction.

The target is a 50 mm radius sphere with relative permittivity 9.6145 and relative permeability 1, at 1.88744871809 GHz (ka = 1.9779). I chose this frequency near a zero of the independent Mie field before running this case. The measurement is axial, VV and HH. The smooth sphere has the same backscatter from every direction, so its level is 0.0 dB below the angular peak even at this weak frequency. The last column is 100 times the complex field difference divided by the smooth sphere's peak field magnitude.

| Meridian chords | Certified elements | GHOST dBsm | Smooth Mie dBsm | Difference dB | Error as % of peak |
|---:|---:|---:|---:|---:|---:|
| 12 | 108 | -34.03454 | -50.54466 | +16.51011 | 570.317 |
| 24 | 120 | -42.94406 | -50.54466 | +7.60059 | 140.009 |
| 48 | 144 | -47.95694 | -50.54466 | +2.58771 | 34.721 |

Repeating the 12-chord case in inches with N = 7 on every primitive gave 132 published elements and -34.03430 dBsm. The change was only 0.000244 dB.

Confidence in the cause is high. In `tools/GHOST/ghost_backend/bor/dispatch.py`, lines 534–554 interpolate on straight primitives. Lines 3042–3057 refine the element counts on those same primitives. The certificate sees no missing curvature. A full-wave fit directly on the 12-chord drawing gives **-34.04279 dBsm**, within 0.00824 dB and 0.1451% of the fitted field magnitude. The same method applied to the smooth sphere gives -50.54473 dBsm. The equal-volume smooth approximation to the 12-chord drawing gives -34.19778 dBsm. These last two controls use no GHOST output.

For this case, redrawing with 48 chords brought the error within 3 dB at the cost of 36 more published elements. It would be unsafe to generalize that chord count to other materials or frequencies. Where a circular section is intended, a first step is to compare a second drawing with twice as many chords near weak frequencies. This experiment does not require any format or default change.

### Follow-up experiment on the known sphere

The area under pi times the squared meridian radius gives the volume. For each straight primitive this is the volume of a conical frustum. Scaling every vertex by the cube root of the intended volume divided by the drawn volume preserved the exact sphere volume. Only the drawing changed. The benchmark uses the same frequency, smooth reference and solver options as above.

| Meridian chords | Vertex radius increase | Certified elements | GHOST dBsm | Difference dB | Error as % of peak |
|---:|---:|---:|---:|---:|---:|
| 12 | 0.5744% | 108 | -49.54119 | +1.00347 | 12.412 |
| 24 | 0.1430% | 120 | -50.42730 | +0.11736 | 1.368 |

An optional sphere drawing helper could try this as a first approximation for a known smooth sphere. It costs one pass over the vertices. The vertices move outside the intended surface, which can change clearances. Do not apply this to intentionally faceted bodies or to gaps. This is evidence from one cancellation, with no general accuracy guarantee.

## Straight-edged controls

The cylinder, cone and disk have flat ends where applicable. All inputs are explicit piecewise-linear meridians in `reference.py`, with radius 50 mm. `cases.py` sets the frequency and material of each body. Results are 0-degree incidence from +z, both VV and HH. Here a single sampled direction is the sampled peak, and only the axial answer has been checked.

| Shape | Relative permittivity | Relative permeability | ka | GHOST minus fitted reference, dB | Last reference change, dB |
|---|---:|---:|---:|---:|---:|
| Cylinder | 3 - 0.05i | 1 | 1.2 | -0.00127 | -0.00056 |
| Cone | 3 - 0.05i | 1 | 1.2 | +0.01544 | +0.02105 |
| Double cone | 3 - 0.05i | 1 | 1.2 | +0.00118 | +0.00876 |
| Disk | 3 - 0.05i | 1 | 1.2 | +0.00083 | +0.00594 |
| Cone | 10 | 1 | 1.0 | -0.03537 | -0.03367 |
| Double cone | 4 - 0.2i | 2 - 0.1i | 1.4 | +0.00796 | +0.02398 |
| Cone | 1.02 | 1 | 1.2 | -0.03944 | -0.03587 |
| Cylinder | 1.02 | 1 | 1.2 | -0.00746 | -0.01151 |

All eight cases meet the original reference acceptance gates. The largest discrepancy is the weak cone at -65.36018 versus -65.32074 dBsm, 0.71956% of sampled peak field. The last reference changes are comparable with some of the discrepancies. These checks support the 3 dB target. They cannot establish an error bound of 0.04 dB or isolate how much of the improvement came from tip and edge treatments.

## Other spheres

These cases sample 0, 45 and 90 degrees in both channels. Each comparison uses the exact smooth-sphere Mie field at the requested radius. Thus both the polygon and the field discretization contribute to the discrepancy. Each reference level is 0 dB below the angular peak. For the metal core the coating occupies the outer 22 percent of the radius. See `cases.py` for the radius, relative material parameters, size parameters and chord counts.

| Case | Chords | Largest absolute difference, dB | Largest complex error, % of peak |
|---|---:|---:|---:|
| Permittivity 1.02 | 32 | 0.00749 | 0.086 |
| Lossy dielectric | 32 | 0.00216 | 0.197 |
| Magnetic | 40 | 0.00933 | 0.189 |
| Magnetic coating on metal | 40 | 0.03759 | 0.892 |
| Permittivity 10, ka = 0.04 | 24 | 0.03746 | 0.430 |
| Permittivity 10, ka = 1.9 | 12 | 2.01183 | 29.506 |
| Permittivity 10, ka = 1.9 | 48 | 0.14113 | 1.832 |
| Permittivity 3, permeability 2.98 | 44 | 0.02709 | 0.730 |

The summary file `errors.csv` lists the largest level discrepancy for each case, including the angle, polarization and signed difference. A flag on a sphere is a comparison against an intended smooth shape. The separate fitted reference in `shape.jsonl` checks the actual 12-chord cancellation geometry. The scope excludes off-axis checks of cones and cylinders, sharp coated edges, arbitrary material junctions and broad frequency sweeps.

## Independent calculations

All amplitudes use the exp(+i omega t) convention and the radiated field exp(-ikr) F/r. In the reference files the radius is the unit of length. Multiply complex amplitudes by 0.05 m, then use 4 pi |F|^2 for radar cross section. No independent reference imports GHOST.

* `reference.py` matches Riccati spherical waves, using a regular radial solution for a solid sphere. In a coating, the independent Neumann wave is added with a coefficient that sets the electric-mode radial derivative or magnetic-mode radial function to zero on the metal. At the outer radius the radial function is continuous and so is its derivative divided by the appropriate material coefficient. The backscatter sum uses outgoing Hankel waves of the second kind. Orders 16 and 24 agree to better than 1e-8 relative amplitude in every sphere case. The dielectric Rayleigh limit has relative errors 3.65e-5, 9.10e-6, 2.27e-6 at ka = 0.02, 0.01, 0.005. An air shell recovers the bare metal core to better than 1e-12 in normalized field.
* The second reference solves the vector Maxwell problem with the method of fundamental solutions (MFS). It fits two sets of displaced electric dipole rings, one inside the surface to radiate the scattered field and one outside to radiate the transmitted field. Axis incidence excites only azimuthal orders +1 and -1. Weighted least squares matches four tangential field components at about twice as many meridian points as ring locations. There are no on-surface singular kernels or current jump terms. For weak media an exact plane wave in the interior medium is included before fitting the correction.
* MFS agrees with Mie to 0.000014 dB or better on the four initial smooth sphere checks at density 32, including a magnetic sphere and epsilon 10. For the 12-chord surface, 48, 72, 96 and 144 rings per side give -34.06561, -34.05309, -34.04630 and -34.04279 dBsm. The final relative boundary residual is 1.0162%. Residual here means a weighted fit on the collocation grid. The observed stability and calibration are evidence of convergence, with no formal error bound.

## Fault detection

In an in-memory copy of the dielectric solver, `fault.py` divides the amplitudes of both polarizations on both meshes by the square root of two. The RCS consistently loses a factor of two. The modified solver still certifies the cylinder. The independent reference catches the error at -3.01157 dB, above the fixed 3 dB absolute limit. The unmodified result differs by -0.00127 dB.

## Reproduction

Prepare the pinned checkout and environment as requested. From the directory containing `grim`, `bench` and `venv`, run the following commands.

```sh
export HOME=$PWD/home PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export PATH=$PWD/venv/bin:$PATH PYTHONPATH=$PWD/grim/tools/GHOST:$PWD/grim
cd bench/round
python quick.py --saved
python quick.py
```

The first command after changing directories scores the stored fields. The second runs one certified solution of the 12-chord case and compares with Mie and the stored faceted reference. To regenerate the longer experiments use the following commands from the same directory.

```sh
python check.py > refs.jsonl
python dip.py > shape.jsonl
python refine.py > refine.jsonl
python run.py can cone double disk cone-hi double-mag cone-weak can-weak foam loss mag coat tiny high dual sparse > results.jsonl
python run.py dip > dip.jsonl
python run.py dip --facets 24 >> dip.jsonl
python run.py dip --facets 48 >> dip.jsonl
python run.py dip --n 7 --units inches >> dip.jsonl
python run.py dip --volume >> dip.jsonl
python run.py dip --volume --facets 24 >> dip.jsonl
python fault.py > fault.json
python report.py > errors.csv
```

Initial cases, references and gates were committed in 717b2f5. The near-minimum control was separately committed in e505db6 before running it. After seeing the 12-chord discrepancy I added the volume-preserving experiment in 761e073. The MFS references for the thin disk and the high-contrast cone initially missed the stability gates. The additional check in f54a9f3 changes the ring densities, displacement and angular quadrature. On the disk it also adjusts the displacement direction so that sources cover the flat ends. All acceptance thresholds are unchanged. These are accuracy checks on a shared machine. No timing comparison is claimed.
