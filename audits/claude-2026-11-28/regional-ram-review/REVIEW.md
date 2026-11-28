# Independent review of the regional row-membership RAM change

- **Baseline:** `main` at `38ce928`. **Candidate:** `codex/ghost-regional-membership-ram-2026-11-28` at `e658513` (one function, `operator_plan` in `twod/formulations/regions.py`, +25 −15).
- **Method:** my own geometry and scripts, exports of both commits, fresh process per solve, run before reading Codex's findings. Nothing was merged into this branch and no production file was changed.
- **Decision: merge `e658513`.** It is correct and safe on everything I tested and costs no measurable time. **Revise the claim that goes with it:** on my geometry the whole-process saving is 6 to 10 MiB (about 1%) where it can be resolved at all, not 4.9%, and in two Compressed cases it could not be resolved from run-to-run noise.

## My fixture

A "rod farm" at 6 GHz (`fixture.py`): shell-and-core rods (TYPE 3 with a TYPE 5 interface inside), coated conductors whose core is half PEC and half impedance (TYPE 4), and plain rods. Materials cycle through five value sets, two pairs of which are identical, and one is magnetic. Specified P1 mesh, 240 monostatic angles, both polarizations, two threads.

A correction to my own first attempt: the solver counts regions by material entry, not by body. My first version had 24 bodies but only 6 solver regions. `UNIQUE_MEDIA=1` gives every shell, core, coat and rod its own material entry with the same cycling values, which is the many-region case this change is about.

| Fixture | Bodies | Solver regions | Regions sharing a wavenumber | Interfaces joining equal wavenumbers | Mixed PEC/impedance boundaries | Requests per polarization | Unknowns |
|---|---|---|---|---|---|---|---|
| farm24 | 24 | 6 | 2 | 4 | 5 | 53 | 3,808 |
| farm64 | 64 | 6 | 2 | — | — | 53 | 7,112 |
| farm24, unique media | 24 | 33 | 29 | 4 | 8 | 84 | 3,808 |
| farm64, unique media | 64 | 86 | — | — | — | 225 | 7,112 |

## Findings

### Numerical output is unchanged

Eight fresh runs per comparison (order: main, candidate, candidate, main, twice). In all seven comparisons every run, of either version, produced bit-identical values in all 18 numeric columns: complex field, derived columns, angles and the per-angle residual. Largest stored residual 5.5e-12. Operator size, panel count and backend selection were the same on both versions.

### The memberships are right and cannot leak between requests

`membership_check.py`, on the 6-region and the 33-region fixture, both polarizations, on the candidate:

