# Plan: discretizations and certificates other than panel Galerkin

Question: is there a method that would serve GHOST's 2-D problem better than Galerkin boundary elements on
straight panels (orders 1 to 3), in accuracy per unit cost, in robustness at corners / narrow gaps / resonant
slots, or in giving an error indicator that is not a difference between two meshes?

Already tested in `../../claude-2026-11-29/discretization-study` (not repeated): high-order Nyström for the
coated conductor (plain solve: stop; resonance repair: research only), finite elements with a PML (stop),
corner grading of the Galerkin input (pursue, restricted).

New experiments, all against the references already built (same metric: max over 180 monostatic angles of
|F - F_ref| / max |F_ref|, both polarizations), cost charged as wall time and peak RSS on this host:

1. **Least-squares Trefftz with corner-clustered sources ("lightning" method of fundamental solutions).** No mesh,
   no singular integrals; the boundary residual on held-out points is an error indicator independent of any
   mesh pair. Conductors first (notch, twin at 4.4 GHz where both enriched Galerkin routes published wrong),
   then a dielectric body, then a coated conductor if the first two work.
2. **Second-kind combined-field Nyström** (Dirichlet polarization) on corner-graded Gauss panels, to see what a
   resonance-free high-order collocation method costs on the same bodies.
3. **Certificates on the shipping solver's own output that do not use a second mesh**: optical theorem (energy
   balance) on lossless bodies and bistatic reciprocity. Question: do they flag the cases where the mesh-pair
   decision published a wrong field?
4. Whatever the first three suggest (for example the Trefftz residual as a certificate for a Galerkin field).

Literature-only (stated as such, not tested here): collocation boundary elements, singular-function enrichment,
recursively compressed inverse preconditioning (RCIP), quadrature by expansion, volume and time-domain methods.

A method is "better" only if on at least two bodies it reaches 1e-4 in both polarizations at lower complete-job
cost than shipping Galerkin reaches it, and its own error indicator would have refused every field outside
target. One body, one polarization, or an indicator that passes a wrong field is reported as such.

Host: Linux container, 4 cores, about 15 GiB. Windows and a physical 32 GB desktop untested.
