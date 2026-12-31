# Directional and graded surface laws

Linux x64, AMD EPYC 9V74 80-Core Processor, one thread per fresh process on a four-core host. The tests overlapped other numerical sweeps. Wall seconds and peak process RSS apply to these runs only. Compare accuracy directly. The loads on the processor differ, so avoid inferring a speed ratio.

Every model uses 1.2 GHz, zero azimuth and 73 polar angles from 0° to 180° in 2.5° steps. The three-dimensional solver uses planar triangles on a polygonal input. The separate meridian solver uses exact revolutions for the same nominal dimensions. The comparison includes the effect of approximating the circles with polygons.

All impedances are in ohms. The disk is a free sheet in the xy plane with radius R = 93 mm. At the position p = (x,y,0) its law is (45+12j) I + (155+35j) p pᵀ/R². The drum is an opaque cylinder of radius 45 mm with half height h = 55 mm. At axial coordinate z its x and y principal values are 75+25j + (30+8j) z/h. Its axial value is 145+55j − (25+10j) z/h. The input interpolation knots extend beyond both caps to cover the fitted points. The bonded case joins the drum to the part of the disk outside it.

## Independent meridian controls

Use the [Fourier Galerkin method](RINGS.md). In its own local meridian and azimuth axes the law is diagonal. Integrate the two principal values separately. The magnetic entry in one direction uses the auxiliary admittance for the perpendicular direction. The two cross blocks are transposes. This assembly has no Cartesian tensor projection or triangular basis. These are numerical convergence checks with shared boundary conditions. The maximum change compares each coarser response to the next finer one. The last harmonic ratio checks truncation. Neither is a rigorous bound.

| Model | Level | Elements | Rank per mode | s | MiB | Last / peak | Coarser change dB | Weak change dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| disk | medium | 17 | 33 | 1.72 | 99.5 | 2.93e-14 | – | – |
| disk | fine | 24 | 47 | 4.94 | 130.4 | 2.36e-18 | 0.15185 | 0.008296 |
| disk | tight | 33 | 65 | 6.08 | 142.2 | 1.67e-20 | 0.033132 | 0.003195 |
| drum | medium | 50 | 198 | 3.85 | 124.4 | 1.74e-19 | – | – |
| drum | fine | 76 | 302 | 30.83 | 150.1 | 8.68e-25 | 0.11886 | 0 |
| drum | tight | 100 | 398 | 46.40 | 180.4 | 1.53e-27 | 0.028835 | 0 |
| bonded | medium | 63 | 224 | 16.32 | 128.4 | 7.71e-14 | – | – |
| bonded | fine | 95 | 340 | 28.16 | 163.5 | 6.19e-18 | 0.27394 | 0 |
| bonded | tight | 125 | 448 | 92.97 | 203.5 | 4.39e-20 | 0.045223 | 0 |

## Three-dimensional solutions against tight

VV and HH use the joint reference peak and a floor 40 dB down. Weak counts are below the floor. A dash means no samples. Complex is the largest copolar field difference over the peak reference magnitude. Symmetry of the reference forces both cross channels to vanish. Report maximum cross leakage in meters. See [every error over 1 dB](directional_misses.csv) for signed values, including weak looks. The minimum sets the reference area target before remeshing. Symmetry can change the mesh. The standard minimum is 2600. Auto selects cyclic sectors when the signed rotation preserves the full load. Mirror uses the reflection route. Off uses the entire unstructured matrix. Smooth interprets the polygon vertices as points on circles, keeping the meridian. Sides is always the input count. Sectors is the rotational order for auto and smooth.

