# Round bodies, item 1

Freeze before running GHOST. Compare certified dispatch at 0 degrees to
independent field amplitudes in reference.py, using cases.py. Spheres
also use 45 and 90 degrees. Report absolute level errors above 3 dB,
including weak fields. Refusals are recorded separately. Smooth sphere
answers are for the intended shape. Vary facet count at fixed material
to test geometry error separately. Repeat suspected failures in inches
and with more elements on each straight primitive.

Require Mie truncation agreement at 16 and 24 orders to 1e-8 of field,
the dielectric Rayleigh limit at ka=0.005 to 0.1 percent and recovery of
a PEC in an air shell. Check the independent auxiliary-source method (MFS)
against Mie to 0.05 dB. For sharp bodies compare at three or more densities,
including a quadrature or source displacement change. Use only results
where final field levels differ by at most 0.15 dB and the final area-weighted
relative boundary residual is below 3 percent. These are numerical tests
of stability, not rigorous bounds. Fault control halves the RCS returned
by the comparison harness and must exceed the threshold for an exact input.

## Additional smooth-shape control before running case dip

A root search in the independent Mie field found a cancellation near
ka=1.9799503 and epsilon=9.614503. Use a nearby weak, nonzero case at
ka=1.9779, epsilon=9.6145, mu=1, 0 degrees, 12, 24 and 48 meridian chords
as resources allow. Keep all thresholds above. Compare the same drawing
with more panels if the first result passes certification but misses the
smooth shape. Also compare a volume-corrected radius from the frustum
volumes as a diagnostic, not a certified reference.
