"""Fast multipole operator and direct inverse for large 2-D systems.

``assembly.build`` returns the operator that the Compressed backend uses first. Where it
cannot be used, the hierarchical matrix of ``ghost_backend.compressed`` takes over. Docs:
NUMERICAL_METHODS.md, "Fast multipole operator".
"""
