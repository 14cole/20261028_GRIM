"""Preserve standard fit policy. Use the pre-existing weighted plan for the candidate."""
def install(legacy=False):
    from ghost_backend.compressed import hmatrix as h
    import layers,combined
    prior=layers.nested
    pair=h._paired_densities
    def selected(target):
        return target.tree.experiment=='weighted' and prior(target)
    # Set the condition before building both solve and reconstruction wrappers.
    # Legacy is retained only to reproduce the standard-mode leakage control.
    if not legacy:layers.nested=selected
    combined.install()
    h._paired_densities=pair
    layers.nested=selected
