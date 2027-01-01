# Tilted ellipsoids in the static limit

A translated triaxial body can couple both polarizations even at very low frequency. Rotate the dielectric and magnetic principal directions independently of one another and of the geometry. This removes the spherical symmetry of the [first comparison](INTERFACE.md).

## Independent limit

Let a, b, c be the three semiaxes, D = diag(a²,b²,c²) and Q the proper rotation of the body. The depolarization factors in the body frame are

```text
nᵢ = abc/2 ∫₀^∞ ds / [(s + Dᵢᵢ) sqrt(det(sI+D))]
   = abc/3 R_D(Dⱼⱼ, Dₖₖ, Dᵢᵢ),  {i,j,k} = {1,2,3}.
N = Q diag(n) Qᵀ,     V = 4πabc/3.
A(C) = V [I + (C−I)N]⁻¹ (C−I).
```

Check the Carlson symmetric elliptic integral against scalar quadrature with s = t⁻² − 1 after normalizing all lengths by a. Check Σnᵢ = 1. The uniform interior field satisfies E = E₀ − N P and P = (C−I) E in relative units. Hence the dipole divided by incident amplitude is A. Apply the magnetic dual for μᵣ. For radar directions r and s at the transmitter and receiver, incident polarization p, receive polarization q, and center o, use the leading Rayleigh coefficient

```text
Fqp = k₀² exp(j k₀(r+s)·o)/(4π) [qᵀ A(εᵣ) p − (q×s)ᵀ A(μᵣ) (p×r)].
```

Use k₀a = 2e-08, a = 0.1 m, o = (0.037, −0.083, 0.024) m. The exact static solution gives the leading coefficient as k₀a approaches zero. It omits retardation across the body. For the first sphere the maximum difference from the [full radial expansion](RADIAL_PRECISION.md) is 3.287e-16 of peak at this size. Each input deforms an icosphere after three subdivisions. The comparison with the smooth ellipsoid therefore includes input faceting. Apply extrinsic x, y, z rotations in degrees. The εᵣ axes use (32, −23, 17) and μᵣ axes (−16, 31, 49) for triples. A single entry means isotropic.

| body | semiaxes / a | x,y,z deg | εᵣ principal | μᵣ principal | N₁,N₂,N₃ | integral error |
|---|---|---|---|---|---|---:|
| round | (1.0, 1.0, 1.0) | (0.0, 0.0, 0.0) | (2.25-0.08j) | (1.18-0.035j) | 0.333333, 0.333333, 0.333333 | 5.55e-17 |
| slant | (1.0, 0.79, 0.55) | (17.0, 37.0, -20.0) | (2.25-0.08j) | (1.18-0.035j) | 0.227818, 0.307099, 0.465083 | 5.55e-17 |
| blade | (1.0, 0.66, 0.16) | (-7.0, 49.0, 21.0) | (4.9-0.04j) | 1.0 | 0.0903537, 0.161556, 0.748091 | 3.33e-16 |
| tilted | (1.0, 0.81, 0.51) | (27.0, -16.0, 54.0) | ((1.4-0.02j), (2.1-0.06j), (3.4-0.12j)) | ((1.8-0.02j), (1.25-0.04j), (1.02-0.02j)) | 0.22068, 0.288924, 0.490396 | 5.55e-17 |
| long | (1.0, 0.35, 0.29) | (-16.0, 36.0, 77.0) | ((2.2-0.08j), (4.7-0.03j), (1.1-0.04j)) | 1.0 | 0.102525, 0.403691, 0.493783 | 2.22e-16 |
| ferrite | (1.0, 0.91, 0.38) | (53.0, 15.0, -4.0) | 1.0 | ((1.6-0.045j), (2.33-0.03j), (4.02-0.02j)) | 0.192726, 0.218355, 0.588919 | 1.11e-16 |

## Direct solves

