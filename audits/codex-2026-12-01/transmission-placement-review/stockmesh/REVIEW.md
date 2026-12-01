# Fixed-P3 placement on the distributed airfoil

**The placement rule is too large to recommend as a general speed optimization for the supplied airfoil.** At 5 GHz Claude's eight-panels-per-wavelength, twelve-layer mesh generates 55,738 P3 equations per polarization. The shipping Standard airfoil solve used 6,100. At 15 GHz the counts are 88,882 and 17,086. The rule adds neither tip projections nor facing bisections at either frequency with these settings. Its wavelength mesh and grading both ends of every drawn straight primitive account for the result.

## Actual counts

This is the literal main-branch airfoil with 350 physical line segments in 19 named boundaries, two complex magnetic media and four three-way junctions. Input SHA-256 is `b167517986a9d549b024b16f37c692e0ece3382bdcaaf35fe1a036a3c5a82d70`. Each input coordinate was multiplied by 0.0254 before placement. The new fixed geometry is in metres, with original material assignments and named boundary groups retained. The as-built counts below come from GHOST's production mesh and regional equation layouts at `394f782`. TE and TM counts were equal on every mesh.

| Frequency | Local PPW, layers | Wavelength-only panels | After endpoint grading | Final panels | P3 equations per polarization | One dense complex128 matrix, GiB |
|---:|---:|---:|---:|---:|---:|---:|
| 1 GHz | 5, 8 | 638 | 6,112 | 7,408 | 34,396 | 17.63 |
| 1 GHz | 8, 12 | 862 | 9,136 | 10,566 | 49,114 | 35.94 |
| 5 GHz | 5, 8 | 2,416 | 7,970 | 7,980 | 36,946 | 20.34 |
| 5 GHz | 8, 12 | 3,682 | 12,040 | 12,040 | 55,738 | 46.29 |
| 15 GHz | 5, 8 | 7,018 | 12,584 | 12,584 | 57,706 | 49.62 |
| 15 GHz | 8, 12 | 10,974 | 19,372 | 19,372 | 88,882 | 117.72 |

Under shipping's initial coarsening of eight, GHOST's native cubic layout gave 414 / 1,936 panels/equations at 1 GHz, 1,334 / 6,100 at 5 GHz and 3,744 / 17,086 at 15 GHz. The latter two exactly reproduce the counts in the actual certified release jobs. The 1 GHz row is a stock-mesh layout comparison without an Automatic field solve. In all six placement cases the explicit fixed-panel GHOST mesh preserved the generation count without coarsening. The last table column is the arithmetic size of one square array at sixteen bytes per entry. It omits all factorization and other workspace. Compressed storage has a different cost.

## Why the counts grow

Of 348 distinct vertices, four are junctions and 344 carry two incident edges of the same physical interface type and materials. Only 21 vertices are junctions or turn by at least 12°. With all original faces kept, attributing endpoint refinement just to those 21 vertices would change the 5 GHz, eight-PPW count *before projections and gap bisections* from 12,040 to 4,230. At 15 GHz the same count changes from 19,372 to 11,526. That diagnostic does not establish the accuracy of a 12° cutoff. The original physical vertices, including all smaller bends, still matter. Even the wavelength-only eight-PPW levels already have 3,682 and 10,974 panels at 5 and 15 GHz. [Turn-angle sensitivity and matrix-byte arithmetic](summary.json)

A conservative implementation accelerated only the search for distances that can trigger a bisection. Segments outside the current panel's bounding box expanded by half its length have Euclidean separation too large to qualify. The implementation evaluates the original scalar distance function on every remaining segment, including intersections, and preserves placement arithmetic and ordering. All emitted endpoints, side tags, chain numbers, projection and bisection counts were compared exactly with the complete original routine on Claude's tri, oblique and held bodies. A second check used six literal stock edges spanning the file as targets at 1 and 15 GHz, retaining all 350 potential interfering segments and every vertex. All outputs agreed bit-for-bit. The full stock preflight used a few seconds per mesh; this is timing for the screened Python counter only. The six receipts include each input edge's panel count before and after each stage plus the hash of the generated full fixed geometry. [Equivalence checks](results/checks.json)

## Decision and limits

Retain the rule in research for difficult, sparsely drawn corners and gaps. Requiring it across arbitrary user input would make the reference discretization much larger on this finely faceted distributed model. A selective rule also needs matched-accuracy solve costs and independent field checks. The present comparison made no matrix, factor, or field solve on these large candidate meshes. It establishes their geometry and layout size. It does not establish their exact field error, wall time or peak process memory. Linux, one thread, no new Windows or physical 32 GB desktop measurements. [Independent released-airfoil field study](https://github.com/14cole/20261028_GRIM/blob/372d59b/audits/codex-2026-11-30/frontier-review-followup/airfoil_native/REVIEW.md)

## Reproduction

Set `CLAUDE_SURVEY` to Claude's survey-rebuttal directory at `8a05f68`, with the adjoining vendor audit in its original location. Set `GRIM_ROOT` to an export of main at `394f782`. Run in this directory with the release Python environment, one numerical thread. The optional file export reconstructs a fixed geometry suitable for a solver job configured for metres.

```sh
PYTHON=python sh run.sh
python preflight.py "$CLAUDE_SURVEY" "$GRIM_ROOT" --freq 5 --ppw 8 --depth 12 --out /tmp/airfoil-layout.json --write-geo /tmp/airfoil-fixed-metres.geo
python tag_graph.py
```
