# Sharp layer at the fin root

Linux x64, AMD EPYC 9V74 80-Core Processor. Shared four-core host. The 100 inch rocket at 4 GHz, with 2 mm of the magnetic dielectric from [the initial layer trials](COATING.md). All rows are preflight measurements in fresh processes. No fields were solved. Time covers the plan and MiB is process peak RSS. The later rows shared the machine with a large sweep and smaller numerical checks.

| Mesh | Threads | s | MiB | Outcome |
|:---|---:|---:|---:|:---|
| Original | 4 | 5.56 | 149.7 | Remeshed coating folds at an edge. Refine or draw explicit interfaces |
| Common diagonal | 1 | 86.01 | 289.6 | A panel is too long for near quadrature. Reduce the mesh spacing |
| Repeat without splits | 1 | 122.95 | 300.9 | A panel is too long for near quadrature. Reduce the mesh spacing |
| Common diagonal and midpoints | 1 | 113.83 | 285.9 | Plan ready, 363636 currents and 8 sectors |

Replaced 8 paired diagonals for 8 folded faces. Maximum diagonal separation 0.0001442 m. No vertex displacement.

The longest metal edge was 15.656 mm. The offset stretched 16 of the 120756 outer edges past the 23.599 mm quadrature limit. Added 152 paired edge midpoints. Longest edge 0.028706 m before and 0.016029 m after.

The maximum sampled interface centroid deviation from the input was 0.5127 mm. The solver still warns about the long idealized miter. This construction does not establish that the tip matches a physical coating. Model a real fillet or rounded edge with explicit geometry.

## Repeat

Use the original plan command in COATING.md for the initial failure. The first diagonal-only run preceded midpoint refinement. The diagnostic below disables that refinement to repeat the same refusal and measure the edge lengths. Use the normal solver for the final plan. Times and forecasts will vary.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.miter_trial > results/layer_diagonal_check.jsonl
python -m checks.coated_suite layer split --threads 1 --ghz 4 --plan --options '{"miter_limit":12,"scratch_dir":"scratch","scratch_gb":29.3,"leaf_size":2048}' > results/layer_split_plan.jsonl
python -m checks.miter_report
```
