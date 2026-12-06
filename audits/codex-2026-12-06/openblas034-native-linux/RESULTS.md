# Native EPYC 7763 qualification result

**Native EPYC 7763 remains untested.** GitHub supplied six runners in two allocations. The workflow checked the reported model before retrieving or running the solver. Every numerical step was skipped. The successful workflow statuses describe completed hardware checks.

| Seat | Reported hardware | Run |
| --- | --- | --- |
| 1 | Intel Xeon Platinum 8573C | 47697380456 |
| 2 | AMD EPYC 9V45 | 47697380456 |
| 3 | Intel Xeon 6975P-C | 47697380456 |
| 4 | Intel Xeon 6975P-C | 47697488195 |
| 5 | Intel Xeon 6975P-C | 47697488195 |
| 6 | Intel Xeon 6975P-C | 47697488195 |

The exact archived model lines and the Jobs API records including skipped steps are in results/. The workflow, target model, exact product tree, source wheel recipe, numerical thresholds, 11 reference fields and independent funded control are available for a known matching runner. Use a runner with identified EPYC 7763 hardware to settle portability to this CPU.

Actions run URLs:
- https://github.com/14cole/20261028_GRIM/actions/runs/47697380456
- https://github.com/14cole/20261028_GRIM/actions/runs/47697488195
