# A translation check from the two exterior currents

The [PEC displacement test](TRANSLATION.md) used one normal stress. For a dielectric or impedance body recover both exterior traces. This tests the same translation without moving any vertex.

## Derivation

Write h = η₀ H. For two incident polarizations a and b at the same monostatic direction r, use the bilinear Maxwell stress

~~~text
S(u,v) = u vᵀ + v uᵀ − (u·v) I
T = ε S(Eₐ,Eᵦ) − μ S(hₐ,hᵦ)
g = k₀ ∫ T_air n dS / (8πj) = r Fᵦₐ.
~~~

In a uniform source-free region div T vanishes by Maxwell’s equations. The exterior normal points toward air. On a remote sphere the outgoing pair cancels in the radial traction. The two incident and scattered cross terms give the monostatic reaction. Equivalently use the first variation under a translation and the exp(2jk₀ r·t) phase law. The minus on the magnetic term follows from the unconjugated time-harmonic products. On an air boundary, the normal components are Eₙ = j div J / k₀ and hₙ = j div M / k₀. For continuous traces,

~~~text
Eₜ = n × M,    hₜ = −n × J
Dₙ = j div J / k₀,    Bₙ = j div M / k₀
n·Tn = μ Jₐ·Jᵦ − ε Mₐ·Mᵦ − div Jₐ div Jᵦ/(k₀² ε) + div Mₐ div Mᵦ/(k₀² μ)
Pₜ Tn = Eₜₐ Dₙᵦ + Eₜᵦ Dₙₐ − hₜₐ Bₙᵦ − hₜᵦ Bₙₐ.
~~~

On a homogeneous penetrable object one can subtract the interior traction. Its exact integral is zero, and its tangential part cancels the exterior one locally. On a PEC the expression reduces to the earlier normal integrand. On a loaded conductor use the exterior traction including its tangential component. Integrate using exact panel moments. Independent tests recompute the tensor from the six-point field values, verify the PEC reduction and check an air-to-air interface.

## Decision rule

Use |r·g−F| for the normal-only control, full exterior air traction, and the jump across each isolated homogeneous interface. The normal-only control omits a physical term. For vector and all jump use ‖g−rF‖ with the full air and jump tractions respectively. D is the original 1 or 3 dB threshold. Flag a discrepancy above (1−10^(−D/20)) times the computed channel amplitude. None of these estimates uses the reference. Main is through −40 dB relative to the joint control peak. Weak continues down to 1e−12 of peak amplitude. Good means error within 1 dB. False means flagged and good. Bad means above 3 dB. Quiet is the largest absolute error without a flag, zero if the set is empty. Exclude numerical zeros from both sets.

Separate the change in shape caused by remeshing from the residual of a stress identity on that new shape. A large physical error can remain even when both fields and their stresses are accurate on the wrong shape. Keep this diagnostic experimental.

| setting | minimum currents | external step | grade |
|---|---:|---:|---:|
| tiny | 280 | 0.22 | 0.8 |
| mid | 1000 | 0.18 | 0.65 |

## Two oblique spheres

Use all four channels of the multipole [gap controls](GAPS.md) with the finer reference order. Same input icospheres, smaller meshes. Each of the two resolutions has PEC, bulk, mixed and surface impedance variants. Groups by boundary type combine both mesh sizes.

Linux x64, AMD EPYC 9V74 80-Core Processor. Workers per process 1, native and BLAS. Four-core quota, shared host. One process per row. Wall and CPU seconds include the solver, reconstruction, independent radiation test and output. Derivative seconds include the tensor contractions and frame transformations. Kept is the size of the extra current array in MiB. RSS is process peak in MiB. Repeat is maximum complex field difference from an independent projection divided by peak.

