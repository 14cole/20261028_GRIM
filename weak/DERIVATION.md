# Two independent PEC references

Everything uses meters, exp(+i omega t), incident phase +ik d.x and the same sign in far projections. Compare magnitudes of the complex outputs before any logarithm.

## 2D polygons

For a clockwise contour with outward normal, use G = −i H0^(2)(kr)/4. For HH impose zero total scalar field, representing the scattered wave as an outgoing double layer. For VV impose zero total normal derivative with a single layer. Exterior traces are (I/2 + K) and (−I/2 + K'), where K integrates dG/dn_y and K' uses dG/dn_x. Both kernels vanish on each straight side, unlike the hypersingular and log kernels needed in a combined representation. Integrate other sides by graded Gauss–Legendre Nyström quadrature. A plane wave in the radiation integral has the same source-normal factor +ik n.d for the double layer. The Hankel asymptote gives sqrt(width) = |integral| / (2 sqrt(k)). Interior representation resonances are possible, so repeat at higher order and deeper grading. Check the same layer equations on a circle against its separated Fourier series with coefficients −J_m/H_m (HH) or −J'_m/H'_m (VV). Backscatter adds with (−1)^m.

## Round PEC disks

Flat disks have a hard edge and an exact edge-on VV null. Use the transverse Fourier transform of the free-space electric sheet operator in the plane of the disk. In units of the free-space impedance the longitudinal and transverse symbols are respectively u/2 and 1/(2u), u = sqrt(1−(x/h)^2), x = transverse wavenumber times radius a, h = ka. Choose negative imaginary u for x > h. These follow by matching tangential E and the jump of H for two outgoing plane waves. Solve for the current times free-space impedance by Galerkin testing.

For azimuth m and local combinations Jr ± i Jphi the Cartesian circular components have orders m ± 1. With p = |m ± 1|, t = radius/a, use radial functions

    t^p (1−t²)^(−1/2) P_n^(−1/2,p)(2t²−1) / P_n^(−1/2,p)(1).

The radial Bessel integral with measure t dt is (−1)^n j_(p+2n)(x), with j a spherical Bessel function. This follows by inserting the power series for J_p and integrating each term with Jacobi orthogonality or Rodrigues' formula. Including the angular transform gives a phase (−i)^(p+2n) and a factor 2πa². Strip the common phase. Half the sum gives longitudinal R and half the difference divided by i gives transverse T. Eliminate one coefficient so all coefficients sum to zero. The radial current then vanishes like sqrt(1−t²) at the edge and the tangential current retains its inverse square root. The Bessel recurrence j_l + j_(l+2) = (2l+3)j_(l+1)/x gives a finite transform for L = xR.

After canceling 2πa² in Parseval, assemble

    1/2 ∫ [ (u/x) L*L + (x/u) T*T ] dx.

Subtract the large-x weights −i/h and ih respectively inside this expression. Integrate these two terms exactly using ∫ j_l j_q dx = π δ_lq / (2(2l+1)) for l and q of the same parity over [0, infinity). Integrate the remainder using x=h sin(t) below h and x=sqrt(h²+s²) above h. Its tail decays as x^−4. Sweep m ≥ 0 with multiplicity two except at m=0. Excite with the conjugated transform at h sin(theta) times cos(theta) for VV and unity for HH. Backscatter samples the opposite transverse vector, giving (−1)^(m+1). The radiating factor is −ik a²/2, including the angular integral. Here the output is the far-field length (multiply magnitude by sqrt(4π) for sqrt(RCS)). At broadside the electrostatic disk polarizability 16a³/3 predicts magnitude 4ka·ka·a/(3π) in the small-disk limit. The latter polarizability follows from the conducting oblate spheroid volume divided by its in-plane depolarization factor πc/(4a) as c tends to zero.
