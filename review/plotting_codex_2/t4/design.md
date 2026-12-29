# T4 | Reference and predictions, before running GRIM

The target statistic is over a **fixed continuous interval**, uniform in azimuth or frequency. Independent repeated sweeps would have the very same discretization error. Noise, drift and extrapolation to another aspect population are separate questions.

For isotropic fixed scattering centers, with two-way phase, take

    E = sum a_j exp[-4 pi i f (x_j sin(theta) + y_j cos(theta)) / c].
    P = abs(E)^2.

The mean should integrate P before dB conversion. The median and P90 should divide interval length at 50% and 90% cumulative occupation below that power. Max should take the supremum. For the sampled reference use equal counts, average the two central ranks for an even median, and first rank reaching 90%. Compare these independently with the sector reducer. Compare processed data to direct fields evaluated at their output coordinates as well as to the specified bin operations when applicable.

For maximum pair spacing D, each cross term of P has local phase slope at most 2Df/c cycles/radian, or 2D/c cycles/Hz. Define q as this times the step. A centered point on a disk of diameter D has field slope at most half this. Power Nyquist is q = 0.5 in frequency, locally in angle (sinusoids of angle in the exponent are not strictly band-limited). Sampling at Nyquist does not locate an extremum. An equal edge pair has a cos² fringe. If a peak lies exactly halfway between samples its nearest sample loses -20 log10 cos(pi q/2) dB at q ≤ 1, about 0.69 dB at 1/4 and 3.01 dB at 1/2. At q=1 all samples can be nulls. With a 0.9 amplitude ratio the true power varies from 0.01 to 3.61, mean 1.81 and P90 1.81 + 1.8 cos(pi/10) over whole periods, even if every sampled power is 0.01. Repeating a sample cannot reveal that alias.

A further trap at q=0.25 is the median. With a continuous true median 1.81, the four values in a period can be 0.54, 0.54, 3.08, 3.08. Counting one endpoint again tips a tie. Halving the step and changing the grid origin are independent stress tests. No relative dB precision follows from q alone near cancellation. Check fixed paired edges against intervals calibrated on diffuse clouds.

For a single rotating unit phasor changing by ψ per input interval, interpolation of I and Q at the midpoint gives gain cos(ψ/2) and a phase reversal when negative. A coherent box of m equally spaced samples gives gain sin(mψ/2)/(m sin(ψ/2)). Power mean and median of a unit return stay one and carry no coherent phase. Smoothing extrema and filling true minima are expected for multiple centers. Interpolation alone supplies no extra independent looks. A dense subgrid near a strong return should bias equal-count statistics relative to equal angular support even if every number is correct as a sample statistic.

Use independent clouds for calibration and evaluation. In each geometry and step cell, the rank ceil(0.95(n+1)) of n calibration **absolute errors** in dB gives a marginal 95% split conformal prediction radius for the next exchangeable cloud's dense reference, separately by statistic. This uses independent targets, never independent samples within a target. No distribution-free coverage is expected if a user substitutes a different scattering family. Estimate a variance-equivalent sample count for the mean as marginal power variance divided by variance of the sampled mean across targets. This addresses spread between targets, not integration error.
