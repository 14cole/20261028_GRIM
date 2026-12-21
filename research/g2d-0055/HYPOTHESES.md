# G2D-0055 · Opus · Initial hypotheses

Written after reading the production compressed/dense solver source at `9031e3af` and **before** opening the
architecture history, 0041, 0043, 0050 or 0054, or running any timing. Not edited afterwards. Changes of mind are
recorded in `DECISION.md`.

What the source does today (compressed path): near leaf blocks are exact; each far interaction list is sampled by
pivoted-QR cross approximation at 1e-12; a *second*, unrelated compression (randomized range finding through
products with the H-matrix) then builds a weakly admissible HODLR inverse at 1e-8 to 1e-10; solves refine against
the retained operator. Angles are already reduced to an independent incident basis.

| # | Architecture | Mechanism | What would disprove it |
|---|---|---|---|
| H1 | Proxy-boundary recursive skeletonization, built directly from coefficients | A cluster's interaction with everything outside a small circle factors through potentials on that circle. Row/column skeletons then need only *single* panel integrals against proxy points plus true coefficients for nearby panels. One nested pass gives both a forward operator and a direct inverse, so far lists are never sampled and the range finder never runs. | (a) exact near coefficients already dominate assembly; (b) skeleton rank at 1e-12 with real coefficients exceeds about twice the SVD rank, or coefficient noise (documented near 3e-13) stops the ID from reaching 1e-12; (c) far assembly + inverse build are together under half of total wall. |
| H2 | One basis for both polarizations and all densities | S, K', D, W for one wavenumber span the same exterior potential space, so proxy skeletons depend on geometry and k only. TE and TM can share bases. | Joint TE+TM skeletons are materially larger than separate ones, or pair sharing already removes the kernel cost. |
| H3 | Low-accuracy inverse + block Krylov on the independent incident basis | The inverse is only a preconditioner. A 1e-3 to 1e-5 (possibly complex64) factor costs less, and only the independent incident columns iterate. | Factorization is a small share of wall, or iterations times block products exceed the saving. |
| H4 | High-order collocation (Nyström) discretization replacing Galerkin double integrals | Far coefficients become pointwise kernel values and near ones single integrals; fewer unknowns at equal physical accuracy. | Junction, sheet, graded-corner coverage cannot be matched; no same-mesh comparison exists by construction. |
| H5 | Fast multipole products with no stored far field | Setup is near field only. Many angles collapse to the independent basis. | Coefficients (table interpolation, Gauss order) must be reproduced to 1e-12; far storage is not limiting at admitted sizes. |

Prior ranking: H1+H2 > H3 > H4 > H5. The decisive unknown for all but H4 is the share of wall spent on
**exact near coefficients**, because every same-discretization architecture must pay it. If that share is s, no
such architecture can beat 1/s.
