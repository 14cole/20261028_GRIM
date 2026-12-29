# Item 3 preregistration

At 10 GHz compare the exact conical local scattering matrix (same signed axial wave number in and out, reversed transverse wave vector) to its broadside value at 10 cos(tilt) GHz. Evaluate the repository sampler with exact support at every requested point, so there is no interpolation or clipping confound. Do not claim that an infinite translationally invariant solver gives a finite line's true monostatic field away from broadside. No end or curvature model in this comparison.

Use reference.py constants, both magnetic lossy absorber and resin, nondispersive. Sample 0 through 75 degrees every 5 degrees. Two classes follow.

* PEC circular edge surrogate, 5 mm outer radius, 1 and 2 mm layers. Compare the complete coated cylinder and also its difference from bare metal at the same outer radius. Use orders 12/20/32.
* Infinite flat PEC skin containing a rectangular groove with flush material fill, 1, 3, 6 or 12 mm wide, 2 mm deep. Cut angles 30, 60 and 90 degrees above the skin. Compare the groove minus intact plane. Use 40/80/160 aperture modes plus constant. Repeat selected worst cases at 320. 

Flag absolute co-polar errors over 3 dB, referenced individually to each co-polar peak over tilt and cut angle of a fixed geometry and material. Require last refinement below 0.1 dB there to make a numerical claim. Record both signed dB and absolute complex error relative to peak field. Report cross-polar field compared to the largest co-polar field. Test zero tilt, bare PEC, invisible coating, shrinking groove limit, lossless energy, and mode or quadrature refinement. Inject missing interface coupling terms at fixed q and check detection. No acceptance limit on the cross channels, whose approximate values vanish. A ring and the full Assembly field require separate checks.

During standalone reference validation the lossless flux check detected opposite signs in the diagonal sine and cosine overlap integrals. The correction is committed before invoking the GHOST sampler. No cases or limits changed.
At 65 degrees removing coupling changed cylinder TM by only 0.867 dB. The fault check reports both co-polar channels, using the original 3 dB limit.

## Supplemental ring case

Use independent cylindrical mode matching in ring.py on a circumferential groove around an infinite PEC cylinder at broadside to its axis. Compare with the lit half-circle integral, with both conical and frequency-scaled coefficients. Radii 12, 30, 60 and 120 mm, 6 mm width, 2 mm depth, same two fills. This is a standalone reference and integral, with no use of GHOST's round solver. Sample entire lit circumference including local tilts above 75 degrees. Refine aperture modes 10/20/40, azimuthal cutoff, and quadrature. Keep the same 3 dB and 0.1 dB rules. Reference peak across radii for each material and global polarization. Check large radius against the flat groove saddle limit. Full ring discrepancy includes finite curvature and shadowing.

Additional ring validation with no change in acceptance rules. In air take a very shallow recess on a 12 mm cylinder, width 6 mm. Compare against the first shape derivative of the exact PEC cylinder scattering coefficient, whose zero axial Fourier component depends only on the integrated recession.

Supplemental implementation check. Replay the 12 mm radius absorber ring through GHOST expand_perimeter with 128, 256, 512 straight chords and 20, 40, 80 groove modes respectively. Give the sampler broadside nodes at every chord's exact reduced frequency. Same limits and references.

For the worst local samples, challenge the reduced cylindrical admittance with a direct six-unknown mode system and challenge the real-space air kernel with contour-integrated plane waves retaining the same cavity traces. Double the mode count on the smallest absorber ring. These are supplemental checks, with no change in limits.
