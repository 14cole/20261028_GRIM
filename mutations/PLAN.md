# 6. Targeted mutation study
The reference is the unmodified test oracle in the pinned GHOST tree, including its original tolerances. No accuracy inference about physics from mutation testing. Collect Python line coverage on ten fixed 2-D modules. From lines reached by passing tests taking at most 2 seconds in this baseline, choose 300 individual edits by campaign.py, seed 8106. Freeze that manifest before fault injection. Run all qualifying covering methods in fastest-first order until first failure, including all subcases until failure. Any assertion failure counts as caught, any exception is recorded separately. A survivor must pass every selected method. No passing method, skip or harness failure counts as a catch. Check that a sign or factor fault is actually caught and that a clean control succeeds. No claim about the remaining suite or unexecuted branches on reached lines.

## Scope update before injecting any faults
The slow baseline (over five minutes by module six) led me to freeze the first five complete modules, 34 tests, in frozen.jsonl. This narrows the original ten-module coverage plan. No change to the 2 second cutoff or pass/fail rules. Use the recorded timings to reproduce the same selection. The generator skips AST argument containers that carry no line number. A mutation site is selected by reached line, which does not guarantee that Python executed the changed subexpression.

## Additional cases after inspecting the original manifest
Nested function traversal produced seven repeated source edits among 300 assigned IDs. One or more sign changes involving zero compiled identically. Retain all records and supplement with twelve frozen edits in geometry and separation. Same five-module timing selection and stopping rule. Preserve separate counts for duplicates, identical code and any actual harness problems.

## Follow-up probes
After inspecting the first survivors, try the nine isolated analytic/numerical probes in probe.py on all relevant mutant functions. Use absolute 2e-13 plus relative 1e-11, with a passing clean control, and report assertion and runtime error catches separately. These results do not change the original survivor labels.