| setting | GHz | currents | wall s | CPU s | derivative s | kept | RSS | repeat |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pec-12-tiny | 1.05 | 504 | 3.517 | 2.759 | 0.009 | 1.45 | 85.1 | 1.41e-15 |
| mixed-12-tiny | 1.05 | 732 | 6.632 | 4.934 | 0.074 | 2.10 | 94.2 | 2.07e-15 |
| bulk-12-tiny | 1.05 | 1,008 | 21.358 | 5.863 | 0.071 | 2.89 | 95.6 | 5.22e-15 |
| opaque-12-tiny | 1.05 | 1,008 | 2.196 | 2.154 | 0.124 | 2.89 | 92.6 | 3.31e-15 |
| pec-2-tiny | 1.05 | 816 | 5.134 | 3.914 | 0.042 | 2.34 | 91.0 | 1.43e-15 |
| mixed-2-tiny | 1.05 | 1,224 | 12.792 | 7.214 | 0.113 | 3.51 | 98.8 | 2.07e-15 |
| bulk-2-tiny | 1.05 | 1,632 | 7.740 | 6.167 | 0.121 | 4.68 | 111.5 | 6.74e-15 |
| opaque-2-tiny | 1.05 | 1,632 | 6.909 | 5.338 | 0.319 | 4.68 | 108.9 | 3.44e-15 |
| pec-0.25-tiny | 1.05 | 1,008 | 5.820 | 4.894 | 0.029 | 2.89 | 94.6 | 1.86e-15 |
| mixed-0.25-tiny | 1.05 | 1,512 | 8.657 | 6.549 | 0.136 | 4.34 | 106.8 | 3.18e-15 |
| bulk-0.25-tiny | 1.05 | 2,016 | 16.626 | 12.302 | 0.181 | 5.78 | 125.8 | 6.64e-15 |
| opaque-0.25-tiny | 1.05 | 2,016 | 6.757 | 5.290 | 0.168 | 5.78 | 121.0 | 3.42e-15 |
| pec-12-mid | 1.05 | 1,338 | 4.473 | 3.509 | 0.097 | 3.84 | 104.3 | 1.97e-15 |
| mixed-12-mid | 1.05 | 2,022 | 13.272 | 5.501 | 0.146 | 5.80 | 120.9 | 3.14e-15 |
| bulk-12-mid | 1.05 | 2,676 | 25.689 | 8.938 | 0.514 | 7.68 | 158.5 | 9.65e-15 |
| opaque-12-mid | 1.05 | 2,676 | 5.641 | 5.421 | 0.392 | 7.68 | 142.3 | 5.46e-15 |
| pec-2-mid | 1.05 | 1,434 | 11.228 | 4.397 | 0.031 | 4.11 | 107.2 | 1.76e-15 |
| mixed-2-mid | 1.05 | 2,184 | 11.788 | 6.468 | 0.440 | 6.27 | 126.0 | 3.35e-15 |
| bulk-2-mid | 1.05 | 2,868 | 12.562 | 8.764 | 0.226 | 8.23 | 149.4 | 9.24e-15 |
| opaque-2-mid | 1.05 | 2,868 | 19.805 | 6.331 | 0.177 | 8.23 | 146.8 | 4.71e-15 |
| pec-0.25-mid | 1.05 | 1,764 | 6.768 | 4.114 | 0.028 | 5.06 | 116.7 | 2.89e-15 |
| mixed-0.25-mid | 1.05 | 2,664 | 12.118 | 6.861 | 0.356 | 7.64 | 142.5 | 4.09e-15 |
| bulk-0.25-mid | 1.05 | 3,528 | 15.705 | 10.776 | 0.495 | 10.12 | 184.5 | 9.47e-15 |
| opaque-0.25-mid | 1.05 | 3,528 | 5.857 | 5.754 | 0.252 | 10.12 | 182.0 | 4.71e-15 |


