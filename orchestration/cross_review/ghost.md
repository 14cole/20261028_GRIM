# GHOST: what to look at

Read [the rules](README.md) first.

**Files:** `tools/GHOST/ghost_backend/{twod,fmm,bor,compressed,linalg,execution,validation,runs,ui}`
**Guide:** `tools/GHOST/README.md`, `NUMERICAL_METHODS.md` and `RUN_PROFILES.md`
**Tests:** `tools/GHOST/tests`; the studies behind the changes are in `tools/GHOST/studies`
**Updates:** UPD-008 (a study), 018, 029, 032, 047, 064, 069, 071, 074, 082, 083, 087, 091, 092, 094

GHOST solves 2-D cross-sections and bodies of revolution (BoR) with integral equations.

## What has to be right

1. **A result that is given is right,** within the error that GHOST states. A body that it can't solve is refused with a clear message. A wrong number without a message is the worst case.
2. **Every way of solving gives the same field:** Dense, Compressed, the fast multipole method (FMM) that Automatic takes from 6,000 unknowns, one or several processes, a sweep or a single frequency.
3. **The two formulas for bodies that used to be refused:** the `core` potential for metal with an absorbing coating all around, and the reversed potential for radomes and layered bodies. Can one of them give a wrong field with a condition number below the limit of 1e6? The guide holds a proof for each of them. Check these too.
4. **The finer mesh at sharp corners,** at free ends of sheets and where the impedance changes, for each kind of element.
5. **Dense without its second solve:** the bound on the error is 1e-9.
6. **Bodies of revolution with flat faces:** terms between two elements in one plane are set to zero, and small ones are judged by the usual size of such a term.
7. **The exact formulas in `validation`,** because the tests lean on them.
8. **Compiled libraries:** built from the sources in the repository, and safe when they are missing or damaged. Forecasts of memory and time. Cancel.

## How it has been checked so far

- Round layered bodies against exact series: my own, and `mpmath` with 60 digits.
- Metal polygons against another integral equation that I wrote for this. Other shapes against finer meshes with cubic elements.
- The FMM against Dense on random bodies, and against exact series up to 40,100 unknowns.
- Bodies of revolution against laws that every right solution obeys, such as duality and Weston's theorem.
- All libraries built again from their sources, byte for byte the same.

## Least covered, so good places to start

- **Another established 2-D or BoR program,** or published results for bodies with corners.
- **Thin sheets** (resistive, open, several, crossing or touching a body), above all with the FMM. My random bodies had few of them.
- Conservation of energy and reciprocity in bistatic runs, for every kind of material and every way of solving.
- Materials at the edge: loss close to zero, large permeability, permittivity near zero or with a negative real part, very thin layers.
- Long sweeps, and frequencies right beside resonances.
- Coated discs and cones with sharp rims. Until UPD-074 many of them got no result. The new results were held against laws, not against another solver.

## Known, not a fault

- Coated metal that has a surface impedance and several nested layers can still be refused, and so can bodies right beside a sharp resonance.
- Thin layers with a magnetic contrast are left to the other solvers, so the FMM doesn't take them.
- The Line Expansion page is hidden. Its calculation is used by the Assembly tab and by the PO solver.