- **Every request's three memberships equal what main's algorithm produces** (I copied main's logic into the script as the reference). Same request keys, same contents: 53 and 84 requests per polarization, including 26 and 16 weighted conductor requests.
- **Every shared membership is immutable.** 11 to 45 objects per plan have more than one owner; all are `frozenset`, and an in-place change was refused on every one.
- **Changing one request changes nothing else.** After rebinding one plain request's membership and mutating one weighted request's sets, no other request differed, a freshly built plan was unchanged, and the layout's node lists were unchanged.
- **A worker's copy is independent.** A pickled copy equals the original; modifying every set in the copy left the original unchanged.
- **Reading the consumers** (`assembly/scatter.py`, `compressed/regional_coefficients.py`, `storage_resources`): they only take `len`, `sorted` and iterate. Weighted requests still get their own mutable sets, as on main.

On main the same script reports 159 and 252 distinct objects for 159 and 252 slots, that is, no sharing, as expected.

### Plan storage falls sharply; this part is deterministic

Bytes held by the membership sets of one plan (`plan_bytes.py`, traced allocation agrees to 0.1 MiB):

| Fixture | Polarization | main | Candidate |
|---|---|---|---|
| 33 regions, 3,808 unknowns | TE / TM | 3.97 / 4.06 MiB | 0.46 / 0.51 MiB |
| 86 regions, 7,112 unknowns | TE / TM | 25.42 / 25.16 MiB | 0.66 / 0.79 MiB |

### Whole-process peak: small where resolvable, sometimes not resolvable

Peak RSS (VmHWM) of the solving process, four runs per version, MiB. The largest worker process peaked at 72 to 73 MiB in every run of both versions.

| Fixture | Backend | main, min / median / max | Candidate, min / median / max | Median saving | Ranges overlap? |
|---|---|---|---|---|---|
| farm24 (6 regions) | Compressed | 749 / 759 / 775 | 745 / 749 / 754 | 10.2 (1.3%) | yes |
| farm24 (6 regions) | Dense | 895 / 901 / 916 | 889 / 892 / 893 | 9.1 (1.0%) | no |
| farm64 (6 regions) | Compressed | 1,923 / 1,940 / 1,955 | 1,939 / 1,958 / 1,980 | −17.1 (−0.9%) | yes |
| farm64 (6 regions) | Dense | 2,654 / 2,656 / 2,660 | 2,647 / 2,649 / 2,649 | 6.7 (0.3%) | no |
| farm24, 33 regions | Compressed | 565 / 569 / 570 | 558 / 563 / 563 | 6.4 (1.1%) | no |
| farm24, 33 regions | Dense | 919 / 927 / 928 | 917 / 919 / 954 | 7.7 (0.8%) | yes |
| farm64, 86 regions | Compressed | 1,753 / 1,772 / 1,797 | 1,749 / 1,781 / 1,809 | −9.4 (−0.5%) | yes |

- **Three comparisons resolve a saving of 6 to 9 MiB.** Four do not; in two of those the candidate's median is higher, inside a 40 to 60 MiB spread. I do not read those two as a regression: the fields are identical and the plan demonstrably holds less.
- **The saving does not grow with plan storage in my runs.** At 86 regions the plan holds about 25 MiB less per polarization, yet the process peak did not move measurably. On this geometry the peak is set elsewhere.

### Time

Median elapsed time changed by −3.1% to +1.6% across the seven comparisons, always inside the spread of the four runs. No cost or benefit is demonstrated.

## Comparison with Codex's archive

I read `FINDINGS.md` and checked the archive's SHA-256 (matches). I did not rerun Codex's fixtures.

- **Agree: identical numerical output.** Codex reports all 18 columns byte for byte; so do I, on a geometry with equal-wavenumber interfaces and mixed PEC/impedance boundaries, in both run orders.
- **Agree: plan storage collapses.** Codex: 10.23 → 0.19 MiB on 32 disjoint regions. Mine: 3.97 → 0.46 MiB at 33 regions and 25.4 → 0.7 MiB at 86.
- **Partly supported: the 21 MiB (4.9%) whole-process saving.** My independent geometry gives about 1% where it is resolvable. That is a counterexample to quoting 4.9% as a general figure, not to the change. Codex's own findings already say small mixed-material controls were flat, which matches.
- **Not tested: the 215 → 25 MiB figure at 65,536 unknowns.** It is a planning-stage allocation, not a process peak; my 86-region plan measurement is the same kind of number and points the same way. Nothing here supports raising an admission limit, and Codex does not propose that.

## The two secondary decisions

- **Close the Compressed assembly prototypes: agree.** By Codex's own numbers the stage gains did not survive run order or a second geometry. I found no reason to rerun.
- **Local mesh change stays off by default: agree.** It matches what I measured earlier on a split smooth PEC contour (672 against 1,056 panels, TE error 1.9 times higher but at 3.5e-5). It only pays when a smooth conductor is split across names, and the repository airfoil is not such a case. I did not rerun it.

## Windows Dense comparison

**Untested.** I have no native Windows machine, 32 GB or otherwise. `windows/README.md` in Codex's archive was not executed.

## Limits

- Linux, one host (Xeon 2.30 GHz, 4 cores), four runs per version per comparison. Run-to-run spread on main was up to 44 MiB for Compressed.
- Up to 7,112 unknowns. No run where plan storage is a large fraction of the peak.
- Specified P1 mesh only; no Automatic mesh search, no bistatic, no thin layers (those do not use this plan).

## Reproduce

```sh
git archive 38ce928 tools GRIM_Backend | tar xf - -C /path/main
git archive e658513 tools GRIM_Backend | tar xf - -C /path/cand
export MAIN=/path/main CAND=/path/cand
./run_pairs.sh results/farm24 compressed;  ./run_pairs.sh results/farm24 dense
FARM=8,8 ./run_pairs.sh results/farm64 compressed 2;  FARM=8,8 ./run_pairs.sh results/farm64 dense 2
UNIQUE_MEDIA=1 ./run_pairs.sh results/farm24_unique compressed;  UNIQUE_MEDIA=1 ./run_pairs.sh results/farm24_unique dense
UNIQUE_MEDIA=1 FARM=8,8 ./run_pairs.sh results/farm64_unique compressed 2
python summarize.py results/farm24 results/farm64 results/farm24_unique results/farm64_unique
[UNIQUE_MEDIA=1] GRIM_ROOT=/path/cand python membership_check.py cand results/membership_cand.json
UNIQUE_MEDIA=1 [FARM=8,8] GRIM_ROOT=/path/cand python plan_bytes.py cand 3 results/plan_bytes.json
```

Each solve writes a JSON record (time, peak RSS, plan statistics, stage times) and an `.npz` with every numeric column. `results/summary.json` holds the table above; `results/host.txt` the host.