| group | set | test | D | samples | flags | false / good | missed / bad | quiet dB |
|---|---|---|---:|---:|---:|---:|---:|---:|
| bulk | main | normal | 1 | 2,372 | 1,712 | 1,699 / 2,359 | 0 / 0 | 0.33488 |
| bulk | main | normal | 3 | 2,372 | 823 | 818 / 2,359 | 0 / 0 | 2.0691 |
| bulk | main | air | 1 | 2,372 | 12 | 4 / 2,359 | 0 / 0 | 1.3278 |
| bulk | main | air | 3 | 2,372 | 0 | 0 / 2,359 | 0 / 0 | 2.2841 |
| bulk | main | jump | 1 | 2,372 | 2 | 2 / 2,359 | 0 / 0 | 2.2841 |
| bulk | main | jump | 3 | 2,372 | 0 | 0 / 2,359 | 0 / 0 | 2.2841 |
| bulk | main | vector | 1 | 2,372 | 90 | 78 / 2,359 | 0 / 0 | 1.3278 |
| bulk | main | vector | 3 | 2,372 | 24 | 18 / 2,359 | 0 / 0 | 2.0691 |
| bulk | main | all jump | 1 | 2,372 | 22 | 14 / 2,359 | 0 / 0 | 1.3278 |
| bulk | main | all jump | 3 | 2,372 | 0 | 0 / 2,359 | 0 / 0 | 2.2841 |
| bulk | weak | normal | 1 | 28 | 26 | 18 / 18 | 0 / 0 | 2.6427 |
| bulk | weak | normal | 3 | 28 | 14 | 8 / 18 | 0 / 0 | 2.6427 |
| bulk | weak | air | 1 | 28 | 14 | 4 / 18 | 0 / 0 | 0.80054 |
| bulk | weak | air | 3 | 28 | 0 | 0 / 18 | 0 / 0 | 2.6427 |
| bulk | weak | jump | 1 | 28 | 6 | 2 / 18 | 0 / 0 | 2.6427 |
| bulk | weak | jump | 3 | 28 | 0 | 0 / 18 | 0 / 0 | 2.6427 |
| bulk | weak | vector | 1 | 28 | 18 | 8 / 18 | 0 / 0 | 0.80054 |
| bulk | weak | vector | 3 | 28 | 12 | 2 / 18 | 0 / 0 | 0.80054 |
| bulk | weak | all jump | 1 | 28 | 16 | 6 / 18 | 0 / 0 | 0.80054 |
| bulk | weak | all jump | 3 | 28 | 2 | 0 / 18 | 0 / 0 | 2.6427 |
| mid | main | normal | 1 | 4,724 | 1,420 | 1,419 / 4,718 | 0 / 0 | 1.2462 |
| mid | main | normal | 3 | 4,724 | 415 | 415 / 4,718 | 0 / 0 | 1.8644 |
| mid | main | air | 1 | 4,724 | 1 | 0 / 4,718 | 0 / 0 | 1.2462 |
| mid | main | air | 3 | 4,724 | 0 | 0 / 4,718 | 0 / 0 | 1.8644 |
| mid | main | jump | 1 | 4,724 | 1 | 0 / 4,718 | 0 / 0 | 1.2462 |
| mid | main | jump | 3 | 4,724 | 0 | 0 / 4,718 | 0 / 0 | 1.8644 |
| mid | main | vector | 1 | 4,724 | 37 | 36 / 4,718 | 0 / 0 | 1.2462 |
| mid | main | vector | 3 | 4,724 | 0 | 0 / 4,718 | 0 / 0 | 1.8644 |
| mid | main | all jump | 1 | 4,724 | 35 | 34 / 4,718 | 0 / 0 | 1.2462 |
| mid | main | all jump | 3 | 4,724 | 0 | 0 / 4,718 | 0 / 0 | 1.8644 |
| mid | weak | normal | 1 | 76 | 72 | 60 / 64 | 0 / 4 | 0.20582 |
| mid | weak | normal | 3 | 76 | 24 | 20 / 64 | 0 / 4 | 1.5517 |
| mid | weak | air | 1 | 76 | 8 | 6 / 64 | 2 / 4 | 3.1037 |
| mid | weak | air | 3 | 76 | 0 | 0 / 64 | 4 / 4 | 3.2043 |
| mid | weak | jump | 1 | 76 | 4 | 2 / 64 | 2 / 4 | 3.1037 |
| mid | weak | jump | 3 | 76 | 0 | 0 / 64 | 4 / 4 | 3.2043 |
| mid | weak | vector | 1 | 76 | 40 | 32 / 64 | 0 / 4 | 1.5517 |
| mid | weak | vector | 3 | 76 | 2 | 2 / 64 | 4 / 4 | 3.2043 |
| mid | weak | all jump | 1 | 76 | 38 | 32 / 64 | 0 / 4 | 1.5517 |
| mid | weak | all jump | 3 | 76 | 2 | 2 / 64 | 4 / 4 | 3.2043 |
| mixed | main | normal | 1 | 2,284 | 1,107 | 1,079 / 2,256 | 0 / 0 | 0.2483 |
| mixed | main | normal | 3 | 2,284 | 96 | 90 / 2,256 | 0 / 0 | 2.14 |
| mixed | main | air | 1 | 2,284 | 0 | 0 / 2,256 | 0 / 0 | 2.8125 |
| mixed | main | air | 3 | 2,284 | 0 | 0 / 2,256 | 0 / 0 | 2.8125 |
| mixed | main | jump | 1 | 2,284 | 0 | 0 / 2,256 | 0 / 0 | 2.8125 |
| mixed | main | jump | 3 | 2,284 | 0 | 0 / 2,256 | 0 / 0 | 2.8125 |
| mixed | main | vector | 1 | 2,284 | 14 | 8 / 2,256 | 0 / 0 | 2.368 |
| mixed | main | vector | 3 | 2,284 | 0 | 0 / 2,256 | 0 / 0 | 2.8125 |
| mixed | main | all jump | 1 | 2,284 | 4 | 2 / 2,256 | 0 / 0 | 2.8125 |
| mixed | main | all jump | 3 | 2,284 | 0 | 0 / 2,256 | 0 / 0 | 2.8125 |
| mixed | weak | normal | 1 | 116 | 114 | 64 / 64 | 0 / 20 | 2.5557 |
| mixed | weak | normal | 3 | 116 | 44 | 22 / 64 | 2 / 20 | 6.2604 |
| mixed | weak | air | 1 | 116 | 22 | 6 / 64 | 10 / 20 | 6.9235 |
| mixed | weak | air | 3 | 116 | 4 | 0 / 64 | 16 / 20 | 6.9235 |
| mixed | weak | jump | 1 | 116 | 16 | 2 / 64 | 12 / 20 | 6.9235 |
| mixed | weak | jump | 3 | 116 | 4 | 0 / 64 | 16 / 20 | 6.9235 |
| mixed | weak | vector | 1 | 116 | 90 | 44 / 64 | 0 / 20 | 1.8997 |
| mixed | weak | vector | 3 | 116 | 24 | 6 / 64 | 10 / 20 | 6.9235 |
| mixed | weak | all jump | 1 | 116 | 76 | 40 / 64 | 4 / 20 | 6.9235 |
| mixed | weak | all jump | 3 | 116 | 16 | 2 / 64 | 12 / 20 | 6.9235 |
| opaque | main | normal | 1 | 2,396 | 22 | 6 / 2,368 | 0 / 2 | 1.3738 |
| opaque | main | normal | 3 | 2,396 | 0 | 0 / 2,368 | 2 / 2 | 3.195 |
| opaque | main | air | 1 | 2,396 | 14 | 7 / 2,368 | 0 / 2 | 2.8078 |
| opaque | main | air | 3 | 2,396 | 0 | 0 / 2,368 | 2 / 2 | 3.195 |
| opaque | main | jump | 1 | 2,396 | 14 | 7 / 2,368 | 0 / 2 | 2.8078 |
| opaque | main | jump | 3 | 2,396 | 0 | 0 / 2,368 | 2 / 2 | 3.195 |
| opaque | main | vector | 1 | 2,396 | 122 | 97 / 2,368 | 0 / 2 | 1.0404 |
| opaque | main | vector | 3 | 2,396 | 26 | 16 / 2,368 | 0 / 2 | 2.8078 |
| opaque | main | all jump | 1 | 2,396 | 122 | 97 / 2,368 | 0 / 2 | 1.0404 |
| opaque | main | all jump | 3 | 2,396 | 26 | 16 / 2,368 | 0 / 2 | 2.8078 |
| opaque | weak | normal | 1 | 4 | 0 | 0 / 2 | 0 / 0 | 1.0595 |
| opaque | weak | normal | 3 | 4 | 0 | 0 / 2 | 0 / 0 | 1.0595 |
| opaque | weak | air | 1 | 4 | 0 | 0 / 2 | 0 / 0 | 1.0595 |
| opaque | weak | air | 3 | 4 | 0 | 0 / 2 | 0 / 0 | 1.0595 |
| opaque | weak | jump | 1 | 4 | 0 | 0 / 2 | 0 / 0 | 1.0595 |
| opaque | weak | jump | 3 | 4 | 0 | 0 / 2 | 0 / 0 | 1.0595 |
| opaque | weak | vector | 1 | 4 | 4 | 2 / 2 | 0 / 0 | 0 |
| opaque | weak | vector | 3 | 4 | 2 | 0 / 2 | 0 / 0 | 0.11387 |
| opaque | weak | all jump | 1 | 4 | 4 | 2 / 2 | 0 / 0 | 0 |
| opaque | weak | all jump | 3 | 4 | 2 | 0 / 2 | 0 / 0 | 0.11387 |
| pec | main | normal | 1 | 2,396 | 4 | 0 / 2,338 | 10 / 11 | 4.937 |
| pec | main | normal | 3 | 2,396 | 1 | 0 / 2,338 | 10 / 11 | 4.937 |
| pec | main | air | 1 | 2,396 | 4 | 0 / 2,338 | 10 / 11 | 4.937 |
| pec | main | air | 3 | 2,396 | 1 | 0 / 2,338 | 10 / 11 | 4.937 |
| pec | main | jump | 1 | 2,396 | 4 | 0 / 2,338 | 10 / 11 | 4.937 |
| pec | main | jump | 3 | 2,396 | 1 | 0 / 2,338 | 10 / 11 | 4.937 |
| pec | main | vector | 1 | 2,396 | 41 | 15 / 2,338 | 2 / 11 | 3.4069 |
| pec | main | vector | 3 | 2,396 | 1 | 0 / 2,338 | 10 / 11 | 4.937 |
| pec | main | all jump | 1 | 2,396 | 41 | 15 / 2,338 | 2 / 11 | 3.4069 |
| pec | main | all jump | 3 | 2,396 | 1 | 0 / 2,338 | 10 / 11 | 4.937 |
| pec | weak | normal | 1 | 4 | 0 | 0 / 2 | 0 / 0 | 2.2343 |
| pec | weak | normal | 3 | 4 | 0 | 0 / 2 | 0 / 0 | 2.2343 |
| pec | weak | air | 1 | 4 | 0 | 0 / 2 | 0 / 0 | 2.2343 |
| pec | weak | air | 3 | 4 | 0 | 0 / 2 | 0 / 0 | 2.2343 |
| pec | weak | jump | 1 | 4 | 0 | 0 / 2 | 0 / 0 | 2.2343 |
| pec | weak | jump | 3 | 4 | 0 | 0 / 2 | 0 / 0 | 2.2343 |
| pec | weak | vector | 1 | 4 | 2 | 0 / 2 | 0 / 0 | 0.20582 |
| pec | weak | vector | 3 | 4 | 0 | 0 / 2 | 0 / 0 | 2.2343 |
| pec | weak | all jump | 1 | 4 | 2 | 0 / 2 | 0 / 0 | 0.20582 |
| pec | weak | all jump | 3 | 4 | 0 | 0 / 2 | 0 / 0 | 2.2343 |
| tiny | main | normal | 1 | 4,724 | 1,425 | 1,365 / 4,603 | 10 / 13 | 4.937 |
| tiny | main | normal | 3 | 4,724 | 505 | 493 / 4,603 | 12 / 13 | 4.937 |
| tiny | main | air | 1 | 4,724 | 29 | 11 / 4,603 | 10 / 13 | 4.937 |
| tiny | main | air | 3 | 4,724 | 1 | 0 / 4,603 | 12 / 13 | 4.937 |
| tiny | main | jump | 1 | 4,724 | 19 | 9 / 4,603 | 10 / 13 | 4.937 |
| tiny | main | jump | 3 | 4,724 | 1 | 0 / 4,603 | 12 / 13 | 4.937 |
| tiny | main | vector | 1 | 4,724 | 230 | 162 / 4,603 | 2 / 13 | 3.4069 |
| tiny | main | vector | 3 | 4,724 | 51 | 34 / 4,603 | 10 / 13 | 4.937 |
| tiny | main | all jump | 1 | 4,724 | 154 | 94 / 4,603 | 2 / 13 | 3.4069 |
| tiny | main | all jump | 3 | 4,724 | 27 | 16 / 4,603 | 10 / 13 | 4.937 |
| tiny | weak | normal | 1 | 76 | 68 | 22 / 22 | 0 / 16 | 2.6427 |
| tiny | weak | normal | 3 | 76 | 34 | 10 / 22 | 2 / 16 | 6.2604 |
| tiny | weak | air | 1 | 76 | 28 | 4 / 22 | 8 / 16 | 6.9235 |
| tiny | weak | air | 3 | 76 | 4 | 0 / 22 | 12 / 16 | 6.9235 |
| tiny | weak | jump | 1 | 76 | 18 | 2 / 22 | 10 / 16 | 6.9235 |
| tiny | weak | jump | 3 | 76 | 4 | 0 / 22 | 12 / 16 | 6.9235 |
| tiny | weak | vector | 1 | 76 | 74 | 22 / 22 | 0 / 16 | 1.8997 |
| tiny | weak | vector | 3 | 76 | 36 | 6 / 22 | 6 / 16 | 6.9235 |
| tiny | weak | all jump | 1 | 76 | 60 | 16 / 22 | 4 / 16 | 6.9235 |
| tiny | weak | all jump | 3 | 76 | 18 | 0 / 22 | 8 / 16 | 6.9235 |