| Model | Sides | Quality | Min | Reduction | Sectors | Currents | Wall s | MiB | Through floor | Within 1 dB | >3 | Worst dB | Weak | Weak worst dB | Complex | Cross m |
|:---|---:|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| disk | 32 | standard | 500 | off | 1 | 532 | 6.30 | 81.2 | 137 | 95.62% | 0 | 2.2859 | 9 | 0.055203 | 0.01331 | 3.25e-05 |
| disk | 32 | standard | 1200 | off | 1 | 1277 | 9.89 | 133.5 | 137 | 97.08% | 0 | 1.7585 | 9 | 0.025416 | 0.01036 | 5.387e-05 |
| disk | 32 | standard | 2600 | off | 1 | 2642 | 21.23 | 298.0 | 137 | 98.54% | 0 | 1.3001 | 9 | 0.046007 | 0.00789 | 1.403e-05 |
| disk | 32 | standard | 2600 | auto | 32 | 10240 | 14.63 | 229.8 | 137 | 98.54% | 0 | 1.098 | 9 | 0.015302 | 0.006716 | 2.177e-06 |
| disk | 32 | standard | 2600 | mirror | 8 | 3176 | 15.42 | 108.0 | 137 | 98.54% | 0 | 1.2608 | 9 | 0.03117 | 0.007624 | 4.4e-19 |
| disk | 64 | standard | 2600 | auto | 64 | 12288 | 10.76 | 197.7 | 137 | 100.00% | 0 | 0.62883 | 9 | 0.040733 | 0.004096 | 2.015e-06 |
| disk | 32 | standard | 2600 | smooth | 160 | 10240 | 10.32 | 156.5 | 137 | 100.00% | 0 | 0.52205 | 9 | 0.049011 | 0.003774 | 2.543e-06 |
| drum | 32 | standard | 500 | off | 1 | 1446 | 12.48 | 141.7 | 146 | 99.32% | 0 | 1.3574 | 0 | – | 0.0261 | 1.829e-05 |
| drum | 32 | standard | 1200 | off | 1 | 2982 | 17.27 | 367.5 | 146 | 100.00% | 0 | 0.89327 | 0 | – | 0.01921 | 4.21e-06 |
| drum | 32 | standard | 2600 | off | 1 | 5994 | 83.98 | 1203.3 | 146 | 100.00% | 0 | 0.67753 | 0 | – | 0.01477 | 4.229e-06 |
| drum | 32 | standard | 2600 | auto | 32 | 14976 | 15.44 | 330.9 | 146 | 100.00% | 0 | 0.60858 | 0 | – | 0.01331 | 1.712e-06 |
| drum | 32 | standard | 2600 | mirror | 8 | 7680 | 50.00 | 314.5 | 146 | 100.00% | 0 | 0.64791 | 0 | – | 0.01474 | 3.583e-19 |
| drum | 64 | standard | 2600 | auto | 64 | 14976 | 7.08 | 256.3 | 146 | 100.00% | 0 | 0.25385 | 0 | – | 0.005935 | 1.732e-06 |
| drum | 32 | standard | 2600 | smooth | 96 | 22464 | 57.99 | 317.6 | 146 | 100.00% | 0 | 0.18042 | 0 | – | 0.004236 | 1.141e-06 |
| bonded | 32 | standard | 500 | off | 1 | 1254 | 6.38 | 129.3 | 146 | 89.04% | 3 | 12.266 | 0 | – | 0.05347 | 0.0001347 |
| bonded | 32 | standard | 1200 | off | 1 | 2543 | 33.22 | 287.9 | 146 | 97.26% | 1 | 6.0542 | 0 | – | 0.0358 | 5.427e-05 |
| bonded | 32 | standard | 2600 | off | 1 | 5734 | 172.75 | 1124.1 | 146 | 97.95% | 1 | 4.1519 | 0 | – | 0.02754 | 1.626e-05 |
| bonded | 32 | standard | 2600 | auto | 32 | 21312 | 66.34 | 581.1 | 146 | 98.63% | 1 | 3.3631 | 0 | – | 0.02329 | 5.782e-06 |
| bonded | 32 | standard | 2600 | mirror | 8 | 6448 | 45.60 | 242.9 | 146 | 97.95% | 1 | 4.1039 | 0 | – | 0.02781 | 7.532e-19 |
| bonded | 64 | standard | 2600 | auto | 64 | 28416 | 30.59 | 500.3 | 146 | 99.32% | 0 | 1.898 | 0 | – | 0.01383 | 4.548e-06 |
| bonded | 64 | fine | 4800 | auto | 64 | 40320 | 198.88 | 813.5 | 146 | 99.32% | 0 | 1.2763 | 0 | – | 0.01001 | 2.459e-06 |
| bonded | 128 | fine | 4800 | auto | 128 | 40320 | 78.22 | 524.8 | 146 | 100.00% | 0 | 0.97228 | 0 | – | 0.008689 | 2.55e-06 |
| bonded | 32 | standard | 2600 | smooth | 128 | 28416 | 63.80 | 339.3 | 146 | 99.32% | 0 | 1.578 | 0 | – | 0.01259 | 4.635e-06 |

The largest error through the floor was -12.266 dB at 27.5° in VV on the bonded model with 1254 currents. The maximum complex change there was 5.347% of peak. The junction warning is global. It does not locate the error by angle.

## Effect of specifying a circular cross section

Repeat the automatic solve on the same input with smooth_rings enabled. Sag is the maximum radial deficit in mm from the circle through the vertices. Phase is twice the sizing wavenumber times sag. It is a geometry diagnostic. The field also depends on the currents, especially near a null. Use this setting only when the intended surface is round.

| Model | Input sides | New sides | Old sag mm | New sag mm | Old phase rad | New phase rad | Old worst dB | New worst dB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| bonded | 32 | 128 | 0.44782 | 0.02801 | 0.023216 | 0.0014521 | 3.3631 | 1.578 |
| disk | 32 | 160 | 0.44782 | 0.017927 | 0.023216 | 0.00092936 | 1.098 | 0.52205 |
| drum | 32 | 96 | 0.21669 | 0.024094 | 0.01106 | 0.0012298 | 0.60858 | 0.18042 |

## Reproduce from tools/FULL_WAVE

Run each stage in sequence. All controls are generated locally.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for name in disk drum bonded; do
  for level in medium fine tight; do
    nice -n 15 python -m checks.directional "$name" --level "$level" || exit
  done
done >results/directional_ring.jsonl
for name in disk drum bonded; do
  for minimum in 500 1200 2600; do
    nice -n 15 python -m checks.directional "$name" --minimum "$minimum" || exit
  done >"results/directional_${name}.jsonl"
done
for reduction in auto mirror; do
  for name in disk drum bonded; do
    nice -n 15 python -m checks.directional "$name" --minimum 2600 --reduction "$reduction" || exit
  done
done >results/directional_sym.jsonl
for name in disk bonded drum; do
  nice -n 15 python -m checks.directional "$name" --sides 64 --minimum 2600 --reduction auto || exit
done >results/directional_64.jsonl
nice -n 15 python -m checks.directional bonded --sides 64 --minimum 4800 --quality fine --reduction auto >results/directional_fine.jsonl
nice -n 15 python -m checks.directional bonded --sides 128 --minimum 4800 --quality fine --reduction auto >>results/directional_fine.jsonl
nice -n 15 python -m checks.directional bonded --sides 32 --minimum 2600 --quality standard --reduction smooth >results/directional_smooth.jsonl
nice -n 15 python -m checks.directional disk --sides 32 --minimum 2600 --quality standard --reduction smooth >>results/directional_smooth.jsonl
nice -n 15 python -m checks.directional drum --sides 32 --minimum 2600 --quality standard --reduction smooth >>results/directional_smooth.jsonl
python -m checks.directional_report fine smooth
python -m unittest checks.test_trace_law checks.test_ring_trace
```
