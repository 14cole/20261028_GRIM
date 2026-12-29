# Item 6. What got through a targeted subset of the tests?

There were 302 distinct source changes with changed compiled code, 650 test method executions, 87 assertion catches, 38 stops on errors and 177 survivors. **Survived means passed every selected covering test.** More expensive tests may catch them. Some changes may preserve the computed fields. The data say nothing about the fraction of real defects that escapes the full suite. An error on a fault is distinct from a numerical assertion.

[Every survivor](survivors.csv) has its file relative to tools/GHOST/ghost_backend/twod, line, before/after, and a focused test or a reason to review equivalence. [All scores](scores.csv) includes the first stopping method. Only tests with a recorded followup are demonstrated kills in the additional probes. The other 131 rows are proposed diagnostics or reviews. Minimality of the examples is unproved. The field units and dB errors requested for physical findings do not apply to counts of intentionally damaged functions.

| Edit | Scored | Assertion | Error | Survived |
|---|---:|---:|---:|---:|
| Sign | 121 | 24 | 27 | 70 |
| Scale by 1.01 | 113 | 47 | 6 | 60 |
| 0.5 to 0.49, including jumps | 28 | 6 | 3 | 19 |
| Medium | 12 | 5 | 1 | 6 |
| TE or TM | 12 | 5 | 1 | 6 |
| Order reduced by two with floor 2 | 16 | 0 | 0 | 16 |

## Reproduce an escape in a fresh copy

From bench with the root README environment run

```sh
python mutations/campaign.py run 300 20
python mutations/probe.py run 20
```

ID 20 at operators.py:3941 scales every Gauss weight on [0,1] by 0.49 instead of 0.5. Five selected methods pass. An order-eight rule integrates 1 to 0.98 instead of 1. The clean nodes probe passes and the damaged version reports an AssertionError. Try 17 for a TM to TE substitution at geometry.py:1085. The two conducting-wall sectors of angle pi and pi/2 with relative weights 1 and 4 have a separated sine root. Testing the exponent directly detects the swap. ID 6 changes the projected distance calculation at assembly/separation.py:31. ID 50 changes the default linear taper sampling point at geometry.py:398. Both escape and both have working probes. In contrast, ID 2 changes the interior half-mass jump to 0.49 at formulations/sheet_dielectric.py:300. test_cylindrical_series already catches it. cold.jsonl independently confirms these five outcomes in fresh file copies.

## Reproduction and boundaries

[Precommitted rules and scope changes](PLAN.md) set the baseline time cutoff, contact modules, stopping rule, supplementary cases and follow-up tolerances. The initial baseline was shortened from ten to five complete modules before fault injection. The 34 methods recorded in frozen.jsonl cover polynomial near integration, sheet/dielectric coupling, thin layer, TYPE 3 material and direct flux. Each edit uses the passing methods on its line with baseline time at most two seconds, in order of that time. There were 13 distinct methods used. Per-method line coverage can include a branch whose edited subexpression never ran.

The main runs use isolated Linux fork copies of the imported modules. fast.py compiles the modified module and replaces changed function code objects in a private child. The preselected functions had to change for the run to count. A cold trial instead creates a private source tree under this directory. Linux and Python 3.12 were used. Run the commands below with redirected files in a scratch copy of this branch to regenerate the tables. The basename odd2 contains the full forward run. rev1 is a reverse-order duplicate check for 47 sites. even.jsonl is the initial four private-source pilots. The scoring script asserts matching outcomes where runs overlap.

```sh
python mutations/campaign.py select > mutations/cases.jsonl
python mutations/fast.py control
python mutations/fast.py 2 0 > mutations/even2.jsonl
python mutations/fast.py 2 1 > mutations/odd2.jsonl
python mutations/more.py > mutations/more.jsonl
python mutations/probe.py run > mutations/probe.log
python mutations/score.py
```

Seven of the first 300 locations repeated because nested functions had two enclosing definitions. Twelve new cases were committed before running them. Three edits compiled identically, which score.py verifies directly for IDs 181, 259 and 283. The remaining counts use 312 − 7 − 3 = 302. No original test tolerances changed. The nine extra probes passed on the original and caught 46 of the 177 survivors by assertion. By first catch these were nine segment, nine material, seven polynomial moments, five node, five self-block, four wedge, three pole, three kernel and one point. Start with isolated checks of geometry, moments and material contracts. Limits on quadrature order may mask the injected damage, and testing an order literally would constrain future improvements. Check convergence against a difficult independent panel integral before setting a new order requirement.
