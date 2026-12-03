# Independent Linux rerun of the four ring workers

Claude's retained-heap explanation reproduced on fresh Linux runners. Both unmodified workers completed the first polarization and then exhausted the second polarization's tile allowance. Adding the heap probe alone gave the same outcome. The trim wrapper returned free pages to the operating system, the recomputed allowance covered the second operator, and the worker published both fields within 2.4e-14 of archived Dense. This experiment supports the cause and the remedy at the worker boundary.

## Procedure

We ran Claude's four literal worker commands and unmodified heap demonstration from b179bce on an exported product tree byte-identical to 36cbcfe. Each worker got a dedicated Ubuntu 24.04 runner with glibc 2.39 and Python 3.12.16. The heap demonstration ran in a separate process before the first worker. We used the original ring file, SHA-256 `856010849afe0ce11619515bc2706a57fc2c6e86bd9bfc8bf47a7cb13066b7cf`. It has 5,184 panels and yields 10,368 unknowns. Each frequency covers 180 monostatic angles per polarization. All three refused runs produced trace JSON and zero field files. [Workflow](https://github.com/14cole/20261028_GRIM/actions/runs/47026027943)

The VMs each exposed two physical cores and four logical CPUs. GHOST granted one CPU per frequency, compared with Claude's two. All four runs kept the same worker reservation as Claude's, 3,697,176,960 bytes (3.443264 GiB). The driver supplies an 8 GiB planning pool after subtracting two 0.5 GiB worker allowances from its 9 GiB budget. The solver's separately recorded live machine-limit reading was 12.82–13.15 GiB. The individual jobs never exceeded their worker reservation. For the full nine-GiB two-worker sweep, the relevant measurement is simultaneous process-tree RSS.

## Four workers

| Command on stock | Published channels | HH tile allowance, bytes | HH tiles before refusal / total | Complete process, s | Peak tree GiB |
|---|---|---:|---:|---:|---:|
| 3.0 GHz | none, VV solved internally | 1,174,205,824 | 11,182 / 16,384 | 265.85 | 2.120 |
| 3.06 GHz | none, VV solved internally | 1,174,832,512 | 11,188 / 16,384 | 204.63 | 2.104 |
| Probe, 3.0 GHz | none, VV solved internally | 1,174,553,984 | 11,186 / 16,384 | 205.77 | 2.112 |
| Trim, 3.06 GHz | VV and HH, gate passed | 2,991,764,864 | assembled 16,384 / 16,384 | 423.99 | 2.123 |

The VV allowance was exactly 2,998,478,208 bytes and its stored payload was exactly 1,721,257,984 bytes in every run. The three refusals were HH tile positions (46,87), (52,87), and (50,87), respectively. Claude measured approximately 1.22 billion bytes at refusal and other positions on its host. Repricing against live resident memory accounts for the variable allowance. Different VM CPU models were assigned, including AMD EPYC 9V74 and two generations of Intel Xeon. These single observations give complete elapsed times, without a controlled speed comparison. [Full traces and field arrays](results/)

At the second admission in the probe run, the operator registry was empty and glibc reported 1,863,242,096 bytes of free heap. RSS was 2,045,255,680 bytes both before and after Python garbage collection. On the trim run, the same observation gave 1,863,547,040 bytes of free heap. The extra glibc call took 66 ms, lowering RSS from 2,045,550,592 to 182,460,416 bytes. The HH operator then used 1,719,682,048 bytes within its allowance. The harness left `--measure` off throughout, keeping the shipping storage check in force. The standalone allocator demonstration measured 33.8 MiB initially, 1,678.8 MiB with 16,384 resident arrays, 1,676.3 MiB after release and collection, and 35.1 MiB after trimming. [Heap demonstration output](results/ring_w30/heap_demo.txt)

The field check used the 3.06 GHz slice of each archived 360-sample survey, verified its frequency ordering from the corresponding JSON, and compared finite complex values at all 180 angles. Peak-normalized differences were TE 2.36e-14 and TM 1.76e-14 against sequential Dense, and TE 2.18e-14 and TM 1.94e-14 against sequential Compressed. The fresh fields differ from Claude's trim-wrapper fields by the latter amounts. The native solver reported that both discrete-system quality gates passed. There was no mesh-convergence comparison. [Scored data](scored.json)

## Scope and reproduction

All four jobs ran the original product. The two instrumented options wrap the tile admission function in memory. Both collect Python garbage, enumerate live operators, and read allocator statistics. The trim option also calls glibc `malloc_trim(0)` before entering the original admission function. The separate product patch calls its release helper from inside admission and has different platform and fallback behavior. The evidence here is for the worker mechanism; testing the applied patch on an actual frequency sweep is a separate test.

For a local reproduction, use the commands in Claude's report section “Reproduce” with product 36cbcfe, audit commit b179bce and a fresh destination so a failed run cannot reuse an older field file. The workflow contains all four commands. To rescore the stored result files from this research branch:

```sh
git fetch origin claude/stoic-johnson-3i6k4f
python audits/codex-2026-12-03/issue27-literal-linux-replays/score.py
```

Linux glibc on hosted VMs was the environment studied here. These worker replays do not measure a real concurrent sweep, a speedup, Windows behavior, or certified mesh accuracy.
