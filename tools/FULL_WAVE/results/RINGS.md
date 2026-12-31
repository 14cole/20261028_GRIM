# Independent Fourier check of round surfaces

Linux x64, AMD EPYC 9V74 80-Core Processor, one BLAS thread per fresh process on a shared four-core quota. Wall times overlap a larger sweep. Memory is peak RSS. This is a separate slow meridian Galerkin implementation in checks/ring_trace.py. It uses the same electromagnetic boundary conditions as the triangle solver. It has its own basis, quadrature, system assembly and field recovery. It is limited to straight meridian segments and modest electrical sizes. Use the last harmonic and changes of discretization as checks, with no rigorous error certificate.

## Spheres against analytic series

Approximate a radius 0.1 m semicircle with the indicated number of equal chords. Revolve those chords exactly. Use 1.2 GHz and 37 aspects from 0° to 180°. Loaded means 70 + 35j ohms and inductive means 1 + 310j ohms for this sphere study. Compare with the PEC or Leontovich series on the smooth sphere. Both polarizations have the same exact magnitude at all aspects. The complex column is the largest field difference divided by the peak exact magnitude.

| Surface | Chords | Elements | Currents per mode | Wall s | MiB | Worst dB | Complex | Final mode / peak |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| pec | 16 | 32 | 63 | 1.673 | 115.4 | 0.039349 | 0.007473 | 1.26e-12 |
| loaded | 16 | 32 | 126 | 1.590 | 117.5 | 0.10142 | 0.01478 | 2.11e-12 |
| inductive | 16 | 32 | 126 | 8.220 | 117.5 | 0.22921 | 0.1298 | 4.94e-12 |
| pec | 32 | 64 | 127 | 8.210 | 127.2 | 0.0094608 | 0.001895 | 1.33e-12 |
| loaded | 32 | 64 | 254 | 4.114 | 128.2 | 0.025109 | 0.003687 | 2.25e-12 |
| inductive | 32 | 64 | 254 | 10.206 | 129.2 | 0.068913 | 0.03182 | 5.17e-12 |
| pec | 64 | 128 | 255 | 19.242 | 167.7 | 0.0022916 | 0.0004761 | 1.35e-12 |
| loaded | 64 | 128 | 510 | 33.525 | 167.9 | 0.0063163 | 0.0009177 | 2.29e-12 |
| inductive | 64 | 128 | 510 | 28.602 | 167.8 | 0.017872 | 0.007845 | 5.23e-12 |

## Cylinders and branching rings

At 1.4 GHz compare the plain cylinder with [the GHOST controls](MERIDIANS.md) for 70 + 35j (opaque) and 5 + 245j (inductive) ohms. The four 1.2 GHz junctions use a different cylinder with radius 45 mm, length 110 mm and an annulus extending to radius 93 mm in the equatorial plane. Short means PEC on both surfaces. Sheet adds 85 + 15j ohms to the annulus only. Loaded uses an opaque 70 + 35j ohm cylinder with a perfect annulus. Both applies the two finite laws. Bridge permits magnetic current to cross the contact with the perfect annulus. The default terminates that current there. Compare 73 aspects in both channels. The junction reference is the tight calculation. For that row only, report its change from fine. The floor separates looks at 40 dB down from the joint reference peak. A zero weak error can mean that there are no weak samples.

| Level | Panels / λ | End splits | Modes | Regular order | Self / adjacent order | Angular order |
|:---|---:|---:|---:|---:|---:|---:|
| coarse | 14 | 2 | 10 | 5 | 9 | 22 |
| medium | 22 | 4 | 12 | 6 | 11 | 27 |
| fine | 32 | 6 | 14 | 7 | 13 | 34 |
| tight | 44 | 8 | 15 | 8 | 15 | 40 |