[Computed arrays](traction_pairs.npz) and [per-look error above 1 dB](traction_pairs_misses.csv). A scalar string in the NPZ references a byte-identical array under the named key. ΔF uses the peak-normalized complex difference where complex controls are available. The last five columns give maximum diagnostic discrepancies divided by computed peak.

| setting | main | % ≤1 | >3 | max dB | weak | >3 | max dB | ΔF | normal | air | jump | vector | all jump |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| pec-12-tiny | 398 | 96.985 | 0 | 2.33 | 2 | 0 | 2.2343 | 0.04465 | 0.01243 | 0.01243 | 0.01243 | 0.01244 | 0.01244 |
| mixed-12-tiny | 378 | 97.354 | 0 | 2.14 | 22 | 4 | 6.2604 | 0.04653 | 0.04147 | 0.01541 | 0.014 | 0.0155 | 0.01408 |
| bulk-12-tiny | 394 | 99.239 | 0 | 1.3278 | 6 | 0 | 1.9536 | 0.04879 | 0.1433 | 0.01505 | 0.01362 | 0.01516 | 0.01379 |
| opaque-12-tiny | 398 | 99.497 | 0 | 1.094 | 2 | 0 | 1.0595 | 0.02896 | 0.01771 | 0.02061 | 0.02061 | 0.0218 | 0.0218 |
| pec-2-tiny | 400 | 91.750 | 11 | 11.325 | 0 | 0 | 0 | 0.04328 | 0.0106 | 0.0106 | 0.0106 | 0.01067 | 0.01067 |
| mixed-2-tiny | 382 | 95.812 | 0 | 2.8125 | 18 | 8 | 6.9235 | 0.03616 | 0.06011 | 0.01407 | 0.01274 | 0.0142 | 0.01297 |
| bulk-2-tiny | 396 | 97.980 | 0 | 2.2841 | 4 | 0 | 2.6427 | 0.03668 | 0.1422 | 0.01474 | 0.01209 | 0.01477 | 0.01229 |
| opaque-2-tiny | 400 | 96.000 | 2 | 3.195 | 0 | 0 | 0 | 0.025 | 0.01232 | 0.01888 | 0.01888 | 0.02065 | 0.02065 |
| pec-0.25-tiny | 400 | 97.750 | 0 | 2.8144 | 0 | 0 | 0 | 0.02395 | 0.01088 | 0.01088 | 0.01088 | 0.01098 | 0.01098 |
| mixed-0.25-tiny | 382 | 99.476 | 0 | 1.3715 | 18 | 4 | 3.8867 | 0.02263 | 0.06196 | 0.01256 | 0.01118 | 0.0127 | 0.01129 |
| bulk-0.25-tiny | 396 | 99.495 | 0 | 1.6201 | 4 | 0 | 1.4951 | 0.02287 | 0.1419 | 0.01252 | 0.01083 | 0.01304 | 0.01086 |
| opaque-0.25-tiny | 400 | 98.000 | 0 | 2.8078 | 0 | 0 | 0 | 0.02213 | 0.0144 | 0.01881 | 0.01881 | 0.01942 | 0.01942 |
| pec-12-mid | 398 | 100.000 | 0 | 0.27906 | 2 | 0 | 0.20582 | 0.001704 | 0.003559 | 0.003559 | 0.003559 | 0.003579 | 0.003579 |
| mixed-12-mid | 378 | 100.000 | 0 | 0.082149 | 22 | 0 | 0.098458 | 0.001774 | 0.04038 | 0.004384 | 0.004278 | 0.004821 | 0.004706 |
| bulk-12-mid | 394 | 100.000 | 0 | 0.13449 | 6 | 0 | 0.14374 | 0.004369 | 0.1169 | 0.004273 | 0.004125 | 0.00469 | 0.004282 |
| opaque-12-mid | 398 | 100.000 | 0 | 0.18342 | 2 | 0 | 0.11387 | 0.00326 | 0.005591 | 0.00731 | 0.00731 | 0.007352 | 0.007352 |
| pec-2-mid | 400 | 99.000 | 0 | 1.2462 | 0 | 0 | 0 | 0.004935 | 0.003741 | 0.003741 | 0.003741 | 0.003778 | 0.003778 |
| mixed-2-mid | 382 | 100.000 | 0 | 0.80271 | 18 | 4 | 3.2043 | 0.005458 | 0.05647 | 0.005413 | 0.005008 | 0.005631 | 0.005291 |
| bulk-2-mid | 396 | 100.000 | 0 | 0.8527 | 4 | 0 | 0.80054 | 0.006775 | 0.1412 | 0.004492 | 0.004071 | 0.004608 | 0.004207 |
| opaque-2-mid | 400 | 100.000 | 0 | 0.55887 | 0 | 0 | 0 | 0.005719 | 0.005925 | 0.007694 | 0.007694 | 0.009029 | 0.009029 |
| pec-0.25-mid | 400 | 100.000 | 0 | 0.68623 | 0 | 0 | 0 | 0.01414 | 0.003767 | 0.003767 | 0.003767 | 0.003811 | 0.003811 |
| mixed-0.25-mid | 382 | 100.000 | 0 | 0.33981 | 18 | 0 | 1.3145 | 0.004774 | 0.06165 | 0.005392 | 0.004971 | 0.005431 | 0.005012 |
| bulk-0.25-mid | 396 | 100.000 | 0 | 0.31742 | 4 | 0 | 0.28897 | 0.005588 | 0.1401 | 0.004406 | 0.004188 | 0.004464 | 0.004238 |
| opaque-0.25-mid | 400 | 99.500 | 0 | 1.8644 | 0 | 0 | 0 | 0.01871 | 0.006685 | 0.008166 | 0.008166 | 0.01496 | 0.01496 |

