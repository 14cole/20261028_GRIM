# Repeatability of the regrouped cubic pentagon

Run three independent interpreter processes in sequence on the same hosted Ubuntu 24.04 VM. Use shipping 5d39208, the 500 GHz pentagon, the final cubic mesh of the finer controller family (6,693 panels, 20,079 unknowns), 6 GiB, 180 angles, both polarizations and exactly 30 degrees of ordering rotation. Abort a trial after 28 minutes and report every outcome, including construction errors, timeouts and numerical refusals. Only checkout and pip package installation are shared. The full solver process starts fresh each time.

Measure coordinates, permutation, sampled values, near and far factors, recursive inverse LU factors and condition probe inputs/residuals via digests of in-memory arrays. Look for the first differing stage in execution order. Distinguish variation in an internal intermediate from an actual switch between success and failure. A difference that correlates with success takes further controlled intervention to attribute causation. Reproducible results on this runner do not explain why two full controller runs on Claude's host disagreed.

Source and benchmark reference come from the solver tree 5d39208 and Claude's certified-retry study at b25a308. The archived 13 GiB same-mesh Dense reference has SHA-256 c9b2a4e1d6f47deee9ded53acc6e4446d89c44f04776132428f4f2d8e51ed93a. For any successful solve report max over angles of the complex amplitude error divided by that polarization's reference peak, both polarizations separately.

The fixture isolates the final P3 solve. It does not replay the earlier adaptive meshes, their memory history or the complete certification comparison. Nothing here changes a production file.