Use one Cartesian grid, a fixed transmitter at 23° azimuth and 17° elevation, 168 receiver positions, and all four channels. Main and weak sets are divided 40 dB below peak. Exact numerical zeros at 1e−12 of peak or below are excluded from dB differences. A dash means no finite weak return. Give main first. ΔF is maximum complex error divided by peak. Depth uses 2V/S for surface area S divided by cell width. The [miss list](ellipsoid_misses.csv) has every signed error above 1 dB in magnitude.

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota. One native and BLAS thread in a low-priority process sharing the processor. NumPy 2.3.5, SciPy 1.17.0. Wall and CPU seconds include the complete solve. RSS is the high water mark for one shape and grid over all four methods at 18 and 30 cells, or one process per method at 48. Only the [normal input](INTERFACE.md) to the local mixture changes.

| body | grid | depth | normal | unknowns | wall s | CPU s | peak MiB | main % in 1 dB | worst dB | over 3 dB | ΔF |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round | 18 | 5.977 | closest | 22608 | 1.679 | 1.024 | 93.8 | 100.00 | 0.076155/– | 0/0 | 0.008206 |
| round | 18 | 5.977 | gradient | 22608 | 0.885 | 0.697 | 94.6 | 100.00 | 0.07482/– | 0/0 | 0.007954 |
| round | 18 | 5.977 | area | 22608 | 0.998 | 0.807 | 94.6 | 100.00 | 0.074923/– | 0/0 | 0.008222 |
| round | 18 | 5.977 | moment | 22608 | 0.992 | 0.788 | 94.7 | 100.00 | 0.074923/– | 0/0 | 0.008222 |
| slant | 18 | 4.917 | closest | 15468 | 1.946 | 1.508 | 89.0 | 98.35 | 2.1509/2.9397 | 0/0 | 0.01021 |
| slant | 18 | 4.917 | gradient | 15468 | 0.913 | 0.742 | 89.6 | 99.10 | 1.6113/2.3143 | 0/0 | 0.009034 |
| slant | 18 | 4.917 | area | 15468 | 2.265 | 1.030 | 89.6 | 98.35 | 2.0953/2.875 | 0/0 | 0.01027 |
| slant | 18 | 4.917 | moment | 15468 | 4.839 | 0.984 | 89.9 | 98.35 | 2.0953/2.8749 | 0/0 | 0.01027 |
| blade | 18 | 2.289 | closest | 3816 | 1.953 | 0.710 | 78.4 | 91.17 | 5.8047/18.461 | 8/4 | 0.05976 |
| blade | 18 | 2.289 | gradient | 3816 | 0.848 | 0.671 | 78.8 | 91.02 | 6.9991/19.565 | 6/4 | 0.05971 |
| blade | 18 | 2.289 | area | 3816 | 0.770 | 0.595 | 78.9 | 90.87 | 6.144/18.562 | 8/4 | 0.06307 |
| blade | 18 | 2.289 | moment | 3816 | 1.258 | 0.927 | 78.9 | 90.87 | 5.9429/18.319 | 8/4 | 0.06186 |
| tilted | 18 | 4.730 | closest | 14592 | 1.715 | 1.324 | 86.6 | 98.65 | 1.9945/4.0409 | 0/1 | 0.006991 |
| tilted | 18 | 4.730 | gradient | 14592 | 0.986 | 0.774 | 87.2 | 98.80 | 1.6629/3.1661 | 0/1 | 0.007693 |
| tilted | 18 | 4.730 | area | 14592 | 1.445 | 1.139 | 87.3 | 98.50 | 2.0199/4.0733 | 0/1 | 0.006995 |
| tilted | 18 | 4.730 | moment | 14592 | 5.127 | 1.106 | 87.4 | 98.50 | 2.0197/4.073 | 0/1 | 0.006995 |
| long | 18 | 2.871 | closest | 2814 | 1.201 | 0.649 | 75.3 | 99.85 | 1.2994/– | 0/0 | 0.008941 |
| long | 18 | 2.871 | gradient | 2814 | 0.900 | 0.571 | 76.1 | 100.00 | 0.47995/– | 0/0 | 0.006151 |
| long | 18 | 2.871 | area | 2814 | 0.568 | 0.446 | 76.1 | 99.85 | 1.3273/– | 0/0 | 0.009336 |
| long | 18 | 2.871 | moment | 2814 | 1.007 | 0.795 | 76.1 | 99.85 | 1.3267/– | 0/0 | 0.009325 |
| ferrite | 18 | 3.609 | closest | 9408 | 1.013 | 0.735 | 83.4 | 96.72 | 4.723/4.9869 | 2/1 | 0.02196 |
| ferrite | 18 | 3.609 | gradient | 9408 | 0.443 | 0.350 | 83.9 | 97.01 | 4.0522/3.866 | 2/1 | 0.01987 |
| ferrite | 18 | 3.609 | area | 9408 | 1.456 | 0.966 | 83.9 | 96.72 | 4.8151/5.1325 | 2/1 | 0.02221 |
| ferrite | 18 | 3.609 | moment | 9408 | 0.687 | 0.558 | 83.9 | 96.72 | 4.8132/5.1274 | 2/1 | 0.0222 |
| round | 30 | 9.961 | closest | 96768 | 7.212 | 5.319 | 156.4 | 100.00 | 0.075025/– | 0/0 | 0.008379 |
| round | 30 | 9.961 | gradient | 96768 | 5.196 | 3.945 | 156.6 | 100.00 | 0.074922/– | 0/0 | 0.008212 |
| round | 30 | 9.961 | area | 96768 | 14.514 | 4.930 | 156.9 | 100.00 | 0.074989/– | 0/0 | 0.008387 |
| round | 30 | 9.961 | moment | 96768 | 7.890 | 4.529 | 156.9 | 100.00 | 0.074989/– | 0/0 | 0.008387 |
| slant | 30 | 8.195 | closest | 64620 | 6.452 | 4.862 | 154.8 | 99.85 | 1.2324/1.8031 | 0/0 | 0.009545 |
| slant | 30 | 8.195 | gradient | 64620 | 11.822 | 4.294 | 155.6 | 100.00 | 0.95236/1.4112 | 0/0 | 0.008795 |
| slant | 30 | 8.195 | area | 64620 | 4.447 | 3.263 | 155.6 | 99.85 | 1.2339/1.8051 | 0/0 | 0.009547 |
| slant | 30 | 8.195 | moment | 64620 | 10.078 | 4.556 | 155.6 | 99.85 | 1.2339/1.8051 | 0/0 | 0.009547 |
| blade | 30 | 3.814 | closest | 14436 | 5.910 | 1.753 | 100.3 | 93.86 | 3.5982/14.024 | 1/3 | 0.04148 |
| blade | 30 | 3.814 | gradient | 14436 | 2.638 | 1.974 | 101.7 | 95.96 | 3.8562/14.67 | 2/2 | 0.03913 |
| blade | 30 | 3.814 | area | 14436 | 3.621 | 2.779 | 101.8 | 93.71 | 3.7011/14.354 | 2/3 | 0.04236 |
| blade | 30 | 3.814 | moment | 14436 | 8.889 | 3.339 | 101.8 | 93.71 | 3.6955/14.331 | 2/3 | 0.04226 |
| tilted | 30 | 7.884 | closest | 60924 | 15.186 | 3.931 | 148.0 | 99.70 | 1.234/2.5295 | 0/0 | 0.007516 |
| tilted | 30 | 7.884 | gradient | 60924 | 6.137 | 3.325 | 148.6 | 100.00 | 0.97712/1.8776 | 0/0 | 0.00808 |
| tilted | 30 | 7.884 | area | 60924 | 25.919 | 4.690 | 148.6 | 99.70 | 1.2225/2.5097 | 0/0 | 0.007555 |
| tilted | 30 | 7.884 | moment | 60924 | 19.653 | 5.337 | 148.6 | 99.70 | 1.2225/2.5096 | 0/0 | 0.007555 |
| long | 30 | 4.786 | closest | 10914 | 3.680 | 1.308 | 89.4 | 100.00 | 0.80383/– | 0/0 | 0.002604 |
| long | 30 | 4.786 | gradient | 10914 | 3.965 | 0.983 | 89.9 | 100.00 | 0.28114/– | 0/0 | 0.001205 |
| long | 30 | 4.786 | area | 10914 | 2.370 | 1.697 | 89.9 | 100.00 | 0.77685/– | 0/0 | 0.002472 |
| long | 30 | 4.786 | moment | 10914 | 2.771 | 1.667 | 90.1 | 100.00 | 0.7767/– | 0/0 | 0.002471 |
| ferrite | 30 | 6.016 | closest | 37848 | 3.727 | 2.332 | 122.9 | 97.16 | 3.0818/2.1937 | 1/0 | 0.01645 |
| ferrite | 30 | 6.016 | gradient | 37848 | 2.868 | 1.970 | 123.4 | 99.55 | 2.446/1.961 | 0/0 | 0.01483 |
| ferrite | 30 | 6.016 | area | 37848 | 6.631 | 3.102 | 123.5 | 97.16 | 3.1305/2.2721 | 2/0 | 0.01664 |
| ferrite | 30 | 6.016 | moment | 37848 | 8.631 | 3.951 | 123.5 | 97.16 | 3.1302/2.2714 | 1/0 | 0.01664 |
| slant | 48 | 13.113 | gradient | 248364 | 24.394 | 12.947 | 344.9 | 100.00 | 0.60598/0.86878 | 0/0 | 0.008722 |
| slant | 48 | 13.113 | area | 248364 | 40.765 | 12.138 | 343.1 | 100.00 | 0.77719/1.1353 | 0/0 | 0.009186 |
| slant | 48 | 13.113 | closest | 248364 | 24.877 | 10.354 | 343.1 | 100.00 | 0.77488/1.1317 | 0/0 | 0.009182 |
| blade | 48 | 6.103 | gradient | 52446 | 15.904 | 6.767 | 181.8 | 98.95 | 2.56/13.373 | 0/2 | 0.02759 |
| blade | 48 | 6.103 | area | 52446 | 30.187 | 9.666 | 181.3 | 98.80 | 2.4515/11.08 | 0/2 | 0.0299 |
| blade | 48 | 6.103 | closest | 52446 | 19.475 | 8.800 | 182.1 | 98.80 | 2.4371/10.99 | 0/2 | 0.02963 |
| tilted | 48 | 12.615 | gradient | 232800 | 42.372 | 15.308 | 337.4 | 100.00 | 0.60943/1.1228 | 0/0 | 0.008299 |
| tilted | 48 | 12.615 | area | 232800 | 47.208 | 14.204 | 337.8 | 100.00 | 0.74849/1.5497 | 0/0 | 0.007965 |
| tilted | 48 | 12.615 | closest | 232800 | 55.106 | 20.128 | 337.6 | 100.00 | 0.75315/1.5559 | 0/0 | 0.007953 |
| long | 48 | 7.657 | gradient | 40332 | 11.345 | 4.537 | 140.1 | 100.00 | 0.19881/– | 0/0 | 0.003842 |
| long | 48 | 7.657 | area | 40332 | 17.269 | 6.080 | 140.3 | 100.00 | 0.45056/– | 0/0 | 0.003036 |
| long | 48 | 7.657 | closest | 40332 | 6.389 | 3.911 | 140.9 | 100.00 | 0.44339/– | 0/0 | 0.002981 |
| ferrite | 48 | 9.625 | gradient | 142536 | 32.581 | 13.167 | 246.9 | 99.70 | 1.5256/1.5428 | 0/0 | 0.01236 |
| ferrite | 48 | 9.625 | area | 142536 | 45.820 | 13.889 | 244.9 | 99.55 | 2.0443/1.8095 | 0/0 | 0.01349 |
| ferrite | 48 | 9.625 | closest | 142536 | 62.277 | 11.618 | 245.8 | 99.55 | 2.0393/1.8032 | 0/0 | 0.01343 |
| round | 48 | 15.938 | gradient | 377520 | 107.614 | 23.644 | 428.6 | 100.00 | 0.074977/– | 0/0 | 0.008353 |
| round | 48 | 15.938 | area | 377520 | 102.294 | 23.356 | 429.7 | 100.00 | 0.07502/– | 0/0 | 0.008465 |
| round | 48 | 15.938 | closest | 377520 | 118.697 | 24.761 | 429.5 | 100.00 | 0.075124/– | 0/0 | 0.008462 |

