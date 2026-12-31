# When to merge the row strips

Linux x64, AMD EPYC 9V74 80-Core Processor, 1 thread, concurrent with the large sweep. Use the loaded airframe at 2 GHz, 21168 currents, leaf limit 480. Directly integrate the upper corner of the largest symmetry block (2680 by 2612). Compare the compressed representation to every original entry in double precision. Wall time before scoring includes meshing, physical integration, projection, storage and merging. Merge time counts range finding and recombination, excluding final writes. Process peak includes checks. Temporary file sizes exclude the test reference file.

| Method | Wall s | Merge s | Peak MiB | Peak file MB | Retained MB | Merge workspace MB | Relative Frobenius |
|:---|---:|---:|---:|---:|---:|---:|---:|
| whole | 9.69 | 0.429 | 132.1 | 17.42 | 11.90 | 32.42 | 3.758e-06 |
| quarter | 8.72 | 0.642 | 132.1 | 14.64 | 11.85 | 25.57 | 3.929e-06 |
| individual | 7.18 | 0.000 | 130.1 | 17.42 | 17.42 | 21.69 | 2.22e-06 |

Individual retains the original compressed leaves. Whole combines after the entire upper corner is ready. Quarter also combines each quarter of the corner as soon as it is available. A complete merge leaves more room for the next corner on the same disk. Intermediate merges save some peak disk and working space within this one corner at a cost in compression time. These are local tests of storage and matrix error.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for mode in whole quarter individual; do
  nice -n 12 python -m checks.early_merge "$mode" --ghz 2 --leaf 480
done > results/early_merge.jsonl
python -m checks.early_report
```
