# Pricing the panel-pair counters on a real solve

I ran Claude's 7,014-unknown mixed-material P1 fixture at 12 GHz, 40 PPW, for both polarizations and 180 angles. I tested the unchanged production assembly directly and Claude’s nested construction with the same numerical code that selected and verified its skeletons. Each fresh process ran on one pinned CPU. The instrumentation-on condition recorded its usual incidence estimates and aggregate geometry queries, with two thread-CPU timers to measure the counter helpers. The instrumentation-off condition omitted the incidence precompute, panel-set enumerations, phase bookkeeping and per-fetch replacements. Native acceptance checks, factorization, integration and field export were present on every run. [Protocol](PLAN.md) · [Commands](REPRODUCE.md)

## How much did the proxy cost?

Shipping spent 0.049 CPU s building the incidence table and 0.398 CPU s deduplicating panel sets across 1,158 calls (two per query). Nested spent 0.102 + 0.260 CPU s across 872 panel lookups. The directly measured helpers therefore cost **0.447 vs 0.362 CPU s**, a difference of **0.085 CPU s** in measured complete jobs of 80.63 and 81.67 CPU s. The estimate omits small bookkeeping and lock costs outside the timed helpers. The time spent in these particular counting operations cannot explain a 20% difference on this fixture. A four-thread follow-up would be needed to measure any parallel contention from the locks.

## Complete jobs

| Builder and research counting | Fresh wall seconds | CPU seconds | Peak MiB |
|---|---:|---:|---:|
| Shipping, off | 135.94, 100.14 | 85.35, 76.90 | 887, 888 |
| Nested, off | 153.39, 116.41 | 87.92, 89.76 | 771, 771 |
| Shipping, on | 111.82 | 80.63 | 888 |
| Nested, on | 104.53 | 81.67 | 771 |

With research counters disabled, nested used 9.5% **more** median CPU time and 14.3% more median wall time on this one-thread fixture. The wall ranges overlap. With counters active, the single observed nested run used 1.3% more CPU time and 6.5% less wall time than shipping. The direct helper measurements are far smaller than the between-job timing spread. The evidence supports retaining the memory result and rejecting any portable claim of a measured speed advantage for this fixture.

The two raw repetitions per method are in shipping/nested/nested/shipping order around one shipping/nested counted pair. All processes shared the same Linux CPU quota with other research workers, and some lower-priority workers shared the pinned CPU. Interpret elapsed and CPU time together. The small sample and marked differences in the ratio between elapsed and CPU time warrant limiting inference to this host. Claude's separate four-thread observation is an additional comparison.

## Numerical and allocation controls

Every job returned 5,049 panels, degree one and 7,014 unknowns via the HMatrix route, with 64 sampled rows per polarization. The original native hierarchy made 579 coefficient queries spanning 20,806,482 logical entries. Nested made 436 for 19,984,399 entries and rebuilt exactly one interaction list. Within each method, the operator storage, dense-list counts, native coefficient counts and all ordinary checks reproduced with and without the wrapper. Shipping retained 58 dense and 60 compressed far lists per polarization. Nested retained 0 dense and 118 compressed. The two operators therefore occupied 245–246 MiB per polarization with shipping and 187–188 MiB with nested. This representation difference is a separate contributor to the measured RSS difference and is a reason to price the existing builder's dense preselection on its own. Native panel-integrator work uses a different denominator from coefficient counts.

All three trials of each builder yielded bit-identical 180-angle fields, regardless of instrumentation. These single-thread shipping fields are bit-identical to Claude’s four-thread shipping archive. The nested fields agreed with its four-thread archive within 1.01e−14 TE and 1.36e−14 TM. The direct clean nested versus shipping discrepancies were 9.99e−11 and 4.34e−11, respectively. Both channels satisfied the existing solver checks in every job.

Linux host and one thread only. No Windows or physical 32 GB desktop test. [Raw metrics and field comparisons](summary.json)