## Frozen extension

The [planned aircraft and assembly cases](traction_plans.jsonl) use the same two thresholds. Do not recalibrate on these targets.

## Repeat from tools/FULL_WAVE

Prepare the sphere pair controls as in [Gaps](GAPS.md). Use [the PRIME instructions](PRIME.md) for the public inputs.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for mm in 12 2 .25; do
  order=48
  if [ "$mm" = .25 ]; then order=96; fi
  for kind in pec mixed bulk opaque; do
    python -m checks.gaps "$kind" "$mm" --prepare --degree "$order" || exit
  done
done
for level in tiny mid; do
  for mm in 12 2 .25; do
    for kind in pec mixed bulk opaque; do
      nice -n 19 python -m checks.traction_cases "$kind" "$mm" "$level" || exit
    done
  done >"results/traction_$level.jsonl"
done
(
  nice -n 19 python -m checks.traction_challenge IVA 1 --plan || exit
  nice -n 19 python -m checks.traction_challenge IVA 2 --plan || exit
  nice -n 19 python -m checks.traction_challenge IVA 3 --plan || exit
  nice -n 19 python -m checks.traction_challenge IVB 1 --plan || exit
  nice -n 19 python -m checks.traction_challenge IVC 1 --plan || exit
  nice -n 19 python -m checks.traction_challenge IVC 2 --plan || exit
  nice -n 19 python -m checks.traction_challenge rocket 1.5 --plan || exit
  nice -n 19 python -m checks.traction_challenge rocket 3 --plan || exit
  nice -n 19 python -m checks.traction_challenge rocket 4 --plan || exit
  nice -n 19 python -m checks.traction_challenge loaded 1.5 --plan || exit
) >results/traction_plans.jsonl
python -m checks.traction_report --collect
~~~
