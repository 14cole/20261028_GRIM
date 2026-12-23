"""Harness plugin: skeleton solver with changed parameters.

    GHOST_COMPRESSED_FORMAT=skeleton python harness.py airfoil:3 compressed \
        --plugin tuned.py:install --param leaf=64 --param near=1.5

``--param accept=1`` returns the first solve whatever its error estimate.
"""


def install(args):
    from ghost_backend.compressed import skeleton, skeleton_fields
    if args.param.pop('accept', None):
        skeleton_fields.target = skeleton_fields.residual_limit = lambda: 1e9
        skeleton_fields.SHIFT = skeleton_fields.SMALL = 1e18
    changed = {name: int(value) if float(value).is_integer() else float(value) for name, value in args.param.items()}
    base = skeleton.SkeletonSolver

    class Tuned(base):
        def __init__(self, *positional, **keywords):
            super().__init__(*positional, **{**keywords, **changed})
    skeleton.SkeletonSolver = Tuned
