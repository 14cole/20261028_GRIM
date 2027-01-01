# Geometry changes between input and solution mesh

Four open sheets measure 240 by 150 mm with 8,000 original triangles, at 2 GHz. The sheet impedance is 65 + 4j Ω. The seam separates it from a region with 210 − 18j Ω. Bump is a shallow Gaussian cap. Beads has ridges and a depression. Crease is a low triangular ridge. See the [exact geometry script](../checks/displacement_trial.py). The light profile intentionally lowers the survey minimum to 125. These plans carry an additional coarse-resolution warning.

The 0.08-radian criterion is unchanged. A sliding seam can keep every new triangle center on the original sheet. New tests project vertices, centers and edge midpoints in both directions. Repeat on rim segments within each named boundary, including material seams. This check cannot bound the unsampled distance or the field error. It sees the specified triangulation, including any facets in a curved shape.

## Initial plans

Linux x64 on AMD EPYC 9V74 80-Core Processor, 1 BLAS and kernel worker at low priority sharing the host with a four-core sweep. Fresh process for every case. MiB gives peak process RSS. Total wall time covers advance planning alone for plans and includes the solver and field save for actual sweeps. Audit is the cost in seconds of the bidirectional test alone, included in total. Center is the previous one-way displacement check on new centroids. In → mesh and mesh → in include both surface and rim tests. Report all three in one-way phase radians in air. Site indicates the source location of the larger distance.

| Shape | Profile | GHz | Currents | Plan | Wall s | MiB | Audit s | Center | In → mesh | Mesh → in | Site | Old alarm | New alarm |
|:---|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|:---|:---|:---|
| bump | light | 2 | 152 | yes | 1.80 | 76.7 | 0.0510 | 0.078757 | 0.10973 | 0.090559 | vertex | no | yes |
| beads | light | 2 | 144 | yes | 1.41 | 76.5 | 0.0197 | 0.10518 | 0.14945 | 0.13272 | midpoint | yes | yes |
| crease | light | 2 | 153 | yes | 2.16 | 79.3 | 0.0241 | 0.054289 | 0.078703 | 0.054972 | vertex | no | no |
| seam | light | 2 | 143 | yes | 1.26 | 79.4 | 0.0149 | 0 | 0.12893 | 0.12394 | rim_vertex | no | yes |

## Repeat from tools/FULL_WAVE

For a report using only archived data, run the last command without `--collect`.

~~~bash
for s in bump beads crease seam; do
 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 nice -n 19 python -m checks.displacement_trial "$s" light --threads 1 --plan || exit
done >results/geometry_plans.jsonl
python -m checks.displacement_report
~~~
