# Four-sphere instrument carrier

This benchmark isolates coupling in three dimensions. The four spheres are disjoint with vacuum gaps and no supports. Their centers and radii in inches are in `cluster.py`. Surface impedance divided by free-space impedance is either zero or 0.35 on **all** spheres. This is a mathematical impedance boundary. It does not validate a coating material, a thin plate or a connection between components.

Run in a separate Python 3.12 environment with NumPy 2.4.6, SciPy 1.15.3 and treams 0.4.7. A newer SciPy can break the special-function bindings in this treams release. Use one BLAS thread to reproduce the timing setup.

```sh
python cluster.py
python coarse.py
```

The reference combines analytic single-sphere multipoles with translation operators from treams. With outgoing waves proportional to exp(ikr), the tangential electric field equals the normalized impedance times the outward normal crossed with normalized H. Applying that relation mode by mode gives the diagonal T matrix. The balanced dense solve includes every return path between the spheres. No ray cutoffs or mesh approximations are used. The only spatial discretization is the maximum angular degree of each series.

The far field is evaluated at kr = 30 million about each center with its translation applied analytically. Co-polar entries are projected on the same Cartesian axes for transmission and reception. The program conjugates them for the positive time convention and multiplies by sqrt(4π), so 20 log10 of the magnitude is RCS in dBsm. Range and angular maps are checked against the closed backscatter sum through degree 40 on each isolated sphere, including the exact double phase of the offset. This shares the mode coefficients. Independent checks are passivity of each mode, cross-polar reciprocity and a direct boundary residual from the total field at 35 surface points per sphere for both polarizations at 0 degrees. The residual is sampled, not a uniform error bound. Compare degree limits (10,8,8,8) and (13,11,11,11) at every look.

Each of `cluster.npz` and `cluster_z.npz` contains arrays indexed by frequency in GHz, VV then HH, and azimuth from +x toward +y in degrees. Keys are the included spheres in ascending order. Zero denotes the central sphere. The extra key `two` retains isolated scattering and one intersphere hop. The key `three` adds two-hop paths. The key `bistar` keeps all returns that use only body-to-pod or pod-to-body links. It removes direct pod-to-pod links. The prefix `lo_` selects lower order. Compare these at common looks because errors expressed in dB can cancel.

The independent coarse sweep uses a fresh process per choice of degree. One matrix costs 16 N² bytes with N equal to the sum of 2L(L+2) over spheres. The process also holds translation tables with padded orders, factors, incident vectors, radiation maps and libraries. Time and peak RSS in a summary row cover all six material-frequency cases for those degrees, repeated for readability. The reference and sweep run separately. The sweep evaluates signed coarse minus fine errors at elevation zero and measures depth below the fine peak for that frequency, material and polarization.
