# Follow-up admission challenge at 5.25 GiB

Selected before this run using the 6 GiB control's 4.2696 GiB initial P3 Dense estimate for the untilted strip. At 5.25 GiB the preferred cutoff is 4.20 GiB and the full grant is 5.25 GiB. The three original geometries, frequencies, angles, degree policy and work order are unchanged. There is one new grant for all three geometries. If a fixture's native P3 Dense forecast at this grant falls outside that interval, save the forecast and skip the two costly solves. Do not search for another grant.

Save live product forecasts at 6 and 5.25 GiB. Start the two complete jobs in fresh processes on the same runner as their native forecast, reranking candidate then unmodified main. Compare their final mesh and fields offline with that fixture's already-funded Dense reference from run 47370552760. Require equal geometry bytes, P3 degree, mesh digest, node/panel counts, a passed quality and certification check, full fields and peak-normalized TE/TM disagreement no larger than 1e-9. An unmatched reference cannot support the acceptance decision.

CPU and runtime costs are single observations. At the lower grant, the candidate must pass the same live admission gates as any Dense solve. A time or RAM refusal is an experimental outcome.
