"""Narrow failure class for numerical backend retries; input errors propagate."""


class BackendNumericalError(RuntimeError):
    pass


class ConditionLimitError(ValueError):
    """The condition limit alone refused a solve; no other quality check failed."""


class OperatorIntegrityError(RuntimeError):
    """A retained operator changed. Never reuse it, even for an optional solve."""
