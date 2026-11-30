# Direct pulse and midpoint collocation on the supplied polygon

**The ordinary closed-PEC cases show a real speed opportunity, especially at loose accuracy. An exact-frequency square provides a decisive counterexample to this particular pulse formulation as a production replacement.** Its TE field was 54.49% of peak wrong after its numerical checks accepted it. All results cover both polarizations and 180 separate monostatic directions. The rows below compare against production on the same literal edges.

## Formulation

One unknown is constant along each straight source panel. Each equation is enforced at the receiving panel midpoint. The limited input reader consumes one closed, perfectly conducting outline in meters. GHOST's material, impedance, open-sheet, general editing and certification facilities are outside this candidate. Both channels reuse the source single- and double-layer assembly. The exterior medium uses the outgoing Hankel function of the second kind with positive-time phasors. For clockwise submitted polygons the code reverses the loop to use outward normals. With the scalar Green function −iH₀⁽²⁾/4, the polarization equations are (I/2 − K)u = u_inc for TE and kS v = u_inc for TM. The unknowns represent the total field trace and a scaled normal-derivative trace, respectively. We project each constant density into the physical direction with the exact integral of the plane-wave far-field phase along that panel, including its orientation.

At far target-panel pairs we integrated the source with six Gauss points. For the self panel and neighbors within 1.1 source-panel lengths, we split at the closest point and applied 24 Gauss points with a fourth-power distance substitution on each side. The normal offset of the midpoint on its own straight panel vanishes exactly. Both systems use dense double-complex LU, a 1-norm condition estimate, batched right-hand sides and a residual for each requested angle. On a straight closed loop either P0 pulses or continuous P1 nodal traces contribute about one scalar unknown per panel. Matching accuracy can require considerably different numbers of panels.

## Ordinary cases

The square is the unmodified shipping `type2_pec.geo`, 0.1 m on a side. The second specimen is the six-edge reentrant L in this audit, spanning 0.08 m in both directions. The mesh study used 8–128 pulses on each literal edge, either evenly spaced or symmetrically compressed toward both endpoints using a quadratic map. A follow-up extended the 5 GHz square and 15 GHz L to 256 per edge. No symmetry reductions or phase fits were used.

The research selector independently started at 8 **graded** panels per edge and doubled through 128. It permitted a result when the max complex change between successive meshes was ≤1% in both channels, both condition estimates were ≤10⁶, and every relative algebraic residual was ≤10⁻⁸. This is an experimental change test. For external scoring we compared the final physical field to finer references using max complex error divided by reference channel peak. For the L the reference is corner-corrected high-order Nyström cross-checked against a refined shipping Galerkin calculation. For the square we used two shipping P3 refinements on the exact same contour. Their largest difference was 3.85e−5 of peak at 5 GHz. The L references differed by at most 1.79e−5. These are observed spreads.

| Case | Shipping/pulse unknowns per polarization | Worst field error, shipping / pulse | Fresh Python process seconds, shipping / pulse | Peak process MiB, shipping / pulse |
|---|---:|---:|---:|---:|
| Square, 1 GHz | 68 / 128 | 0.0452% / 0.168% | 1.18 / 0.44 | 106.7 / 57.9 |
| Square, 5 GHz | 220 / 256 | 0.0270% / 0.195% | 1.42 / 0.59 | 112.8 / 65.9 |
| Reentrant L, 5 GHz | 186 / 384 | 0.0552% / 0.208% | 1.40 / 0.78 | 111.9 / 74.3 |

Wall and memory are medians of three fresh processes in alternating order, one CPU thread each. Both polarizations and every tested mesh are charged even for a refusal. Both paths read a literal geometry and save the complex angle fields. Production Standard Automatic also performs its full native setup, quality and refinement policies and exports a public GRIM file. Research uses its narrower PEC reader, simpler decision and NPZ exports. The geometry-to-output medians with interpreter startup excluded were 0.575/0.061 s, 0.903/0.213 s and 0.818/0.347 s, respectively. Both routes met the same **external** 1% error target on these three jobs. Shipping achieved more accurate fields in each. These clock and RAM figures cover a small dense research path and cannot predict the costs at 20 feet.

Demanding the **accuracy that shipping actually attained** changes the finding. At 5 GHz the square needed 1,024 graded pulses on the sampled ladder to beat shipping's errors in both channels, versus 220 shipping unknowns. That one pulse mesh alone took 2.05 s after imports and 154.7 MiB, before searching for it. Shipping used 0.90 s and 112.8 MiB for the complete Automatic job. At 1 GHz a single 256-pulse graded square did attain 0.0434% TE and 0.00129% TM in 0.084 s and 65.8 MiB. On the L at 5 GHz, a 768-pulse single mesh achieved 0.0524% TE and 0.000359% TM in 0.835 s and 115.1 MiB; finding that mesh adds cost. Mesh settings in these latter comparisons were chosen retrospectively with the references.

