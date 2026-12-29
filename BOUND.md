# A check on the absolute field of a weak dielectric

This check applies to a homogeneous, isotropic nonmagnetic inclusion in air. No conductor, no surface impedance. It does not assume GHOST solves its discrete system correctly. Let the relative permittivity be 1 + χ. Use unit incident electric amplitude, outgoing exp(−ikr) and far amplitude f in meters, so σ = 4π |f|². All projections below are on unit transverse vectors in a common laboratory basis.

For contrast polarization inside volume D, the Maxwell volume equation is E = Ei + χ T E, with T the restriction to D of convolution by (k²I + Hessian) exp(−ikr)/(4πr) after extension by zero. This includes the distributional self term. At k = 0 the Fourier multiplier is the negative longitudinal projector, so the L² norm is at most one. Subtract this static part. The remaining kernel is locally integrable. With x = kr the transverse and radial eigenvalues, multiplied by 4πr³, are

    exp(−ix) x² − g(x),    2 g(x)
    g(x) = exp(−ix)(1 + ix) − 1.

Integrating g'(x) = x exp(−ix) bounds |g| by x²/2. The tensor is diagonal in a real orthonormal frame, so its norm is bounded by 3k²/(8πr). For a given volume V the integral of 1/r about a point is at most that over a centered equal-volume ball of radius R = (3V/4π)^(1/3), hence at most 2πR². The same bound holds on both kernel axes. The Schur test gives

    ||T|| ≤ C = 1 + 3(kR)²/4.

If u = |χ| C < 1, then ||E − Ei||₂ ≤ √V u/(1−u). The far-field integral has transverse projection of norm one and a unit magnitude phase. By Cauchy-Schwarz, any co-polarized amplitude is in the disk

    |f − f1| ≤ k² V |χ| u / (4π (1−u))
    f1 = k² χ/(4π) integral_D exp(2ik d·r) dV

where d points to the radar. For cross polarization the first variation vanishes. For these mirror-symmetric bodies the exact monostatic cross channel in the incidence basis vanishes by symmetry. This does not establish that GHOST outputs it.

Compute V by summing frusta. Integrate the exponential over each disk analytically using J1 and along each straight generator by Gauss quadrature. The bound concerns truncation of the scattering series. Numerical evaluation of its center uses floating point, not interval arithmetic. The controls compare sphere and cone transforms, and the 3-D dipole calculation independently includes multiple scattering. For the short profiles used here, doubling the 16-point order changes the centers negligibly. The 1-degree sampled peak in bound.txt is a discrete reference peak. Ratios with a single requested aspect use that aspect's magnitude.

The check is one-sided. A field outside this disk by more than integration and rounding error is inconsistent with Maxwell's equations for these inputs. Inside the disk it can still be wrong. No claim about perfectly conducting, strongly scattering or magnetic bodies follows. The review thresholds remain those of PLAN.md.
