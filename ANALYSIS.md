# How the field errors were isolated

[Measurements](audit.csv) · [Signed contributions in the raw archive](raw/attribution.gz) · [Peaks](attribution.csv) · [Re-solves](substitution.csv)

## Experimental question

The starting set is exactly the 29 requests in [G2D-0036](https://github.com/14cole/20261028_GRIM/tree/a896bcf9fb87321e90622004015672d26a7abf22). This is a follow-up on known cases. It cannot estimate a general failure rate. All 58 dense and stock field hashes match that study. The cases contain 1,152–2,304 degrees of freedom in the initial grid (see audit.csv for exact sizes), asymmetric and rotated shapes, separated and nested bodies, narrow clearances, magnetic and lossy media, strong dielectric contrast, two basis orders and three cylinder resolutions. The attribution subset contains all twelve original requests that missed any independent numerical target plus four controls. None of the 29 stock runs tripped the reported product gate. The independent all-row checks are stronger and cover different quantities.

## Forward projection of a residual

For one incident angle let A be the dense matrix, H the represented compressed matrix, d the computed dense solution, x the delivered compressed solution and b their common incident load. The matched far field is linear in the densities. We applied the grid projector to canonical unit vectors to form its row p at each angle. A single complex convention factor per polarization was calibrated on the dense solution. Its consistency across the 361 angles is recorded as projector. The actual dense and compressed field comparison uses the returned amplitudes directly.

Solve Aᵀz = pᵀ, including normalization by the dense channel peak. This is an ordinary transpose for the bilinear product. For each angle,

```text
p(x - d) = zᵀ (A - H)x + zᵀ (Hx - b) + zᵀ (b - Ad)
```

For each block, only its own row and column indices enter the first term. The solver's permutation maps those positions to original system indices. Each stored factor pair is expanded locally, including the effect of rounding. The other terms use the original residual products. The largest difference between the signed sum and the measured complex field difference is 9.71e-14 of peak over 16 cases × two fits × two polarizations × 361 angles. This checks the calculation at the scale needed to diagnose the large misses. Avoid interpreting tiny differences near that floor. It does not independently validate the underlying electromagnetic model.

In [the table](attribution.csv), **0/1** denote the first interface and **2/3** the second. On the row side even means flux and odd means trace. On the source side even means minus-side density and odd means plus-side density. For example, 32 means the second trace equation receiving the second minus-side density. On the nested cases the second interface is buried. The separated-body control uses two exposed interfaces. These are assembled equation and source blocks. A block may combine several integral kernels. The study does not assign blame to a particular single-layer, double-layer or hypersingular primitive.

The largest cell in every one of the seven stock VV field failures involved the buried minus-side density. Its largest effect landed on three different testing equations. No HH channel exceeded the field target on the original grid. After weighting, the remaining three VV failures were dominated by the solve on the retained operator.

| Case | Peak field gap after weighting | Retained solve contribution | Low-rank operator contribution |
|---|---:|---:|---:|
| skew2 | 6.05e-9 | 6.05e-9 | 3.64e-11 |
| test24 | 9.37e-10 | 9.44e-10 | 2.96e-11 |
| lens2 | 1.64e-10 | 1.64e-10 | 2.84e-12 |

These are separate maxima, sometimes at different angles. They cannot be added as positive scalars. Raw cell, component and predicted triples store the peak magnitude and the real and imaginary contributions at the predicted worst angle. The top four low-rank lists include tree node, rank, dimensions and the same triple. The omit columns in the CSV subtract contributions at fixed x. They are diagnostics only.

## Replacing a block can make a solve worse

We explicitly assembled H, then performed new dense solves for H, for A, for H with each of the two leading interaction lists replaced separately, and for H with the entire buried minus-side source group replaced. These substitutions use oracle information unavailable at production cost. They test the effect of a change without conflating it with inverse or angular reconstruction errors.

The balanced replay scales rows and columns separately to match the product dense calculation. Its A controls agreed with the reference to better than 1e-13. Unscaled LU alone moved the skewed control by 2.69e-11. Both methods found the same reversal.

| VV case | H solved by balanced dense LU | Replace leading list | Replace buried minus-side columns |
|---|---:|---:|---:|
| lobes0 | 1.10e-10 | 6.05e-12 | 8.12e-12 |
| pinch1 | 5.41e-10 | 4.70e-11 | 2.36e-11 |
| test19 | 1.29e-9 | 3.26e-10 | 1.03e-11 |
| skew2 | 1.04e-8 | 4.22e-8 | 1.13e-10 |

On skew2, replacing the runner-up alone also worsened the peak, to 3.78e-8. The two lists partially cancel. The rank or local residual of one block is therefore an unreliable replacement policy for the far field.

## Selective computation

All interventions are temporary substitutions in fresh research processes. The compression tolerances, product sampling and release checks stay in place.

* **stock** is the unmodified numerical path with repeatable validation draws.
* **N** multiplies only the fitting scale of the minus-side columns on buried, transmitting interfaces by 32. The value is a stress probe, chosen after inspecting the error distribution. N alone was tested on three difficult cases. **Nq** adds the correction below. One-sided weighting cut the number of field misses, yet left six original requests outside the equilibrated target. It does not justify an automatic rule.
* **W** uses the existing weighted experiment, which also changes paired sampling and the truncation budget for these multi-interface systems. Comparisons against stock measure that package. They cannot isolate a single multiplier.
* **Wq** keeps W assembly unchanged. When a buried interface is present, the harness measures the retained equilibrated residual per column after an inverse solve and after an angular reconstruction. At a research trigger of 2.5e-13 it tries one extra inverse application in groups of at most 64 selected columns. The trial replaces the original only if it reduces the retained equilibrated error and passes the solver's physical, scaled and sampled checks. Unchanged decisions remain subject to the existing release checks. The trigger adds work, and never relaxes a numerical limit. It is not a user setting.

On the original 29 cases Wq modified 1,102 internal columns across five requests, all in the first polarization. Some were QR basis vectors, so 1,102 is not the number of delivered incidence columns changed. On skew2 just 14 columns (eight in the initial solve and six in the subsequent basis extension) eliminated 98 field misses. On lens2 all 361 first-polarization columns warranted another solve step. This variation is why the cost should be measured in both regimes.

The correction hook is evidence code. It relies on the tested factor interface, an in-memory scaling cache keyed to the active tolerance and available scratch memory. A production design would need memory accounting, cache invalidation across every rebuild, transactional failure handling, guarded finite values and independent verification of diagnostics after correction. No other geometry family, backend or release path inherits this behavior.

## Interpretation

The current physical and equilibrated comparison limits remain 1e-12 and the peak-normalized field comparison remains 1e-10. Magnitude and phase use the dense reference above −80 dB. The proposed 0.00001 dB and 0.00001° goals remain exploratory. The primary set had zero samples below −80 dB. Passing it says nothing about that region. No separate energy or reciprocity claim follows from a monostatic run. The condition limit of 1e6 remains consequential even when the pairwise numerical errors are small.

One ordinary request, mild1, moved from 5.91e-13 to 1.84e-12 field error under Wq. Both values are well within the target. The initial requests are small compared with the largest desktop systems. No speed or memory gain on those systems can be inferred.
