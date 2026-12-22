"""Compute the retained row/column scaling only once per nested fit."""
def install():
    import scoped,layers
    from candidates import record
    from ghost_backend.compressed.hmatrix import HMatrixOperator
    scoped.install()
    original=HMatrixOperator.equilibrate
    def equilibrate(self):
        if not layers.nested(self):return original(self)
        # _assemble initializes this field on every build, including rebuild.
        if self._sheet_scaling is None:
            value=original(self)
            self._sheet_scaling=value
            record(built=1,scale_bytes=value[0].nbytes+value[1].nbytes)
        else:
            record(reused=1)
        return self._sheet_scaling
    HMatrixOperator.equilibrate=equilibrate
