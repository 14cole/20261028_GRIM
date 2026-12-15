# Independent review history

[Knowledge base](README.md) · [Benchmark results](BENCHMARKS.md) · [Open questions](ROADMAP.md)

The A1–A13 links open the original independent reports by Claude at pinned audit commits. Their directories contain the corresponding scripts, tables and raw evidence. Some scripts refer to temporary worktree paths. Recreate the named revisions and check those paths before reproducing a result.

The reviewers ran on Linux x86-64, generally with four cores and roughly 15 GiB of RAM. Windows evidence in these reports comes from hosted job status or logs. A green workflow covers its configured cases. It does not establish full desktop performance. Test counts and injection counts below apply to the indicated revisions.

## Assembly and rank

| Report | Code examined | Finding and disposition |
| --- | --- | --- |
| [A1](https://github.com/14cole/20261028_GRIM/blob/0b92e0e775ba382a00f29c22f0c771fce76d8887/audits/claude-2026-12-12/ghost-2d-accuracy-efficiency-review/REVIEW.md) · `0b92e0e` | `1431a4d` vs `6a1e8a5` | Conditional approval. Large builds regressed with sample caching. The DLL build needed a reproducible recipe. Independent cylinder series covered PEC, impedance, dielectric, magnetic and coated cases. A localized perturbation escaped fixed check rows. |
| [A2](https://github.com/14cole/20261028_GRIM/blob/5b7ab6ac13c0f91d81e75a0454d4cbbfdba8bdc0/audits/claude-2026-12-12/ghost-2d-rereview-d2ab8fc/REVIEW.md) · `5b7ab6a` | `d2ab8fc` | The reviewer reproduced the shipped DLL with Zig 0.13 and inspected Windows CI. Relaxed admission on large blocks raised rank and memory at 21,514 unknowns. Requested a cap, a construction-time fault test and another cache comparison. |
| [A3](https://github.com/14cole/20261028_GRIM/blob/8239696026eec52313217a59525bea033f083c70/audits/claude-2026-12-12/ghost-2d-final-review-28bd5c9/REVIEW.md) · `8239696` | `28bd5c9` | Approved. The cap and cache removal improved the large cases. Fifty-six Linux tests passed. A single affected row was detected in only one of eight construction trials. The review also identified the mixed PEC formulation discrepancy. |

The first three reports show why the final [#47](https://github.com/14cole/20261028_GRIM/pull/47) result must be compared with its baseline or a specific intermediate revision. The intermediate heads had materially different memory behavior.

## Sheets and transmission

| Report | Code examined | Finding and disposition |
| --- | --- | --- |
| [A4](https://github.com/14cole/20261028_GRIM/blob/9663e953880dcc0392ed817b5eb84a2a43efa93f/audits/claude-2026-12-13/ghost-2d-pr48-49-50-review/REVIEW.md) · `9663e95` | #48 `553c511c`, #49 `d774abc5`, #50 `c83b7e50` | Approved #48 and #50. Independent cylindrical modes and graded quadratic FEM supported #49. At 128 panels per edge the bridge field differences were 3.6e-5 TE and 6.2e-7 TM. High-contrast TE contact certification could be optimistic. Repeated operator traversals dominated assembly. |
| [A5](https://github.com/14cole/20261028_GRIM/blob/173b0f79de337f44988302614271d3c2e6e2bd3c/audits/claude-2026-12-13/ghost-2d-pr49-pr51-review/REVIEW.md) · `173b0f7` | #49 `774366d4`, #51 `f2b7b7c6`, main `9908a56c` | The welded-contact guard worked. Free ends near high-permittivity faces still needed a proximity screen. Fusion and reuse passed the numerical comparisons. A separate rank failure also reproduced on main without a sheet. |

The merged [#49](https://github.com/14cole/20261028_GRIM/pull/49) added the free-end screen after A5. [#51](https://github.com/14cole/20261028_GRIM/pull/51) integrated the updated guard and Windows workflow support. [#52](https://github.com/14cole/20261028_GRIM/pull/52) addressed median ties separately. Its PR contains the two-rectangle regression and integration results. A5 diagnosed the defect before the final fix.

## Ordering experiments

| Report | Code examined | Finding and disposition |
| --- | --- | --- |
| [A6](https://github.com/14cole/20261028_GRIM/blob/c95047b24b3c5652166dd1bd0f75a4799f0f49b8/audits/claude-2026-12-13/ghost-2d-pr53-review/REVIEW.md) · `c95047b` | #53 `8c9a8199` vs `a73f6702` | Conditional approval for opt-in use. A narrow bridge could exceed the standard inverse rank limit. The initial contact rule could more than double inverse rank on stacked slabs. |
| [A7](https://github.com/14cole/20261028_GRIM/blob/9d267466b317c6e3e923139973605b0a32229649/audits/claude-2026-12-13/ghost-2d-pr53-rereview/REVIEW.md) · `9d26746` | #53 `e379f735` | Approved as opt-in. Four slab sizes and eleven more stack variations retained the standard rank. The reviewer verified the rank regression failed with the old rule. Bridge results remained sensitive to continuity length. |

## Correction and pairing

| Report | Code examined | Finding and disposition |
| --- | --- | --- |
| [A8](https://github.com/14cole/20261028_GRIM/blob/9c6df5d4dd5fbe1faeceff76fa976b8bc3f822c2/audits/claude-2026-12-13/ghost-2d-pr54-pr55-review/REVIEW.md) · `9c6df5d` | #54 `b8380280`, #55 `b396049d` | Hierarchical correction improved the 25 mixed-sheet cases. Tile coverage, P3 fallback, disk memory and scratch failure behavior needed attention. Two baseline differences required a mesh check. |
| [A9](https://github.com/14cole/20261028_GRIM/blob/c782cf52857f5afc70819e435d20f857f52ae5f4/audits/claude-2026-12-13/ghost-2d-pr54-pr55-rereview/REVIEW.md) · `c782cf5` | #54 `4c9048cc`, #55 `5b0ced4b` | Approved #54 and opt-in #55. The reviewer reproduced the disputed figures at 48/96 panels, verified forced tile correction and independent TE/TM recovery, and checked cleanup after injected scratch failures. |
| [A10](https://github.com/14cole/20261028_GRIM/blob/8a0557f983443c5a7e1faead33e571bca3f4d199/audits/claude-2026-12-14/ghost-2d-pr56-pr59-review/REVIEW.md) · `8a0557f` | #56 `7cce5879`, #57 `21f55461`, #58 `692c881c`, #59 `a91645fb` | Approved #56 as opt-in, #57 and #58. The four-way integration passed 125 tests. #59 needed an explicit retry order. The reviewer also found the nested weighted counterexample and a higher disk RAM premium with more threads. |

On the 25-case #54 study, 12 control cases exceeded 1e-12 equilibrated backward error and none did after correction. The worst field difference was still 5.0e-10. The residual and field criteria have different meanings. After A10, [#56](https://github.com/14cole/20261028_GRIM/pull/56) recorded the remaining limitations and [#59](https://github.com/14cole/20261028_GRIM/pull/59) restored admitted dense priority. The final heads are listed below.

## Operator integrity

| Report | Code examined | Finding and disposition |
| --- | --- | --- |
| [A11](https://github.com/14cole/20261028_GRIM/blob/dc0fcb673c612158db2214f243be9ccb7e5475c1/audits/claude-2026-12-14/ghost-2d-pr60-review/REVIEW.md) · `dc0fcb6` | #60 `81b8aedf` vs `f388d65b` | Approved the opt-in projection. No false rejection in 11,586 traced comparisons. Five of 24 post-factorization injections could be silently accepted through an optional upgrade. Near blocks, dense far lists and several time windows needed protection. |
| [A12](https://github.com/14cole/20261028_GRIM/blob/85af0c372bd71eb4a08ba5d300eec7c8d8cdd88a/audits/claude-2026-12-14/ghost-2d-pr60-rereview/REVIEW.md) · `85af0c3` | #60 `996f1675` | Approved unconditional integrity improvements and opt-in projection. No wrong accepted result in 423 applied retained-block injections between sealing and release. There were 289 integrity stops, 117 recoveries and 17 other explicit stops. Product permutations and tiled replay remained exposed. |

A12 also compared 95 earlier configurations, 21 warped geometries and six large scenes. Clean fields agreed bit for bit. Inside recompression, before the checksum existed, six of eight faults escaped with projection off and none of eight escaped with it on. These are specific fault placements and magnitudes. They do not estimate a field failure probability.

After A12, the [#60](https://github.com/14cole/20261028_GRIM/pull/60) head `228f22ac` added order, inverse permutation and index checks. The PR reports 12 explicit fault cases stopped and 142 Linux tests in both projection settings. Those later results are author evidence. The tiled checks and error chaining belong to draft [#62](https://github.com/14cole/20261028_GRIM/pull/62) at the snapshot.

## Direct flux and tile integrity

[A13](https://github.com/14cole/20261028_GRIM/blob/9ae8c428d8ba89523ad51ec9b8cbf94c66b312b5/audits/claude-2026-12-14/ghost-2d-pr61-pr62-review/REVIEW.md) at `9ae8c42` examined draft [#61](https://github.com/14cole/20261028_GRIM/pull/61) at `5c1a5f08` and draft [#62](https://github.com/14cole/20261028_GRIM/pull/62) at `b7e6c473` against `1e208f41`. An isolated local combination passed 158 tests with both options on and again with both off. The reviewer inspected ten successful Windows jobs. No native Windows benchmark was run by the reviewer.

| Proposal | Independent verdict | What the evidence covers |
| --- | --- | --- |
| #61 direct flux | Conditional approval as an experiment with the default off | Complete, consistently oriented P1 supports agreed with the weak form at high precision. Incomplete supports or flipped normals broke the identity. With the flag off, all 63 field comparisons matched main bit for bit. With it on, all 24 unsupported cases were unchanged. |
| #62 retained tiles | Approved for merge | Forced tiles on `rotated80` accepted a damaged entry on main with a VV error of 3.925e-5. The draft stopped changes to dense tiles and either low-rank factor. Automatic replay recovered the clean result or stopped with both causes available. Cancellation propagated. |

**Two #61 conditions remain on the reviewed head.** Enabling the flag changed tile boundaries and therefore graded quadrature, even when the test harness suppressed every direct evaluation. On `rotated80` that changed 9,068 matrix entries by up to 5.7e-10 relative, with a field effect around 5e-14. The other gap was Windows coverage. The job checked the DLL and symbols but did not compare an eligible enabled solve against dense LU. A native unit test could silently bypass the kernel. See the [verification plan](ROADMAP.md#direct-flux-on-separated-dielectric-supports).

**#62 integrity starts at sealing.** The reviewer found no silently wrong result from retained tile payload or placement mutations after the worker checksum. Of 30 trials injecting raw damage before sealing, 21 produced accepted fields at least 1e-9 away from dense LU. The largest reached 7.6e-3. A transient change during a polynomial projection read can also escape if restored before the next scan. Those tests were component-level. The PR description already acknowledges the pre-seal limitation.

See the [independent timings](BENCHMARKS.md#direct-flux-and-tile-checks) for the difference between a fine-mesh benefit and a general speedup.

## Merged revisions

This table records the PR heads and merge commits through [`1e208f4`](https://github.com/14cole/20261028_GRIM/tree/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5). A numbered report above can cover an earlier head or an isolated experiment. The PR links give the final scope and author verification. The table is ordered by PR number. To reconstruct the actual first-parent history from [`6a1e8a5`](https://github.com/14cole/20261028_GRIM/commit/6a1e8a5af4982c1942a7472cff0f82a1ed533bf7), follow 47 → 48 → 50 → 52 → 49 → 51 → 53 → 54 → 55 → 58 → 57 → 59 → 56 → 60.

| PR | Change | Final head | Merge |
| --- | --- | --- | --- |
| [#47](https://github.com/14cole/20261028_GRIM/pull/47) | General assembly, factorization and validation | [`28bd5c95`](https://github.com/14cole/20261028_GRIM/commit/28bd5c95e40edd122a0d0e3b36525b4e1a695404) | [`02da00fc`](https://github.com/14cole/20261028_GRIM/commit/02da00fc074f59e604cbffa949520408caa855e1) |
| [#48](https://github.com/14cole/20261028_GRIM/pull/48) | Combined field for sheet and PEC | [`553c511c`](https://github.com/14cole/20261028_GRIM/commit/553c511c967987d6c9bcad3f0f3996f7ac2c808d) | [`1221ed14`](https://github.com/14cole/20261028_GRIM/commit/1221ed14e84f71cecbc65202d66e95cec9b1040d) |
| [#49](https://github.com/14cole/20261028_GRIM/pull/49) | Sheet and dielectric coupling and certification guards | [`d16f2756`](https://github.com/14cole/20261028_GRIM/commit/d16f2756a3e0caf635b65c4dedfc51554ee519cd) | [`017e796f`](https://github.com/14cole/20261028_GRIM/commit/017e796fbfa74439c8d7bfdad621e92897a53cc9) |
| [#50](https://github.com/14cole/20261028_GRIM/pull/50) | Fallback evidence, coating fit and asymmetric workloads | [`c83b7e50`](https://github.com/14cole/20261028_GRIM/commit/c83b7e5020a0922c4c3cf3f54822e6add56f0814) | [`9908a56c`](https://github.com/14cole/20261028_GRIM/commit/9908a56c9024c391468e0d10e236d30eead8c2e2) |
| [#51](https://github.com/14cole/20261028_GRIM/pull/51) | Fused layer evaluation and dense buffer reuse | [`014b2030`](https://github.com/14cole/20261028_GRIM/commit/014b2030a4d6a077b10fbd0ef518dd70175c0b69) | [`a73f6702`](https://github.com/14cole/20261028_GRIM/commit/a73f670218c93a2b38b29ce3629e052c3acdaa7c) |
| [#52](https://github.com/14cole/20261028_GRIM/pull/52) | Stable tie handling in the spatial order | [`19ad56b3`](https://github.com/14cole/20261028_GRIM/commit/19ad56b3c80f29aa36c4ab0f5d5f8c3234d93c35) | [`9dde6d70`](https://github.com/14cole/20261028_GRIM/commit/9dde6d702d0fff2d5415f8de84d3f8f4c2c57773) |
| [#53](https://github.com/14cole/20261028_GRIM/pull/53) | Contact ordering and weighted fits | [`e379f735`](https://github.com/14cole/20261028_GRIM/commit/e379f73541f2c8bca04d2089c3a261e29f801d5b) | [`8b7f11c2`](https://github.com/14cole/20261028_GRIM/commit/8b7f11c267c0ea1b7b5ba757f4e645ae466cac84) |
| [#54](https://github.com/14cole/20261028_GRIM/pull/54) | Equilibrated mixed-sheet correction | [`4c9048cc`](https://github.com/14cole/20261028_GRIM/commit/4c9048cc3a6a904198d8b7e3e92d3aa9242d2760) | [`464afd40`](https://github.com/14cole/20261028_GRIM/commit/464afd40ca299dd9139780bf2d4a8bf58f4eff17) |
| [#55](https://github.com/14cole/20261028_GRIM/pull/55) | Optional paired assembly and recovery | [`5b0ced4b`](https://github.com/14cole/20261028_GRIM/commit/5b0ced4bbaa9ae5ddf381376062e58ca78476029) | [`1905b22e`](https://github.com/14cole/20261028_GRIM/commit/1905b22ecb38339cbc33ccf5ce2ba0db458ec5e0) |
| [#56](https://github.com/14cole/20261028_GRIM/pull/56) | Rotated-gap weighted sampling | [`67ec7708`](https://github.com/14cole/20261028_GRIM/commit/67ec77081f58ec3446c757353f9330f5fc2a8a32) | [`f388d65b`](https://github.com/14cole/20261028_GRIM/commit/f388d65bb7ab1353f552c73bb6153b7b1608bc7d) |
| [#57](https://github.com/14cole/20261028_GRIM/pull/57) | Windows paired-sheet scale study | [`21f55461`](https://github.com/14cole/20261028_GRIM/commit/21f554612c7387446c15ae9afe65b4ab9f2b42c8) | [`7823c1c5`](https://github.com/14cole/20261028_GRIM/commit/7823c1c5fff09575223632a39c6c62d7901f4494) |
| [#58](https://github.com/14cole/20261028_GRIM/pull/58) | Ignored TYPE 3 material warning | [`692c881c`](https://github.com/14cole/20261028_GRIM/commit/692c881c4a4f45e05f588d78be591dc172783b37) | [`a9657e16`](https://github.com/14cole/20261028_GRIM/commit/a9657e16966563154009886f1fdb84611a8de378) |
| [#59](https://github.com/14cole/20261028_GRIM/pull/59) | Automatic sheet recovery order | [`bf4b778b`](https://github.com/14cole/20261028_GRIM/commit/bf4b778bf242400916f43cd6a9e5b7895012202e) | [`44e92235`](https://github.com/14cole/20261028_GRIM/commit/44e922350f9ff34e452354ab6b06768043c1ca91) |
| [#60](https://github.com/14cole/20261028_GRIM/pull/60) | Hierarchical integrity and optional projection | [`228f22ac`](https://github.com/14cole/20261028_GRIM/commit/228f22ace9980243298f9402a2456a956fd37941) | [`1e208f41`](https://github.com/14cole/20261028_GRIM/commit/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5) |

The [three draft proposals](ROADMAP.md#independent-proposals) are outside the merged history. A13 covers #61 and #62 only. Its compatibility result does not include #63.