## Recombine the same fields

Use the signed complex difference of the fine and coarse results. Extrapolate linearly in nominal cell width, with the production limit on correction size. If the maximum correction exceeds half the refined peak, retain the finer answer. These are offline calculations on the saved fields. Flags use the local complex difference divided by the larger computed magnitude, with the same 1 and 3 dB equivalent thresholds as [the volume comparison](ELECTRICAL.md). Count a miss as quiet if it exceeds 3 dB without that local flag. Count flags at all amplitudes.

| body | grids | normal | flags | fine worst dB | fine quiet | accepted | main % in 1 dB | projected worst dB | over 3 dB | projected quiet |
|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| round | 18+30 | closest | 28 | 0.075025/– | 0/0 | True | 100.00 | 0.077886/– | 0/0 | 0/0 |
| round | 18+30 | gradient | 0 | 0.074922/– | 0/0 | True | 100.00 | 0.075074/– | 0/0 | 0/0 |
| round | 18+30 | area | 0 | 0.074989/– | 0/0 | True | 100.00 | 0.076183/– | 0/0 | 0/0 |
| round | 18+30 | moment | 0 | 0.074989/– | 0/0 | True | 100.00 | 0.076182/– | 0/0 | 0/0 |
| slant | 18+30 | closest | 1 | 1.2324/1.8031 | 0/0 | True | 100.00 | 0.15306/0.21464 | 0/0 | 0/0 |
| slant | 18+30 | gradient | 0 | 0.95236/1.4112 | 0/0 | True | 100.00 | 0.090183/0.1322 | 0/0 | 0/0 |
| slant | 18+30 | area | 1 | 1.2339/1.8051 | 0/0 | True | 100.00 | 0.096511/0.11337 | 0/0 | 0/0 |
| slant | 18+30 | moment | 1 | 1.2339/1.8051 | 0/0 | True | 100.00 | 0.096585/0.1135 | 0/0 | 0/0 |
| blade | 18+30 | closest | 11 | 3.5982/14.024 | 0/0 | True | 100.00 | 0.68016/12.498 | 0/2 | 0/0 |
| blade | 18+30 | gradient | 11 | 3.8562/14.67 | 0/0 | True | 99.85 | 1.3086/3.1018 | 0/1 | 0/0 |
| blade | 18+30 | area | 26 | 3.7011/14.354 | 0/0 | True | 100.00 | 0.43056/5.1211 | 0/1 | 0/0 |
| blade | 18+30 | moment | 26 | 3.6955/14.331 | 0/0 | True | 100.00 | 0.24409/2.1999 | 0/0 | 0/0 |
| tilted | 18+30 | closest | 0 | 1.234/2.5295 | 0/0 | True | 100.00 | 0.1297/0.081886 | 0/0 | 0/0 |
| tilted | 18+30 | gradient | 0 | 0.97712/1.8776 | 0/0 | True | 100.00 | 0.16174/0.19681 | 0/0 | 0/0 |
| tilted | 18+30 | area | 0 | 1.2225/2.5097 | 0/0 | True | 100.00 | 0.12577/0.12262 | 0/0 | 0/0 |
| tilted | 18+30 | moment | 0 | 1.2225/2.5096 | 0/0 | True | 100.00 | 0.12556/0.12241 | 0/0 | 0/0 |
| long | 18+30 | closest | 0 | 0.80383/– | 0/0 | True | 100.00 | 0.12196/– | 0/0 | 0/0 |
| long | 18+30 | gradient | 0 | 0.28114/– | 0/0 | True | 100.00 | 0.12979/– | 0/0 | 0/0 |
| long | 18+30 | area | 0 | 0.77685/– | 0/0 | True | 100.00 | 0.11975/– | 0/0 | 0/0 |
| long | 18+30 | moment | 0 | 0.7767/– | 0/0 | True | 100.00 | 0.11896/– | 0/0 | 0/0 |
| ferrite | 18+30 | closest | 5 | 3.0818/2.1937 | 0/0 | True | 100.00 | 0.17695/0.05198 | 0/0 | 0/0 |
| ferrite | 18+30 | gradient | 5 | 2.446/1.961 | 0/0 | True | 100.00 | 0.52649/0.37837 | 0/0 | 0/0 |
| ferrite | 18+30 | area | 6 | 3.1305/2.2721 | 0/0 | True | 100.00 | 0.2049/0.049267 | 0/0 | 0/0 |
| ferrite | 18+30 | moment | 6 | 3.1302/2.2714 | 0/0 | True | 100.00 | 0.19916/0.043893 | 0/0 | 0/0 |
| round | 30+48 | gradient | 1 | 0.074977/– | 0/0 | True | 100.00 | 0.075068/– | 0/0 | 0/0 |
| round | 30+48 | area | 1 | 0.07502/– | 0/0 | True | 100.00 | 0.075071/– | 0/0 | 0/0 |
| round | 30+48 | closest | 28 | 0.075124/– | 0/0 | True | 100.00 | 0.075368/– | 0/0 | 0/0 |
| slant | 30+48 | gradient | 0 | 0.60598/0.86878 | 0/0 | True | 100.00 | 0.085993/0.11108 | 0/0 | 0/0 |
| slant | 30+48 | area | 0 | 0.77719/1.1353 | 0/0 | True | 100.00 | 0.090073/0.099918 | 0/0 | 0/0 |
| slant | 30+48 | closest | 0 | 0.77488/1.1317 | 0/0 | True | 100.00 | 0.094595/0.10673 | 0/0 | 0/0 |
| blade | 30+48 | gradient | 5 | 2.56/13.373 | 0/0 | True | 100.00 | 0.22519/1.3384 | 0/0 | 0/0 |
| blade | 30+48 | area | 6 | 2.4515/11.08 | 0/0 | True | 100.00 | 0.13819/0.65922 | 0/0 | 0/0 |
| blade | 30+48 | closest | 6 | 2.4371/10.99 | 0/0 | True | 100.00 | 0.21218/1.1496 | 0/0 | 0/0 |
| tilted | 30+48 | gradient | 0 | 0.60943/1.1228 | 0/0 | True | 100.00 | 0.12088/0.16379 | 0/0 | 0/0 |
| tilted | 30+48 | area | 0 | 0.74849/1.5497 | 0/0 | True | 100.00 | 0.10208/0.11964 | 0/0 | 0/0 |
| tilted | 30+48 | closest | 0 | 0.75315/1.5559 | 0/0 | True | 100.00 | 0.11066/0.13757 | 0/0 | 0/0 |
| long | 30+48 | gradient | 0 | 0.19881/– | 0/0 | True | 100.00 | 0.11691/– | 0/0 | 0/0 |
| long | 30+48 | area | 0 | 0.45056/– | 0/0 | True | 100.00 | 0.12179/– | 0/0 | 0/0 |
| long | 30+48 | closest | 0 | 0.44339/– | 0/0 | True | 100.00 | 0.19234/– | 0/0 | 0/0 |
| ferrite | 30+48 | gradient | 1 | 1.5256/1.5428 | 0/0 | True | 100.00 | 0.19678/0.047312 | 0/0 | 0/0 |
| ferrite | 30+48 | area | 3 | 2.0443/1.8095 | 0/0 | True | 100.00 | 0.1194/0.066131 | 0/0 | 0/0 |
| ferrite | 30+48 | closest | 3 | 2.0393/1.8032 | 0/0 | True | 100.00 | 0.092704/0.1158 | 0/0 | 0/0 |

The thin blade is particularly sensitive. Even at the larger grid a good main-return error can coincide with a much larger error below the floor. This study tests a resolution rule. Keep the direct fields and local flags when extrapolating.

## Repeat from the tool directory

Prepare `scratch/base` and `scratch/section.so` with the [interface experiment](INTERFACE.md).

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$PWD/scratch/base:$PWD"
for n in 18 30; do
  for k in round slant blade tilted long ferrite; do
    nice -n 19 python -P -m checks.ellipsoid "$k" "$n" all || exit
  done
done >results/ellipsoid_pilot.jsonl
for k in slant blade tilted long ferrite round; do
  for m in gradient area closest; do
    nice -n 19 python -P -m checks.ellipsoid "$k" 48 "$m" || exit
  done
done >results/ellipsoid_scale.jsonl
python -m checks.ellipsoid_report --scale
```
