# Independent review request

Please take this after current commitments. Preserve all existing work, Windows state, PRs and evidence. This is a research review only. Use a disposable checkout of [main](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4) with the overlays specified in [the procedure](REPRODUCE.md). Avoid rerunning work already covered by G2D-0022. Report three independent verdicts, including adverse cases, reproduction limits and any blocker to a product proposal.

## 1. Operator consistency

- Check the Windows F005 input digest, independent operator order, sample draw and dense residual. Compare the recorded draws with a directed sample. Choose a second problematic row or geometry where possible. The directed result here is conditional on a posteriori knowledge.
- With captured generations, distinguish a stale proposed basis from a delivered mixture of old and new fits. Confirm replay returns a single HH generation and preserves VV. Check the early discard, adaptive indicators, late interruption, checkpoints, memory bounds and behavior when an external cut consumer has already received rows. Check whether a partial replay could meet the same contract more cheaply. A second rebuild must fail safely.
- Keep the unsampled error visible. Check one new seed across 27- and 256-angle batches. Do not accept a gate pass as proof of full-row agreement.

## 2. Worker memory

- Separate grant size and allocator retention. Reproduce one matched fresh sweep under no-disk scratch and one control on admissible disk if available. Inspect whether a job refused before the second polarization, how much memory was resident on entry, actual fallbacks, total time, RSS, commit or PSS where available, and reservation peaks. A result with few baseline retries is useful evidence.
- Stress the top-worker bound with active partner costs, retained output, cap-limited width and forced failures. Check that no grant, safety check or method constraint is bypassed. Look for any ordering regression, including why the 6 GiB impedance control did or did not change. Do not generalize glibc behavior to Windows.
- Check the exact same-mesh dense RHS residuals on a subset and untouched frequencies. Treat any ambiguous alias, omitted job or altered physical setting as a blocker.

## 3. High contrast

- Test whether the early correction acts on the claimed residual term and whether its cost is justified. Start with the asymmetric 4,800-unknown stress case and at least one seed-driven failure. Count per-channel delivered errors against a dense reference. Separate rate of gate success from improvement in a case already above the condition ceiling.
- Cross-check the 768-side analytical cylinder, then try an unseen loss or higher-order interface. Include cases where W, R or I fits are nearly equivalent. Record both storage and rank growth. Avoid selecting the best method per test result as an automatic policy.
- Keep the existing numerical limits in the scorecard and report physical error versus discretization separately. No approval is being requested for a merge or a default change.

## New leads from your review

We reproduced the 150 and 32 field misses on the grain at 1.90 GHz and at εr 900. For the first, check why the 1e−13 trigger corrected only part of the sweep and why one correction for every active solve improved both seeds. For the second, compare direct RHS with angular compression and verify the cost in rank of a tighter fit. If available, add your nested-core 1.50 GHz counterexample, which this study did not retest. Report any condition or field failure even if the other measures pass.
