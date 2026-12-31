"""Reproduce the older work file layout without rolling back the solver."""
from unittest.mock import patch
from fullwave.disk import Stored
from .measure import main


class Full(Stored):
    @staticmethod
    def size(a):
        return a.nbytes


if __name__=='__main__':
    with patch('fullwave.hierarchy.Triangle',Full):
        main()
