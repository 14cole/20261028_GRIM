# Correcting the average field of a single small region

A weak polarization can have a large relative error when the first variation vanishes. For one material in air, match the second variation of the electrostatic and magnetostatic dipoles, while retaining the full frequency-dependent volume solve. The correction tested here uses the same tensor N for the electric and magnetic diagonal sectors. Leave the curl interactions unchanged.

## Construction

For cell fractions fᵢ, normals nᵢ, and a constant contrast X = εᵣ − I or μᵣ − I, the [laminate law](../METHOD.md#volume-polarization-solver) has expansion fᵢX − fᵢ(1−fᵢ) X nᵢnᵢᵀ X + O(‖X‖³). Let Hᵢⱼ be the static tensor of the volume grid including the negative self term. For a uniform incident field the second variation of the mean polarization is −X Nₕ X, with

```text
W   = Σᵢ fᵢ
Nₕ  = [Σᵢ fᵢ(1−fᵢ) nᵢnᵢᵀ − Σᵢⱼ fᵢ Hᵢⱼ fⱼ] / W
ΔEᵢ = (Nₕ − N) Σⱼ Pⱼ / W .
```

P is the unknown cell polarization, already scaled by the occupied fraction. Add ΔEᵢ at every active cell in every matrix application. The update is a real symmetric rank-at-most-three matrix per sector. Its constant spatial part shifts the second variation to −X N X. The static continuum N comes from the [surface charge integral](STATIC_CHARGE.md) on the actual input polygons. The update does not ensure accuracy at high contrast, in higher spatial moments or at larger electrical size.

The slow prototype applies the existing scalar-potential part of the complex surface operator at normalized k = 1e−8. It uses three real charge maps and sums the static grid operator on three independent uniform inputs. The fast version uses the scalar surface integral at level 1. Compute the cell pair weights Σᵢ fᵢ fᵢ₊ᵣ by one real FFT and one inverse FFT with linear padding. Contract each displacement with the same static near and far dyads. The largest entry difference in Nₕ over all comparisons is 2.22e-15.

## Fields against the independent limit

Keep the centered [fraction normals](INTERFACE.md), cell count, polarizations and iterative tolerances fixed. The first group uses the [near-air examples](BORN_NULLS.md) and the second the [original tilted materials](ELLIPSOIDS.md). Use their 168 bistatic directions and all four channels at k₀a = 2e−8. Direct fields only. Give main and weak maximum dB errors, split 40 dB below peak. ΔF is maximum complex error divided by peak. [Signed misses](mean_misses.csv) include all finite errors above 1 dB.

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority worker sharing a four-core quota. NumPy 2.3.5, SciPy 1.17.0. Each corrected solve ran in a fresh process. Use the original reports for baseline timing. Wall times include competition for the host. Use process CPU times to compare the work. RSS includes the reference.

| case | grid | method | unknowns | steps | wall s | CPU s | surface CPU | grid CPU | peak MiB | main % in 1 dB | worst dB | over 3 dB | ΔF |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| oblique | 16 | base | 5574 | 2 | – | – | – | – | – | 100.00 | 0.075126/0.47511 | 0/0 | 0.008606 |
| oblique | 16 | slow | 5574 | 2 | 18.837 | 3.812 | 3.3410 | 0.1274 | 77.3 | 100.00 | 0.075076/0.079994 | 0/0 | 0.008606 |
| oblique | 16 | fast | 5574 | 2 | 0.984 | 0.770 | 0.2831 | 0.0097 | 76.9 | 100.00 | 0.075076/0.080364 | 0/0 | 0.008606 |
| magnetic | 16 | base | 11148 | 2 | – | – | – | – | – | 100.00 | 0.075126/0.47511 | 0/0 | 0.008606 |
| magnetic | 16 | slow | 11148 | 2 | 47.495 | 5.186 | 4.5713 | 0.0900 | 83.1 | 100.00 | 0.075076/0.079994 | 0/0 | 0.008606 |
| magnetic | 16 | fast | 11148 | 2 | 0.827 | 0.666 | 0.3339 | 0.0032 | 83.0 | 100.00 | 0.075076/0.080364 | 0/0 | 0.008606 |
| flat | 16 | base | 2820 | 3 | – | – | – | – | – | 100.00 | 0.078054/9.5774 | 0/1 | 0.008654 |
| flat | 16 | slow | 2820 | 3 | 26.381 | 6.226 | 5.8917 | 0.0487 | 75.7 | 100.00 | 0.075083/0.074862 | 0/0 | 0.008606 |
| flat | 16 | fast | 2820 | 3 | 0.813 | 0.647 | 0.4483 | 0.0040 | 76.0 | 100.00 | 0.075083/0.074911 | 0/0 | 0.008606 |
| rod | 16 | base | 2028 | 2 | – | – | – | – | – | 100.00 | 0.075104/3.5315 | 0/1 | 0.008606 |
| rod | 16 | slow | 2028 | 2 | 23.360 | 6.375 | 6.0401 | 0.0262 | 74.8 | 100.00 | 0.075076/0.19886 | 0/0 | 0.008606 |
| rod | 16 | fast | 2028 | 2 | 0.682 | 0.476 | 0.3346 | 0.0031 | 74.7 | 100.00 | 0.075076/0.15297 | 0/0 | 0.008606 |
| dual | 16 | base | 11148 | 2 | – | – | – | – | – | 100.00 | 0.075174/1.4209 | 0/0 | 0.008606 |
| dual | 16 | slow | 11148 | 2 | 11.550 | 3.974 | 3.3760 | 0.0912 | 82.7 | 100.00 | 0.075076/0.079979 | 0/0 | 0.008606 |
| dual | 16 | fast | 11148 | 2 | 0.721 | 0.631 | 0.3226 | 0.0263 | 82.7 | 100.00 | 0.075076/0.080349 | 0/0 | 0.008606 |
| mixed | 16 | base | 4056 | 2 | – | – | – | – | – | 100.00 | 0.090448/0.90548 | 0/0 | 0.00861 |
| mixed | 16 | slow | 4056 | 2 | 30.760 | 6.429 | 5.8252 | 0.0467 | 76.5 | 100.00 | 0.075098/0.078977 | 0/0 | 0.008606 |
| mixed | 16 | fast | 4056 | 2 | 0.834 | 0.663 | 0.3568 | 0.0105 | 76.6 | 100.00 | 0.075095/0.08042 | 0/0 | 0.008606 |
| oblique | 32 | base | 38790 | 2 | – | – | – | – | – | 100.00 | 0.075101/0.26148 | 0/0 | 0.008606 |
| oblique | 32 | slow | 38790 | 2 | 23.097 | 5.092 | 3.4193 | 0.3284 | 120.1 | 100.00 | 0.075076/0.080093 | 0/0 | 0.008606 |
| oblique | 32 | fast | 38790 | 2 | 2.198 | 1.679 | 0.2591 | 0.0129 | 120.3 | 100.00 | 0.075076/0.080463 | 0/0 | 0.008606 |
| magnetic | 32 | base | 77580 | 2 | – | – | – | – | – | 100.00 | 0.075101/0.26148 | 0/0 | 0.008606 |
| magnetic | 32 | slow | 77580 | 2 | 4.758 | 3.557 | 1.6500 | 0.2147 | 133.6 | 100.00 | 0.075076/0.080093 | 0/0 | 0.008606 |
| magnetic | 32 | fast | 77580 | 2 | 3.106 | 2.514 | 0.3922 | 0.0254 | 134.1 | 100.00 | 0.075076/0.080463 | 0/0 | 0.008606 |
| flat | 32 | base | 17244 | 3 | – | – | – | – | – | 100.00 | 0.076513/6.6081 | 0/1 | 0.008627 |
| flat | 32 | slow | 17244 | 3 | 12.510 | 5.216 | 3.5874 | 0.3178 | 105.1 | 100.00 | 0.075083/0.074756 | 0/0 | 0.008606 |
| flat | 32 | fast | 17244 | 3 | 1.407 | 1.216 | 0.4639 | 0.0260 | 105.2 | 100.00 | 0.075083/0.074805 | 0/0 | 0.008606 |
| rod | 32 | base | 12912 | 2 | – | – | – | – | – | 100.00 | 0.07509/2.7554 | 0/0 | 0.008606 |
| rod | 32 | slow | 12912 | 2 | 5.627 | 4.590 | 3.8952 | 0.0986 | 93.3 | 100.00 | 0.075076/0.19831 | 0/0 | 0.008606 |
| rod | 32 | fast | 12912 | 2 | 1.200 | 0.945 | 0.4438 | 0.0226 | 93.2 | 100.00 | 0.075076/0.15242 | 0/0 | 0.008606 |
| dual | 32 | base | 77580 | 2 | – | – | – | – | – | 100.00 | 0.075125/0.66064 | 0/0 | 0.008606 |
| dual | 32 | slow | 77580 | 2 | 7.232 | 5.849 | 3.2731 | 0.2116 | 134.6 | 100.00 | 0.075076/0.08008 | 0/0 | 0.008606 |
| dual | 32 | fast | 77580 | 2 | 4.185 | 3.695 | 0.6921 | 0.0375 | 134.0 | 100.00 | 0.075076/0.08045 | 0/0 | 0.008606 |
| mixed | 32 | base | 25824 | 2 | – | – | – | – | – | 100.00 | 0.082626/0.55981 | 0/0 | 0.008608 |
| mixed | 32 | slow | 25824 | 2 | 6.588 | 5.422 | 3.9042 | 0.2514 | 112.5 | 100.00 | 0.07509/0.080525 | 0/0 | 0.008606 |
| mixed | 32 | fast | 25824 | 2 | 2.299 | 2.061 | 0.5575 | 0.0249 | 112.1 | 100.00 | 0.075086/0.081968 | 0/0 | 0.008606 |
| round | 18 | base | 22608 | 9 | – | – | – | – | – | 100.00 | 0.07482/– | 0/0 | 0.007954 |
| round | 18 | slow | 22608 | 9 | 4.641 | 3.846 | 2.2233 | 0.0885 | 93.8 | 100.00 | 0.07482/– | 0/0 | 0.007954 |
| round | 18 | fast | 22608 | 9 | 4.938 | 2.245 | 0.6485 | 0.0166 | 95.6 | 100.00 | 0.07482/– | 0/0 | 0.007954 |
| slant | 18 | base | 15468 | 9 | – | – | – | – | – | 99.10 | 1.6113/2.3143 | 0/0 | 0.009034 |
| slant | 18 | slow | 15468 | 9 | 4.192 | 3.244 | 2.2279 | 0.0582 | 89.0 | 100.00 | 0.10505/0.08178 | 0/0 | 0.007752 |
| slant | 18 | fast | 15468 | 9 | 3.175 | 2.376 | 0.5091 | 0.0115 | 89.1 | 100.00 | 0.10504/0.081738 | 0/0 | 0.007752 |
| blade | 18 | base | 3816 | 14 | – | – | – | – | – | 91.02 | 6.9991/19.565 | 6/4 | 0.05971 |
| blade | 18 | slow | 3816 | 14 | 8.442 | 6.763 | 6.1037 | 0.0890 | 78.0 | 100.00 | 0.36388/3.1932 | 0/1 | 0.001924 |
| blade | 18 | fast | 3816 | 14 | 1.465 | 1.183 | 0.5892 | 0.0082 | 77.9 | 100.00 | 0.3639/3.193 | 0/1 | 0.001919 |
| tilted | 18 | base | 14592 | 11 | – | – | – | – | – | 98.80 | 1.6629/3.1661 | 0/1 | 0.007693 |
| tilted | 18 | slow | 14592 | 11 | 3.855 | 3.172 | 2.4593 | 0.0857 | 86.7 | 100.00 | 0.2268/0.27715 | 0/0 | 0.007782 |
| tilted | 18 | fast | 14592 | 11 | 1.480 | 1.204 | 0.2320 | 0.0100 | 86.5 | 100.00 | 0.22673/0.27706 | 0/0 | 0.007782 |
| long | 18 | base | 2814 | 12 | – | – | – | – | – | 100.00 | 0.47995/– | 0/0 | 0.006151 |
| long | 18 | slow | 2814 | 12 | 7.218 | 5.926 | 5.1887 | 0.2143 | 75.5 | 100.00 | 0.26524/– | 0/0 | 0.003885 |
| long | 18 | fast | 2814 | 12 | 1.138 | 0.903 | 0.5564 | 0.0118 | 75.5 | 100.00 | 0.26581/– | 0/0 | 0.003888 |
| ferrite | 18 | base | 9408 | 12 | – | – | – | – | – | 97.01 | 4.0522/3.866 | 2/1 | 0.01987 |
| ferrite | 18 | slow | 9408 | 12 | 5.349 | 4.391 | 3.5835 | 0.0475 | 82.9 | 100.00 | 0.87433/0.5725 | 0/0 | 0.005007 |
| ferrite | 18 | fast | 9408 | 12 | 1.079 | 0.916 | 0.2980 | 0.0055 | 83.4 | 100.00 | 0.87456/0.57255 | 0/0 | 0.005007 |
| round | 30 | base | 96768 | 9 | – | – | – | – | – | 100.00 | 0.074922/– | 0/0 | 0.008212 |
| round | 30 | slow | 96768 | 9 | 12.766 | 10.035 | 2.8617 | 0.8646 | 157.2 | 100.00 | 0.074922/– | 0/0 | 0.008212 |
| round | 30 | fast | 96768 | 9 | 9.939 | 7.913 | 0.3834 | 0.0280 | 155.9 | 100.00 | 0.074922/– | 0/0 | 0.008212 |
| slant | 30 | base | 64620 | 9 | – | – | – | – | – | 100.00 | 0.95236/1.4112 | 0/0 | 0.008795 |
| slant | 30 | slow | 64620 | 9 | 10.365 | 8.267 | 2.8995 | 0.2236 | 154.2 | 100.00 | 0.091752/0.078456 | 0/0 | 0.008114 |
| slant | 30 | fast | 64620 | 9 | 5.799 | 4.593 | 0.4228 | 0.0409 | 154.7 | 100.00 | 0.091743/0.078504 | 0/0 | 0.008114 |
| blade | 30 | base | 14436 | 15 | – | – | – | – | – | 95.96 | 3.8562/14.67 | 2/2 | 0.03913 |
| blade | 30 | slow | 14436 | 15 | 15.627 | 6.255 | 3.3835 | 0.2889 | 100.4 | 100.00 | 0.35713/2.5333 | 0/0 | 0.003967 |
| blade | 30 | fast | 14436 | 15 | 3.636 | 2.926 | 0.6609 | 0.0136 | 100.4 | 100.00 | 0.35654/2.5331 | 0/0 | 0.003969 |
| tilted | 30 | base | 60924 | 11 | – | – | – | – | – | 100.00 | 0.97712/1.8776 | 0/0 | 0.00808 |
| tilted | 30 | slow | 60924 | 11 | 9.694 | 6.568 | 2.9265 | 0.5087 | 147.6 | 100.00 | 0.15742/0.1873 | 0/0 | 0.008135 |
| tilted | 30 | fast | 60924 | 11 | 8.138 | 4.909 | 0.2285 | 0.0476 | 147.6 | 100.00 | 0.15735/0.18721 | 0/0 | 0.008135 |
| long | 30 | base | 10914 | 12 | – | – | – | – | – | 100.00 | 0.28114/– | 0/0 | 0.001205 |
| long | 30 | slow | 10914 | 12 | 9.920 | 5.678 | 4.6505 | 0.1301 | 89.1 | 100.00 | 0.15924/– | 0/0 | 0.006312 |
| long | 30 | fast | 10914 | 12 | 2.232 | 1.178 | 0.3691 | 0.0122 | 89.6 | 100.00 | 0.1598/– | 0/0 | 0.006315 |
| ferrite | 30 | base | 37848 | 12 | – | – | – | – | – | 99.55 | 2.446/1.961 | 0/0 | 0.01483 |
| ferrite | 30 | slow | 37848 | 12 | 12.868 | 6.116 | 3.1444 | 0.2899 | 122.8 | 100.00 | 0.52997/0.29924 | 0/0 | 0.006489 |
| ferrite | 30 | fast | 37848 | 12 | 3.067 | 2.462 | 0.4938 | 0.0221 | 122.6 | 100.00 | 0.53019/0.29928 | 0/0 | 0.006489 |

## All corrected runs

| method | wall s | CPU s | surface CPU | grid CPU | peak MiB | worst weak dB near air |
|---|---:|---:|---:|---:|---:|---:|
| slow | 323.132 | 131.988 | 90.427 | 4.742 | 157.2 | 0.19886 |
| fast | 65.341 | 48.768 | 10.280 | 0.434 | 155.9 | 0.15297 |

## Repeat from the tool directory

Build the prototype in [the static charge test](STATIC_CHARGE.md). Use the raw baseline records and the volume code at `1059fb6`.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/gradient_control
git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control
export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"
for i in {0..23}; do
  nice -n 19 python -P -m checks.mean_polarization "$i" || exit
done >results/mean_polarization.jsonl
for i in {0..23}; do
  nice -n 19 python -P -m checks.mean_fast "$i" || exit
done >results/mean_fast.jsonl
unset PYTHONPATH
python -m checks.mean_report
```
