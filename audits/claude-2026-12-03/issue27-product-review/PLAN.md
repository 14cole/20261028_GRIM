# Review of product commit 2540a9e (issue #27): plan, written before opening Codex's evidence

Read so far: the product diff 36cbcfe..2540a9e (three files) and the request. Not opened: the evidence branch at c8d3b43
(report, scripts, results).

Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows.

## Checks and criteria

1. Diff review: allocator lookup (platform guard, failure modes, caching, thread safety, non-glibc Linux) and whether pricing
   on resident memory measured after the release can under-count. Pass: no path where the release raises, and no path where
   memory still owned is hidden from the admission.
2. Behaviour on 2540a9e, my fixtures and harness from `../issue27-retained-tile`: ring worker replay at 3.0 GHz publishes; ring
   and spiral two-frequency sweeps at 9 GiB publish from both workers; control still pools. Pass: fields bit-identical to my
   trim-patch runs, wall within 10%, peak tree RSS within the budget.
3. Tests: the new module and the non-GUI modules pass on 2540a9e.
4. The 68-sheet counterexample to my early-refusal rule (refuse when 2 x expected - allowance of the sampled operator exceeds
   the tile allowance). I will build Codex's fixture from their script and run the worker on main + trim (rule absent) and on
   main + trim + decline (rule present), recording the sampled forecast and the final payload.
   The rule is disproved if the worker publishes without it and is refused with it. Then I withdraw the decline patch.
   If time allows I add one variation of my own (a different sheet count) to see whether the over-estimate is general.

Decision rule: recommend merging 2540a9e alone if 1-3 pass and 4 disproves the rule.
