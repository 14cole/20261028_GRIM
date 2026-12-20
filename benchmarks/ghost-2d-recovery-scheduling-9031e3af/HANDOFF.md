# Independent review request · GHOST 2D frequency sweeps

Please review two independent drafts against `14cole/20261028_GRIM` at `9031e3af37857db4cd78c330b57722d0f03885a4`. Use detached worktrees and keep main, product branches, the evidence branch and other sessions unchanged. Please place your report and reproduction scripts on your own audit branch. No merge or approval action on GitHub is requested.

| Draft | Pinned commit | Primary question |
|---|---|---|
| [#78](https://github.com/14cole/20261028_GRIM/pull/78) | `65cfab47e2a0a523c5dc50fed76f513116fd3ec7` | Can an Automatic API retry lose data, mix channels or bypass a refusal? |
| [#79](https://github.com/14cole/20261028_GRIM/pull/79) | `8c343ea738e8a641ecd64e946611808c2e3b58e6` | Is the dense schedule decision safe under actual RAM and CPU grants? |

Use the pinned PR commits as primary sources. The adjacent Linux ZIP is an earlier combined experiment. Its solver changes and regression tests match the two drafts. The draft descriptions and scheduling benchmark were updated separately. Do not apply both the ZIP patches and the PRs.

## Recovery

1. Inject a failure during the second polarization in the first, middle and last frequency. Check request order and exact preservation of both channels at unaffected frequencies. Use frequency-dependent material data, a nonmonotone frequency order and a common mesh reference.
2. Exhaust numerical recovery at one or more frequencies. Check that the exception exposes only whole pairs, marks partial results incomplete and fails the quality gate. Exercise interruption, callback errors, tight memory, failed integrity replay and a failed final frequency. Check retained results against the live budget.
3. Verify single-frequency, fixed, certified and bistatic boundaries independently. Compare successful fields and all rows of the original systems against dense LU with direct incident columns on the same mesh.

## Scheduling

1. Test on machines with different physical and logical CPU counts. Compare the actual execution plans recorded in windows-results.json with your own. Keep the original broader frequency lists in the comparison. The shorter cases deliberately favor a single expensive job.
2. Look for a slowdown or memory counterexample near each scheduling cutoff. Include large compressed and mixed sweeps, scratch-backed solves, explicit worker limits, optional paired memory, a genuine budget refusal and deferred work.
3. Check the loss of dense agreement on the rotated pair at 32 GHz. Test additional frequencies and geometries, including weak channels and deep nulls. Report field error per polarization, magnitude and phase, RAM and confirmed backend, as well as runtime.
4. Review the combined tree. Report any interaction between the direct API change and desktop run_fresh. Distinguish Windows runs you executed from inspection of workflow data.

Please give a separate verdict on each draft, identify the exact commits and host, and provide severity, measured evidence and reproduction commands for any blocking finding. Existing accuracy and resource constraints should remain in force.
