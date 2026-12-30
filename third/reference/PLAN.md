# Independent references for UPD-264

Freeze before any comparison. No solver calls or quantities extracted from GHOST. Units are free-space wavelengths. Angles from the normal, positive time, polarization order VV and HH, range-normalized amplitudes with RCS = 4π |f|². GHOST target is the submitted tip 0d8c82042370d2dd04815b8040811fb09d57171b. Production error greater than 3 dB on a resolved look is a failure, reported separately within 20, 30 and 40 dB of the peak of that channel. Exact zeros get complex peak errors only. Test a 1% complex peak fault on a weak return and require it to trip 3 dB. Do not infer accuracy of an infinite-skin extraction from a change in finite plate size.

## Mirror

Use exact image symmetry on PEC to complete bare metal, homogeneous material or PEC-core material hemispheres to spheres. Solve radial transmission for both vector wave families with regular and singular spherical Bessel waves. For positive time, use outgoing spherical Hankel of the second kind. Combine bistatic sphere amplitudes for the two incident plane waves by reflection parity. This is the analytic curved target. A polygonal meridian is its approximation and needs its own resolution check.

Cases: outer radius 0.02, 0.05, 0.10, 0.15, 0.25, 0.5, 1, 1.5, 2, 4 wavelengths, bare or with core 0, 0.5 or 0.9 of outer radius. Coatings with (ε, μ) = (3.1−0.09i, 1), (4−0.4i, 1.2−0.3i), (8−0.5i, 1.5−0.8i) or (4,1). Normal to grazing by 1 degree and any additional cases from the parent plan. Require series changes below 0.01 dB and 0.1% local complex on scored points. Report poorly resolved points separately. Controls: PEC and homogeneous dielectric/magnetic Rayleigh limits at 0.001 wavelengths with <0.1% of channel peak complex discrepancy, lossless energy equality per mode, air shell equals smaller bare sphere, vanishing thickness approaches bare conductor. Independently solve selected matching problems with high precision or first-order radial integration to check coefficients.

## Weak plug in a uniform coating

For a circular cylinder of infinitesimal contrast embedded in a uniform grounded slab, evaluate the derivative of the scattered amplitude by reciprocity with the two background fields. Evaluate the lateral aperture analytically and integrate in depth. Compare with numerical quadrature and with the laterally uniform slab's reflection derivative at normal incidence and at least an oblique check. Use a lossless thin layer, a low-loss layer, and a lossy magnetic layer. Check doubling quadrature within 0.01 dB and 0.1% local complex. The reference holds for the derivative at zero contrast only. The parent must vary contrast and show convergence before a comparison against nonzero contrast can support a claim. Widths, heights and look lists in the parent plan take precedence.

## Additional check on the guided-wave hypothesis

Before testing the plug implementation, add a TM dispersion check on (ε, μ) = (8−0.05i, 1) and (3−0.03i, 1). Pick a lossless thickness such that the lowest TM wave has effective index 1.5. Repeat with loss included and solve the complex dispersion equation. Cross-check the boundary determinant with direct numerical integration of the vertical fields. Require agreement to 1e−7 relative or lower. This identifies candidate thicknesses and phases for the plate stress test. It cannot quantify extraction error on its own.

Plug controls use radius 0.12 wavelength, slab thickness 0.02 wavelength with (ε, μ) = (3−0.03i, 1) and Δε = 0.003 or half. Add low-loss, high-index and magnetic variants. Rerun the z integral with twice as many nodes, and check a small cap against the static mirror limit. The slot tests require the outer surface at zero as phase origin.
