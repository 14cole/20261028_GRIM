"""Harness plugin: skeleton solver with changed parameters.

    GHOST_COMPRESSED_FORMAT=skeleton python harness.py airfoil:3 compressed \
        --plugin tuned.py:install --param leaf=64 --param near=1.5
"""


def install(args):
    from ghost_backend.compressed import skeleton
    changed = {name: int(value) if float(value).is_integer() else float(value) for name, value in args.param.items()}
    base = skeleton.SkeletonSolver

    class Tuned(base):
        def __init__(self, *positional, **keywords):
            super().__init__(*positional, **{**keywords, **changed})
    skeleton.SkeletonSolver = Tuned
