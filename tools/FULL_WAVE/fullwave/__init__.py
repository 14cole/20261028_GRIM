"""CPU full-wave radar scattering on three-dimensional surfaces."""
from .files import Result, read_surface_blocks
from .materials import read_table
from .solver import solve, Options

__all__ = ['solve', 'Result', 'Options', 'read_table', 'read_surface_blocks']
