"""Why a system cannot use the FMM."""


class Unsupported(ValueError):
    """The formulation, the mesh or this installation has no FMM. Compressed's own operator takes over."""