| Surface | Level | Elements | Currents per mode | Wall s | MiB | Worst dB | Weak | Weak worst dB | Complex | Final mode / peak |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| both | coarse | 37 | 132 | 1.188 | 98.4 | 0.2697 | 0 | 0 | 0.01501 | 4.42e-10 |
| both | medium | 63 | 224 | 6.935 | 119.1 | 0.06154 | 0 | 0 | 0.001922 | 7.71e-14 |
| both | fine | 95 | 340 | 17.253 | 153.9 | 0.01381 | 0 | 0 | 0.0003821 | 6.17e-18 |
| both | tight | 125 | 448 | 85.801 | 193.9 | 0.01381 | 0 | 0 | 0.0003822 | 4.37e-20 |
| inductive | coarse | 32 | 126 | 2.292 | 96.7 | 0.6655 | 0 | 0 | 0.02451 | 7.04e-12 |
| inductive | medium | 55 | 218 | 4.665 | 117.3 | 0.2445 | 0 | 0 | 0.008492 | 2.92e-16 |
| inductive | fine | 81 | 322 | 13.169 | 144.4 | 0.1156 | 0 | 0 | 0.003807 | 5.89e-21 |
| inductive | tight | 109 | 434 | 48.023 | 178.8 | 0.05833 | 0 | 0 | 0.001791 | 2.09e-23 |
| loaded | coarse | 37 | 131 | 2.179 | 99.1 | 1.051 | 0 | 0 | 0.02311 | 2.33e-10 |
| loaded | medium | 63 | 223 | 4.107 | 120.4 | 0.1627 | 0 | 0 | 0.003185 | 4.05e-14 |
| loaded | fine | 95 | 339 | 20.184 | 154.1 | 0.0263 | 0 | 0 | 0.000505 | 3.26e-18 |
| loaded | tight | 125 | 447 | 123.155 | 193.9 | 0.0263 | 0 | 0 | 0.0005052 | 2.31e-20 |
| loaded bridge | coarse | 37 | 132 | 0.931 | 98.9 | 1.051 | 0 | 0 | 0.02311 | 2.33e-10 |
| loaded bridge | medium | 63 | 224 | 6.324 | 120.3 | 0.1627 | 0 | 0 | 0.003185 | 4.05e-14 |
| loaded bridge | fine | 95 | 340 | 28.339 | 152.5 | 0.0263 | 0 | 0 | 0.000505 | 3.26e-18 |
| opaque | coarse | 32 | 126 | 1.162 | 97.0 | 0.15 | 0 | 0 | 0.005544 | 9.46e-12 |
| opaque | medium | 55 | 218 | 4.189 | 117.2 | 0.02945 | 0 | 0 | 0.0009811 | 4.11e-16 |
| opaque | fine | 81 | 322 | 14.275 | 144.3 | 0.00754 | 0 | 0 | 0.000478 | 8.53e-21 |
| opaque | tight | 109 | 434 | 41.634 | 178.6 | 0.006569 | 0 | 0 | 0.0005271 | 3.06e-23 |
| sheet | coarse | 37 | 73 | 1.270 | 99.3 | 0.5357 | 0 | 0 | 0.0186 | 3.24e-10 |
| sheet | medium | 63 | 125 | 5.294 | 119.5 | 0.1147 | 0 | 0 | 0.002913 | 5.63e-14 |
| sheet | fine | 95 | 189 | 15.518 | 154.0 | 0.02661 | 0 | 0 | 0.0005049 | 4.51e-18 |
| sheet | tight | 125 | 249 | 91.539 | 193.8 | 0.02661 | 0 | 0 | 0.0005051 | 3.19e-20 |
| short | coarse | 37 | 73 | 0.989 | 99.2 | 0.961 | 0 | 0 | 0.03134 | 2e-10 |
| short | medium | 63 | 125 | 5.323 | 118.8 | 0.1439 | 0 | 0 | 0.004803 | 3.48e-14 |
| short | fine | 95 | 189 | 16.231 | 153.9 | 0.02353 | 0 | 0 | 0.0007878 | 2.8e-18 |
| short | tight | 125 | 249 | 71.891 | 194.0 | 0.02353 | 0 | 0 | 0.0007882 | 1.99e-20 |

## Reproduce from tools/FULL_WAVE

First build the three finite flange references as shown in [FLANGE.md](FLANGE.md). The loaded comparison rows also check them. The direct GHOST references need the GRIM checkout. The other numerical methods run from this folder alone.

```bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for test in opaque inductive; do
  python -m checks.ghost_compare "$test" --prepare
done
for count in 16 32 64; do
  for test in pec loaded inductive; do
    nice -n 15 python -m checks.ring_spheres "$count" "$test" || exit
  done
done >results/ring_spheres.jsonl
for level in coarse medium fine; do
  for test in opaque loaded both short sheet inductive; do
    nice -n 15 python -m checks.ring_runs "$test" "$level" || exit
  done
  nice -n 15 python -m checks.ring_runs loaded "$level" --bridge || exit
done >results/ring_joins.jsonl
for test in loaded both short sheet opaque inductive; do
  nice -n 15 python -m checks.ring_runs "$test" tight || exit
done >results/ring_tight.jsonl
python -m checks.ring_report --score
python -m unittest checks.test_ring_trace
```
