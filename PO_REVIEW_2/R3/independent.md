# Independent grazing check

Written before reading the other trial. This is a limiting case, with a sharp condition on where it applies.

Take the difference between the complex monostatic amplitudes of a PEC body with a zero-thickness PEC screen and that body alone. The entire screen lies in z = 0. The bare body and the medium are invariant under reflection across that plane. The planform may be finite and swept. Use the waterline convention, H horizontal, V in the vertical plane. Hold azimuth and frequency fixed. Write s = sin(elevation).

At s = 0 the incident V electric field is normal to the plane. Reflection makes the incident field its negative as a polar vector. By linearity and uniqueness, the bare-body total electric field has zero tangential component everywhere on the exposed part of the plane. It already satisfies the screen boundary condition. The screen adds exactly zero field, including through the root, for this illumination. No locality or high-frequency assumption is needed.

The reciprocal receive problem has the same zero. The two-polarization perturbation therefore has a V transmit zero and a V receive zero. Equivalently the co-polar difference is even under reflection and vanishes at zero. Smooth directional dependence of scattering by a bounded object gives

    ΔF_VV(s) = s² C(azimuth, frequency) + O(s⁴).

It is the complex **increment** that has the double zero. The level of the complete object generally has neither a zero nor this slope. No corresponding HH zero follows.

A diagnostic trial for strictly planar symmetric screens is to extrapolate the complex increment from two small nonzero elevations as a polynomial in s² through the origin. Test at intervening angles on a held-out planform. This uses no thickness, strip width or edge classification. It does not determine C, and accurate angular behavior alone cannot fix a biased coefficient. Even when the screen argument applies, multiplying the complete return by an angular factor would suppress the bare body incorrectly.

At finite thickness the symmetry still enforces evenness, but the change at zero is unknown. The leading constant can be nonzero. The public Round 1 wing mesh has two faces separated by a positive distance. Treating that mesh as a screen requires an independent check. Check the trial against the existing finite-wing data without fitting any angles to their answers. A failure there disqualifies this extrapolation as a general remedy for those meshes.