For the 15 GHz L the 1% selector exhausted its 768-pulse budget without publishing. A 1,536-pulse fixed mesh with uniform spacing eventually achieved 0.0944% maximum error in 3.12 s and 268.7 MiB. Standard Automatic on that same L produced 0.0169% maximum error at 504 unknowns in 3.00 s and 113.3 MiB in the earlier sibling study. Power-two grading was detrimental to TE at this higher frequency. At 768 panels uniform TE error was 0.265%, compared with 0.412% for grading. The graded highest-density mesh left longer interior panels along electrically long edges.

## Resonance and refusal

At c√2/(2 × 0.1 m) = 2.119852800003833 GHz the square has an interior Dirichlet eigenmode and a coincident Neumann mode. Exterior PEC scattering has a well-defined physical answer, but the separate direct trace equations can be singular at an interior frequency. In the graded change test the 32→64-unknown pair changed by **0.793% TE** and **0.468% TM**. At 64 unknowns the condition estimates were 11,416 TE and 78,616 TM, and both maximum linear residuals were below 5e−16. The research path published. TE error was **54.49%**, TM error **0.0863%**. Shipping Standard on this frequency agreed with its refined reference to 0.0284% TE and 0.00580% TM. The two P3 reference levels disagreed by only 0.000786% TE and 0.000285% TM.

The TE error still exceeded 54% with 512 pulses, under either spacing rule. At 256 graded pulses, raising far/near quadrature orders from 6/24 to 10/40 changed each complex field by less than 6e−12 of peak. At that resolution a frequency 0.1% above the mode reduced TE error to 0.813%, 0.1% below gave 0.827%, and 1% above gave 0.0742%. Every detuned comparison used its own reference at that frequency. A stable pair, an apparently small residual, a moderate estimated condition and more accurate source integration each fail to resolve the missing continuous information at the exact mode.

Across the five principal jobs the 1% pair test gave three correct ordinary outputs, one wrong exact-mode output and one mesh-budget refusal. At a 0.1% pair-change limit only the 1 GHz square was published, with TE error 0.0111% at 512 unknowns. The exact-mode square was refused by the condition gate at 256 pulses. The other three exhausted the mesh budget. All five production Standard jobs achieved external reference errors below 0.1%.

## Decision

Retain production Galerkin Dense/Compressed. Pulse denotes the basis and midpoint collocation denotes the testing, while the spurious-frequency failure in this prototype pertains to its direct physical-trace integral equations. The tests support exploring **a resonance-safe formulation with low-order source panels** if a workload is dominated by small closed PEC shapes at an externally defined error budget. Start with this square exactly at its interior mode and immediately around it, the 15 GHz reentrant L, closely spaced conductors, and both polarizations. Enter mixed-material, open-sheet and large-memory investigations only once physical accuracy and *complete* workflow cost survive those checks. The historical tool's basis choice alone is insufficient to infer its memory or accuracy. Production code and the distribution are unchanged by this research.

## Reproduction

Use Python, NumPy and SciPy on Linux. Set `REPO` to a checkout of main at `394f7826bd80e69c71cd0d749424bcf45331c0be`. The L's independent references and earlier stock controls were copied from `../localcorner/results/` and can be regenerated with that study. The square's reference command creates two fresh P3 refinements per frequency with shipping's corner grading. Tests use one BLAS and assembly thread.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
sh suite.sh
for t in 1 5 mode mode-up1pc mode-up01pc mode-down01pc; do
    for n in 32 64; do python shipping.py "$REPO" square "$t" "$n"; done
done
for t in 1 5 mode; do python shipping.py "$REPO" square "$t" 0; done
for t in mode-up1pc mode-up01pc mode-down01pc; do
    for n in 16 32 64; do python run.py square "$t" "$n" graded; done
done
for job in 'square 5' 'L 15'; do
    for rule in uniform graded; do python run.py $job 256 "$rule"; done
done
for job in 'square 1' 'square 5' 'square mode' 'L 5' 'L 15'; do
    for target in .01 .001; do python checked.py $job "$target"; done
done
python repeat.py "$REPO"
python score.py
```

`fixtures/` holds the two literal outlines, `runs/` the per-mesh fields and numerical diagnostics, `check/` the selector decisions and issued fields, `refs/` the comparison fields and the new GHOST square exports, and `repeats/results.json` the paired process timings. `scores.json` is recomputed from the raw data. No Windows or physical 32 GB run was made for this candidate.
